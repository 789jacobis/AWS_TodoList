"""Run the EC2 Compose smoke test against isolated Docker projects."""

import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import socket
import ssl
import subprocess
import time
from urllib.request import HTTPSHandler, ProxyHandler, Request, build_opener


ROOT = Path(__file__).resolve().parents[1]
DEPLOY = ROOT / "deploy/ec2"


def run(command, **kwargs):
    return subprocess.run(command, cwd=ROOT, check=True, **kwargs)


def emit(message):
    print(message, flush=True)


def isolated_ports():
    with socket.socket() as http, socket.socket() as https:
        for listener in (http, https):
            listener.bind(("127.0.0.1", 0))
        return http.getsockname()[1], https.getsockname()[1]


class Stack:
    def __init__(self, name, data_path, settings, directory, override=None):
        http, self.https_port = isolated_ports()
        self.name = name
        self.directory = directory
        self.url = f"https://localhost:{self.https_port}"
        self.env = {
            **os.environ,
            **settings,
            "CLASSIC_DATA_ROOT": data_path,
            "CLASSIC_HOSTNAME": "localhost",
            "CLASSIC_PUBLIC_URL": self.url + "/",
            "CLASSIC_BIND_IP": "127.0.0.1",
            "CLASSIC_HTTP_PORT": str(http),
            "CLASSIC_HTTPS_PORT": str(self.https_port),
        }
        # Explicit env file prevents Compose from reading the existing M1 .env.
        self.command = [
            "docker", "compose", "--project-name", name,
            "--env-file", str(DEPLOY / ".env.example"),
            "--file", str(DEPLOY / "compose.yaml"),
        ]
        if override:
            self.command.extend(["--file", str(override)])

    def compose(self, *args, **kwargs):
        return subprocess.run(
            [*self.command, *args], cwd=ROOT, env=self.env, **kwargs
        )

    def up(self, *services):
        self.compose("up", "-d", "--wait", "--wait-timeout", "120", *services, check=True)

    def down(self, *args):
        self.compose("down", *args, check=True)

    def state(self, service):
        container = self.compose("ps", "-aq", service, check=True, capture_output=True, text=True)
        if not container.stdout.strip():
            return {}
        state = run(
            ["docker", "inspect", "--format", "{{json .State}}", container.stdout.strip()],
            capture_output=True,
            text=True,
        )
        return json.loads(state.stdout)

    def trust_caddy(self):
        ca_file = self.directory / f"{self.name}.crt"
        self.compose("cp", "caddy:/data/caddy/pki/authorities/local/root.crt", str(ca_file), check=True)
        self.tls = ssl.create_default_context(cafile=str(ca_file))
        self.client = build_opener(ProxyHandler({}), HTTPSHandler(context=self.tls))

    def fingerprint(self):
        with socket.create_connection(("127.0.0.1", self.https_port), timeout=10) as client:
            with self.tls.wrap_socket(client, server_hostname="localhost") as secure:
                return sha256(secure.getpeercert(binary_form=True)).hexdigest()

    def request(self, method, path, body=None, token=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        api_request = Request(
            self.url + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers=headers,
            method=method,
        )
        with self.client.open(api_request, timeout=10) as response:
            return response.read()

    def api(self, method, path, body=None, token=None):
        return json.loads(self.request(method, "/api/v1" + path, body, token))

    def login(self, account):
        return self.api("POST", "/login", account)["token"]

    def task(self, account, task_id):
        task = self.api("GET", f"/tasks/{task_id}", token=self.login(account))
        return {field: task[field] for field in ("id", "title", "done")}


def provision_test_disk(cleanup, name):
    # The Docker daemon holds the underlying volume on its Linux filesystem.
    # The Compose services still use their production directory-backed mounts.
    run(["docker", "volume", "create", name], stdout=subprocess.DEVNULL)
    cleanup.callback(run, ["docker", "volume", "rm", name], stdout=subprocess.DEVNULL)
    run([
        "docker", "run", "--rm", "--network", "none", "--mount",
        f"type=volume,source={name},target=/test-disk", "postgres:17-alpine",
        "sh", "-ec", "umask 077; mkdir /test-disk/postgres /test-disk/caddy-data /test-disk/caddy-config",
    ])
    return run(
        ["docker", "volume", "inspect", "--format", "{{.Mountpoint}}", name],
        capture_output=True,
        text=True,
    ).stdout.strip()


def verify_delayed_database(stack):
    waiting = False
    with subprocess.Popen(
        [*stack.command, "up", "-d", "--wait", "--wait-timeout", "120"],
        cwd=ROOT, env=stack.env,
    ) as process:
        while process.poll() is None:
            db = stack.state("db")
            if db.get("Running") and db["Health"]["Status"] == "starting":
                app_status = stack.state("vikunja").get("Status", "absent")
                if app_status in ("absent", "created"):
                    emit(f"A2 during delay | PostgreSQL=starting, Vikunja={app_status}")
                    waiting = True
                    break
            time.sleep(0.5)
        if process.wait(timeout=135) or not waiting:
            raise RuntimeError("Did not observe Vikunja waiting for PostgreSQL")

    db = stack.state("db")
    successful_probe = next(probe["End"] for probe in db["Health"]["Log"] if probe["ExitCode"] == 0)
    started = stack.state("vikunja")["StartedAt"]
    if datetime.fromisoformat(successful_probe) > datetime.fromisoformat(started):
        raise RuntimeError("Vikunja started before the recorded successful PostgreSQL probe")
    stack.trust_caddy()
    stack.request("GET", "/health")
    emit(f"A2 successful PostgreSQL query={successful_probe} | Vikunja started={started} | HTTPS /health=200")


def verify_missing_directory(stack):
    attempted = stack.compose("up", "-d", "--wait", "--wait-timeout", "30", capture_output=True, text=True)
    if attempted.returncode == 0 or "no such file or directory" not in attempted.stderr.lower():
        raise RuntimeError(f"Expected missing bind source to block startup: {attempted.stderr}")
    if any(stack.state(service).get("Running") for service in ("db", "vikunja", "caddy")):
        raise RuntimeError("A service started with missing disk directories")
    emit("A3 missing disk path | Compose failed on missing bind source; all three services remained stopped")


def backup_and_restore(source, target, directory, account, task_id, expected):
    archive = directory / "vikunja.dump"
    backup_start = time.monotonic()
    with archive.open("wb") as output:
        source.compose("exec", "-T", "db", "pg_dump", "-U", "vikunja", "-Fc", "vikunja", stdout=output, check=True)
    with archive.open("rb") as backup:
        toc = source.compose(
            "exec", "-T", "db", "pg_restore", "--list", stdin=backup, capture_output=True, text=True, check=True
        ).stdout
    if "TABLE DATA public tasks" not in toc or "TABLE DATA public users" not in toc:
        raise RuntimeError("Backup catalog does not list task and account data")
    digest = sha256(archive.read_bytes()).hexdigest()
    emit(f"A7 backup | {archive.stat().st_size} bytes, pg_restore --list OK, SHA-256={digest}")

    restore_start = time.monotonic()
    target.up("db")
    target_schema = target.compose(
        "exec", "-T", "db", "psql", "-U", "vikunja", "-d", "vikunja",
        "-At", "-v", "ON_ERROR_STOP=1", "-c", "SELECT to_regclass('public.tasks') IS NULL",
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    if target_schema != "t":
        raise RuntimeError("The restore target already contains a tasks table")
    with archive.open("rb") as backup:
        target.compose(
            "exec", "-T", "db", "pg_restore", "-U", "vikunja", "-d", "vikunja",
            "--exit-on-error", "--single-transaction", stdin=backup, check=True,
        )
    target.up()
    target.trust_caddy()
    if target.task(account, task_id) != expected or source.task(account, task_id) != expected:
        raise RuntimeError("The restored or source task does not match")
    emit(f"A7 restored account and task in separate project | backup + restore {time.monotonic() - backup_start:.1f}s, restore {time.monotonic() - restore_start:.1f}s")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, help="Approved local Vikunja image to test")
    args = parser.parse_args()

    name = "aws-todolist-m3-" + secrets.token_hex(4)
    directory = ROOT / ".tools" / name
    directory.mkdir(parents=True)
    override = directory / "delay.yaml"
    override.write_text('services:\n  db:\n    command: ["sh", "-ec", "sleep 15; exec docker-entrypoint.sh postgres"]\n', encoding="utf-8")
    settings = {
        "CLASSIC_VIKUNJA_IMAGE": args.image,
        "CLASSIC_ENABLE_REGISTRATION": "true",
        "POSTGRES_PASSWORD": secrets.token_urlsafe(32),
        "VIKUNJA_SERVICE_SECRET": secrets.token_urlsafe(48),
    }
    restore_settings = {**settings, "CLASSIC_ENABLE_REGISTRATION": "false"}
    account = {"username": "m3acceptance", "password": secrets.token_urlsafe(24)}
    emit(f"Local test | UTC {datetime.now(timezone.utc).isoformat()} | {name} | {args.image}")

    with ExitStack() as cleanup:
        source_path = provision_test_disk(cleanup, name + "-source-disk")
        source = Stack(name + "-source", source_path, settings, directory, override)
        cleanup.callback(source.down, "--volumes")
        source.compose("config", "--quiet", check=True)
        verify_delayed_database(source)

        source.api("POST", "/register", {**account, "email": "m3acceptance@example.invalid"})
        token = source.login(account)
        project = source.api("PUT", "/projects", {"title": "M3 classic acceptance"}, token)
        title = "M3 task retained after recreation and restore"
        task = source.api("PUT", f"/projects/{project['id']}/tasks", {"title": title}, token)
        task_id = task["id"]
        source.api("POST", f"/tasks/{task_id}", {"title": title, "done": True}, token)
        expected = {"id": task_id, "title": title, "done": True}
        if source.task(account, task_id) != expected:
            raise RuntimeError("Source test task does not match")
        emit(f"A2 login and PostgreSQL task query succeeded | task id={task_id}, done=true")

        original_certificate = source.fingerprint()
        source.down()
        source = Stack(name + "-source", source_path, settings, directory)
        source.up()
        source.trust_caddy()
        if source.task(account, task_id) != expected or source.fingerprint() != original_certificate:
            raise RuntimeError("The recreated stack changed the task or certificate")
        emit(f"A3 all containers recreated | identical account, task and TLS fingerprint={original_certificate}")

        missing = Stack(name + "-missing", source_path + "/missing", settings, directory)
        cleanup.callback(missing.down, "--volumes")
        verify_missing_directory(missing)

        target_path = provision_test_disk(cleanup, name + "-restore-disk")
        target = Stack(name + "-restore", target_path, restore_settings, directory)
        cleanup.callback(target.down, "--volumes")
        backup_and_restore(source, target, directory, account, task_id, expected)

    emit("PASS | local A2, A3, A7 checks; isolated Docker projects and test volumes removed")


if __name__ == "__main__":
    main()
