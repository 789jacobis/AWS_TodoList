"""Exercise the local Vikunja baseline without printing test credentials."""

import json
import secrets
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


BASE = "http://localhost:4567/api/v1"


def call(method, path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    payload = json.dumps(data).encode() if data is not None else None
    request = Request(BASE + path, data=payload, headers=headers, method=method)
    try:
        with urlopen(request, timeout=15) as response:
            body = response.read()
            return json.loads(body) if body else None
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"{method} {path}: HTTP {error.code}: {detail}") from error


def wait_ready():
    for _ in range(30):
        try:
            call("GET", "/info")
            return
        except (RuntimeError, URLError):
            time.sleep(2)
    raise RuntimeError("Vikunja was not ready after container recreation")


def main():
    wait_ready()
    suffix = secrets.token_hex(4)
    username = f"m1check{suffix}"
    password = secrets.token_urlsafe(24)
    call("POST", "/register", {"username": username, "email": f"{username}@example.invalid", "password": password})
    print("registration: OK")

    token = call("POST", "/login", {"username": username, "password": password})["token"]
    print("login: OK")
    project = call("PUT", "/projects", {"title": "M1 persistence check"}, token)
    project_id = project["id"]
    task = call("PUT", f"/projects/{project_id}/tasks", {"title": "kept after recreation"}, token)
    task_id = task["id"]
    call("POST", f"/tasks/{task_id}", {"title": "kept after recreation", "done": True}, token)
    disposable = call("PUT", f"/projects/{project_id}/tasks", {"title": "delete check"}, token)
    call("DELETE", f"/tasks/{disposable['id']}", token=token)
    print("project and task create/update/delete: OK")

    subprocess.run(["docker", "compose", "up", "-d", "--force-recreate", "vikunja"], check=True)
    wait_ready()
    token = call("POST", "/login", {"username": username, "password": password})["token"]
    persisted = call("GET", f"/tasks/{task_id}", token=token)
    if persisted["title"] != "kept after recreation" or not persisted["done"]:
        raise RuntimeError("Task data changed after container recreation")
    print("login and completed task after recreation: OK")


if __name__ == "__main__":
    main()
