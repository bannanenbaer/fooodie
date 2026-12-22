#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

# Runs the built app image the way Home Assistant's Supervisor does – with Docker's init and under the app's own
# AppArmor profile – and checks what no unit test can: the app starts, the import browser starts and ends, a browser
# import that is killed leaves no zombie processes, AppArmor refuses nothing, and the app stops when asked to.
# For .github/workflows/container.yml: Linux with AppArmor and root (sudo) – it loads a profile into the kernel.
#   tools/container_check.sh <image>
set -euo pipefail
cd "$(dirname "$0")/.."
image=$1
name=fooodie-check

fail() { echo "::error::$*"; docker logs "$name" 2>&1 | tail -n 50 || true; exit 1; }
# what the profile refused, from the kernel's log
refused() { sudo dmesg | grep 'apparmor="DENIED"' | grep 'profile="fooodie' || true; }
processes() { docker top "$name" -eo pid,ppid,stat,args; }
zombies() { processes | awk 'NR > 1 && $3 ~ /^Z/' | wc -l; }
# the import browser, the driver that steers it and the script that starts both, as they run now
browser() { processes | awk 'NR > 1 && $3 !~ /^Z/' | grep -E 'ms-playwright|playwright/driver|browser_run' || true; }

start() {   # further options for docker run
  docker rm -fv "$name" > /dev/null 2>&1 || true
  docker run -d --name "$name" --security-opt apparmor=fooodie -v /data -v /share "$@" "$image" > /dev/null
  for _ in $(seq 60); do
    if docker exec "$name" python3 -c 'import socket; socket.create_connection(("127.0.0.1", 8098), 2).close()' 2> /dev/null; then
      return
    fi
    sleep 1
  done
  fail "The app does not answer on its port"
}

# An address of the local network is refused only once the browser runs: the whole start and end without the internet
import_once() {
  docker exec "$name" python3 -c '
import recipe_import
try:
    recipe_import.page_load("http://127.0.0.1:9/", still=True)
except RuntimeError as e:
    if str(e) != recipe_import._("Addresses in the local network are not imported."):
        raise
else:
    raise SystemExit("the address was not refused")' || fail "The import browser did not start or end as expected"
}

# The app ends a browser import that takes too long by killing browser_run.py; driver and Chromium lose their parent
import_killed() {
  local pid
  for _ in $(seq 20); do
    docker exec "$name" python3 -c '
import recipe_import
try:
    recipe_import.page_load("http://127.0.0.1:9/", still=True)
except RuntimeError:
    pass' > /dev/null 2>&1 &
    for _ in $(seq 100); do
      if pgrep -f '/ms-playwright/.*--remote-debugging-pipe' > /dev/null; then
        pid=$(processes | awk 'NR > 1 && /browser_run/ && !found { found = $1 } END { print found }')
        if [[ -n "$pid" ]] && sudo kill -9 "$pid" 2> /dev/null; then
          wait
          return
        fi
        break
      fi
      sleep 0.05
    done
    wait
  done
  fail "No running browser import was caught to kill"
}

settled() {   # until the browser's processes are gone
  for _ in $(seq 20); do
    if [[ -z "$(browser)" ]]; then return; fi
    sleep 1
  done
  processes
  fail "The import browser is still running"
}

grep -q '^init: true$' fooodie/config.yaml || { echo "::error::config.yaml does not ask for Docker's init"; exit 1; }
sudo apparmor_parser --replace --skip-cache fooodie/apparmor.txt
# Ubuntu alone forbids the browser's sandbox (user namespaces) to programs without a rule for it; Home Assistant OS does not
sudo sysctl -q -w kernel.apparmor_restrict_unprivileged_userns=0 || true
sudo sysctl -q -w kernel.printk_ratelimit=0
trap 'docker rm -fv "$name" > /dev/null 2>&1 || true' EXIT

echo "== control: without the init the check must find zombies"
start
import_killed
settled
count=$(zombies)
echo "zombies: $count"
if [[ "$count" -eq 0 ]]; then fail "No zombies without the init – this check would not notice a missing one"; fi

echo "== control: a refusal must be seen"
sudo dmesg --clear
docker exec "$name" cat /etc/shadow > /dev/null 2>&1 && fail "The profile is not in force"
if [[ -z "$(refused)" ]]; then fail "A refusal does not show up in the kernel's log"; fi

echo "== as Home Assistant runs it: with the init"
sudo dmesg --clear
start --init
import_once
settled
import_killed
settled
processes
count=$(zombies)
if [[ "$count" -ne 0 ]]; then fail "$count zombie processes are left"; fi
begin=$SECONDS
docker stop -t 10 "$name" > /dev/null
code=$(docker inspect -f '{{.State.ExitCode}}' "$name")
echo "stopped after $((SECONDS - begin)) s with exit code $code"
if [[ "$code" -eq 137 ]]; then fail "The app had to be killed to stop"; fi
found=$(refused)
if [[ -n "$found" ]]; then
  echo "$found"
  fail "AppArmor refused something"
fi
echo "All good: started, imported, no zombies, stopped, nothing refused by AppArmor"
