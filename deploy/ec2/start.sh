#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 3 || -z $2 ]]; then
    printf 'Usage: bash start.sh MOUNT_POINT FILESYSTEM_UUID ENV_FILE\n' >&2
    exit 2
fi

data_root=$(realpath -e -- "$1")
expected_uuid=$2
env_file=$(realpath -e -- "$3")
script_directory=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

if [[ $data_root == / ]] ||
    ! mounted_uuid=$(findmnt --noheadings --raw --mountpoint "$data_root" --output UUID) ||
    [[ $mounted_uuid != "$expected_uuid" ]]; then
    printf 'Refusing startup: %s is not the expected mounted data filesystem.\n' "$data_root" >&2
    exit 1
fi

for directory in postgres caddy-data caddy-config; do
    path="$data_root/$directory"
    if [[ ! -d $path || -L $path ]] ||
        ! directory_uuid=$(findmnt --noheadings --raw --target "$path" --output UUID) ||
        [[ $directory_uuid != "$expected_uuid" ]]; then
        printf 'Refusing startup: %s must be a directory on the expected data filesystem.\n' "$path" >&2
        exit 1
    fi
done

export CLASSIC_DATA_ROOT="$data_root"
exec docker compose --env-file "$env_file" --file "$script_directory/compose.yaml" up --detach --wait --wait-timeout 120
