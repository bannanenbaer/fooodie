#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

# An update with real data under the app's real AppArmor profile – what tools/container_check.sh with its nearly empty
# database cannot see. 0.9.3.4 did not start with a larger recipe collection: SQLite wanted a temporary file for building the
# recipe table again and the profile refused it.
#   1. the published 0.9.3.3 makes its database, filled with recipes, pictures, a plan, votes and stars
#   2. control: the published 0.9.3.4 must fail on it, exactly as it did for its users, and lose nothing
#   3. the new image starts on what 0.9.3.4 left behind, and again on the untouched data of 0.9.3.3: everything is there
# For .github/workflows/container.yml: Linux (amd64) with AppArmor and root (sudo).
#   tools/upgrade_check.sh <image>
set -euo pipefail
cd "$(dirname "$0")/.."
image=$1
old=ghcr.io/bannanenbaer/amd64-fooodie@sha256:16a0e36a0c728814ca2f92d4e4e6a3fb979bea1b54fd686f292187454c968376      # 0.9.3.3
broken=ghcr.io/bannanenbaer/amd64-fooodie@sha256:188084f15fce6c1aab83af967d5216554f23d6a6d71da239542d445ce684ee78   # 0.9.3.4
name=fooodie-upgrade
work=$(mktemp -d)

refused() { sudo dmesg | grep 'apparmor="DENIED"' | grep 'profile="fooodie' || true; }
fail() {
  echo "::error::$*"
  docker logs "$name" 2>&1 | tail -n 40 || true
  echo "refused by AppArmor so far:"
  refused | tail -n 20
  exit 1
}
run() {      # <volume> <image>
  docker rm -f "$name" > /dev/null 2>&1 || true
  docker run -d --init --name "$name" --security-opt apparmor=fooodie --security-opt seccomp=unconfined \
    -e FOOODIE_LOCAL_TEST=1 -e FOOODIE_VOTERS=Anna,Ben -v "$1:/data" "$2" > /dev/null
}
answers() {
  for _ in $(seq 60); do
    if docker exec "$name" python3 -c 'import socket; socket.create_connection(("127.0.0.1", 8098), 2).close()' 2> /dev/null; then return; fi
    sleep 1
  done
  fail "The app does not answer on its port"
}
stop() {
  docker stop -t 10 "$name" > /dev/null
}
dump() {     # <volume> <file>: with the app stopped, from a container of its own
  docker run --rm -i -v "$1:/data" --entrypoint python3 "$image" - dump < tools/upgrade_check.py > "$work/$2"
}
profile() { sudo apparmor_parser --replace --skip-cache "$1"; }

sudo sysctl -q -w kernel.printk_ratelimit=0
trap 'docker rm -f "$name" > /dev/null 2>&1 || true; docker volume rm -f "$name-a" "$name-b" > /dev/null 2>&1 || true; rm -rf "$work"' EXIT
docker pull -q "$old" & docker pull -q "$broken" & wait %1 && wait %2

# the profile of both published versions: without the rule for SQLite's temporary files
grep -v 'etilqs' fooodie/apparmor.txt > "$work/before"
if cmp -s "$work/before" fooodie/apparmor.txt; then fail "The profile has no rule for the temporary files of SQLite"; fi

echo "== 0.9.3.3 with a filled database"
profile "$work/before"
run "$name-a" "$old"
answers
docker exec -i "$name" python3 - seed < tools/upgrade_check.py || fail "The database could not be filled"
stop
docker start "$name" > /dev/null     # once more: what 0.9.3.3 itself adds to new recipes belongs to the state before
answers
stop
dump "$name-a" before.json
docker volume create "$name-b" > /dev/null
docker run --rm -v "$name-a:/from:ro" -v "$name-b:/to" --entrypoint cp "$image" -a /from/. /to/

echo "== control: 0.9.3.4 must fail on it, again and again"
sudo dmesg --clear
for _ in 1 2; do
  run "$name-a" "$broken"
  code=$(timeout 60 docker wait "$name") || fail "0.9.3.4 keeps running – this check would not notice the error"
  if [[ "$code" -eq 0 ]]; then fail "0.9.3.4 ended without an error"; fi
  docker logs "$name" 2>&1 | grep 'unable to open database file' || fail "0.9.3.4 failed in another way"
done
refused | grep '/var/tmp/etilqs_' || fail "The refusal of the temporary file is not in the kernel's log"
dump "$name-a" stuck.json
python3 tools/upgrade_check.py stuck "$work/before.json" "$work/stuck.json"

profile fooodie/apparmor.txt
for from in a:0.9.3.4 b:0.9.3.3; do
  echo "== the new version on the data left by ${from#*:}"
  volume=$name-${from%%:*}
  sudo dmesg --clear
  for start in first second; do
    run "$volume" "$image"
    answers
    docker exec -i "$name" python3 - serves < tools/upgrade_check.py || fail "The app does not give out its data ($start start)"
    if docker logs "$name" 2>&1 | grep Traceback; then fail "An error in the log"; fi
    stop
    if [[ "$(docker inspect -f '{{.State.ExitCode}}' "$name")" -ne 0 ]]; then fail "The app did not end by itself"; fi
  done
  dump "$volume" after.json
  python3 tools/upgrade_check.py same "$work/before.json" "$work/after.json"
  if [[ -n "$(refused)" ]]; then fail "AppArmor refused something"; fi
done
echo "All good: the update starts with real data, also after the failed one, and nothing is lost"
