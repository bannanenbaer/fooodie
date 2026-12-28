#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

# Runs the built app image the way Home Assistant's Supervisor does – with Docker's init and under the app's own
# AppArmor profile – and checks what no unit test can: the app starts and answers, the import browser starts and ends, a print sheet
# is made, the subheadings of stored recipes are fetched, a browser import that is killed leaves no zombie processes, AppArmor
# refuses nothing, and the app stops when asked to.
# For .github/workflows/container.yml: Linux with AppArmor and root (sudo) – it loads a profile into the kernel.
#   tools/container_check.sh <image>
set -euo pipefail
cd "$(dirname "$0")/.."
image=$1
name=fooodie-check

# what the profile refused, from the kernel's log
refused() { sudo dmesg | grep 'apparmor="DENIED"' | grep 'profile="fooodie' || true; }
fail() {
  echo "::error::$*"
  docker logs "$name" 2>&1 | tail -n 50 || true
  echo "refused by AppArmor so far:"
  refused | tail -n 30
  exit 1
}
processes() { docker top "$name" -eo pid,ppid,stat,args; }
# ended processes nobody waited for, seen from inside: "docker top" leaves them out
zombies() {
  docker exec "$name" python3 -c '
import glob
n = 0
for path in glob.glob("/proc/[0-9]*/stat"):
    try:
        with open(path) as f:
            n += f.read().rsplit(")", 1)[1].split()[0] == "Z"
    except OSError:
        pass
print(n)'
}
# the browser of imports and print sheets, the driver that steers it and the script that starts both, as they run now
browser() { processes | tail -n +2 | grep -E 'ms-playwright|playwright/driver|browser_run|print_run' || true; }

# seccomp=unconfined: as the Supervisor starts apps (the browser's own sandbox needs it)
start() {   # further options for docker run
  docker rm -fv "$name" > /dev/null 2>&1 || true
  docker run -d --name "$name" --security-opt apparmor=fooodie --security-opt seccomp=unconfined -v /data -v /share "$@" "$image" > /dev/null
  for _ in $(seq 60); do
    if docker exec "$name" python3 -c 'import socket; socket.create_connection(("127.0.0.1", 8098), 2).close()' 2> /dev/null; then
      return
    fi
    sleep 1
  done
  fail "The app does not answer on its port"
}

# The app may use the network, the browser may not: both profiles tried on this host under other names, with Python in
# the place of Chromium (allowed to run in the browser's profile for this only)
sockets() {
  local copy got
  copy=$(mktemp)
  sed -E 's/^profile fooodie /profile fooodie-try /; s#^  profile browser .*#&\n    /usr/bin/** rix,#' fooodie/apparmor.txt > "$copy"
  sudo apparmor_parser --replace --skip-cache "$copy"
  for who in fooodie-try fooodie-try//browser; do
    got=$(sudo aa-exec -p "$who" -- /usr/bin/python3 -I -c '
import socket
for family in (socket.AF_INET, socket.AF_INET6):
    for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
        try:
            socket.socket(family, kind).close()
            print("yes", end=" ")
        except PermissionError:
            print("no", end=" ")') || fail "Python did not run in the profile $who"
    echo "IP sockets of $who (TCP UDP, v4 v6): $got"
    if [[ "$who" == */browser && "$got" != "no no no no " ]]; then fail "The import browser gets a network socket"; fi
    if [[ "$who" != */browser && "$got" != "yes yes yes yes " ]]; then fail "The profile refuses the app its network"; fi
  done
  sudo apparmor_parser --remove "$copy"
  rm -f "$copy"
}

# not only an open port: the page, the card and the API (with its database) answer
answers() {
  docker exec "$name" python3 -c '
import json, urllib.request
for path in ("/", "/card.js", "/api/status"):
    with urllib.request.urlopen("http://127.0.0.1:8098" + path, timeout=10) as r:
        body = r.read()
        print(path, r.status, len(body), "bytes")
        if path.startswith("/api/"):
            json.loads(body)
        elif len(body) < 1000:
            raise SystemExit(path + " is empty")' || fail "The app does not answer"
}

# An address of the local network is refused only once the browser runs: the whole start and end without the internet
import_once() {
  local out
  out=$(docker exec "$name" python3 -c '
import recipe_import
try:
    recipe_import.page_load("http://127.0.0.1:9/", still=True)
except RuntimeError as e:
    if str(e) != recipe_import._("Addresses in the local network are not imported."):
        raise
else:
    raise SystemExit("the address was not refused")') || fail "The import browser did not start or end as expected"
  echo "$out"
  # without it the app starts Chromium again unprotected, and the profile's rules for the sandbox would go untested
  if [[ "$out" != *"Chromium sandbox: on"* ]]; then fail "Chromium runs without its sandbox"; fi
}

# browser_run.py crashes midway: driver and Chromium lose their parent. The script is frozen first, so that the browser is
# known to be running at the moment of the kill (the import itself is over quickly)
import_killed() {
  local import now try
  for try in $(seq 20); do
    docker exec "$name" python3 -c '
import recipe_import
try:
    recipe_import.page_load("http://127.0.0.1:9/", still=True)
except RuntimeError:
    pass' > /dev/null 2>&1 &
    import=$!
    # one root shell that looks and freezes at once: "docker top" and sudo in between took longer than the browser ran.
    # The brackets keep the patterns from matching that shell's own command line
    if sudo bash -c 'for _ in $(seq 500); do
        if pgrep -f "/[m]s-playwright/.*--remote-debugging-pipe" > /dev/null; then pkill -STOP -f "[b]rowser_run"; exit; fi
        sleep 0.01
      done
      exit 1'; then
      now=$(processes)
      sudo pkill -9 -f '[b]rowser_run' 2> /dev/null || true
      wait "$import" || true
      if [[ "$now" == *--remote-debugging-pipe* ]]; then echo "import cut off while its browser ran (try $try)"; return; fi
    fi
    wait "$import" || true
    settled
  done
  fail "No running browser import was caught to kill"
}

# The print sheet uses the same browser: one PDF, and one that the app itself ends for taking too long – "too long" is the
# moment its browser runs, so that there is something to end
printed() {
  docker exec "$name" python3 -c '
import glob, subprocess, time, recipe_print
if not recipe_print._chromium_pdf("<p>Test</p>").startswith(b"%PDF"):
    raise SystemExit("no PDF")
print("print sheet: PDF made")

def browser():
    for path in glob.glob("/proc/[0-9]*/cmdline"):
        try:
            with open(path, "rb") as f:
                line = f.read()
        except OSError:
            continue
        if line.startswith(b"/ms-playwright/") and b"--remote-debugging-pipe" in line:      # not this script itself
            return True
    return False

communicate = subprocess.Popen.communicate

def cut_off(p, input=None, timeout=None):
    if timeout != 90:
        return communicate(p, input, timeout)
    p.stdin.write(input)          # returns once the script has read (nearly) all of it
    p.stdin.close()
    end = time.monotonic() + 60
    while time.monotonic() < end:
        if browser():
            raise subprocess.TimeoutExpired(p.args, timeout)
        if p.poll() is not None:
            raise SystemExit("the print sheet ended before it could be cut off")
        time.sleep(0.02)
    raise SystemExit("the browser of the print sheet never ran")

for i in range(100):          # gone from the first sheet
    if not browser():
        break
    time.sleep(0.1)
else:
    raise SystemExit("the browser of the first print sheet is still there")
subprocess.Popen.communicate = cut_off
try:
    recipe_print._chromium_pdf("<p>Test</p>" * 100000)
except subprocess.TimeoutExpired:
    print("print sheet: cut off while its browser ran")
else:
    raise SystemExit("the print sheet was not cut off")' || fail "The print sheet did not work as expected"
}

# Fetching the subheadings of stored recipes, by the app itself: from a site on this host under an address that is public
# to the app (its guard for the local network stays as it is), reached by nobody else
site=11.22.33.44
site_added=0
hits=$(mktemp -d)/hits        # (written by root: not possible for a file of ours right in /tmp)
headings() { docker exec -i "$name" python3 - "$@" < tools/headings_check.py; }
site_starts() {
  if ! ip address show dev lo | grep -qF " $site/"; then      # (one that was there before stays afterwards)
    sudo ip address add "$site/32" dev lo
    site_added=1
  fi
  sudo python3 tools/headings_check.py serve "$site" "$hits" &
  for _ in $(seq 50); do
    if (exec 3<> "/dev/tcp/$site/80") 2> /dev/null; then return; fi
    sleep 0.2
  done
  fail "The recipe site of this check does not answer"
}
headings_fetched() {
  for _ in $(seq 60); do     # it begins two minutes after the start, and waits a minute between two pages of a site
    if headings done; then
      headings verify || fail "Fetching the subheadings changed a recipe wrongly"
      python3 tools/headings_check.py pause "$hits" || fail "The pages were not asked for as they should be"
      if docker logs "$name" 2>&1 | grep Traceback; then fail "Fetching the subheadings left an error in the log"; fi
      return
    fi
    sleep 5
  done
  headings verify || true
  fail "The subheadings were not fetched"
}

settled() {   # until the browser's processes are gone
  for _ in $(seq 20); do
    if [[ -z "$(browser)" ]]; then return; fi
    sleep 1
  done
  processes
  fail "The import browser is still running"
}

if grep -Eq '^init:[[:space:]]*false' fooodie/config.yaml; then echo "::error::config.yaml turns Docker's init off"; exit 1; fi
uname -r
sudo apparmor_parser --version | head -n 1
sudo dmesg --clear
sudo apparmor_parser --replace --skip-cache fooodie/apparmor.txt
# Ubuntu alone forbids the browser's sandbox (user namespaces) to programs without a rule for it; Home Assistant OS does not
sudo sysctl -q -w kernel.apparmor_restrict_unprivileged_userns=0 || true
sudo sysctl -q -w kernel.printk_ratelimit=0
trap 'docker rm -fv "$name" > /dev/null 2>&1 || true; sudo pkill -f "[h]eadings_check.py serve" || true
  if [[ "$site_added" -eq 1 ]]; then sudo ip address del "$site/32" dev lo || true; fi' EXIT

echo "== the profile: network for the app, none for the browser"
sockets

echo "== control: without the init the check must find zombies"
start
import_killed
settled
count=$(zombies)
echo "zombies: $count"
if [[ "$count" -eq 0 ]]; then fail "No zombies without the init – this check would not notice a missing one"; fi

echo "== control: a refusal must be seen"
sudo dmesg --clear
docker exec "$name" cat /proc/1/attr/current | grep -q '^fooodie (enforce)' || fail "The app does not run under its profile"
docker exec "$name" cat /var/lib/dpkg/status > /dev/null 2>&1 && fail "The profile is not in force"
if [[ -z "$(refused)" ]]; then fail "A refusal does not show up in the kernel's log"; fi

echo "== as Home Assistant runs it: with the init"
sudo dmesg --clear
site_starts
# (somebody is entered: recipes without any people would mean that the settings are lost, and Fooodie would stay closed)
start --init -e FOOODIE_VOTERS=Check --add-host "recipes.example:$site" --add-host "away.example:$site"
headings seed
answers
headings_fetched             # before anything else uses the browser: the kill below must not hit the app's own fetch
settled
import_once
settled
printed
settled
import_killed
settled
processes
for _ in $(seq 10); do       # the init may just be about to collect them
  count=$(zombies)
  if [[ "$count" -eq 0 ]]; then break; fi
  sleep 1
done
if [[ "$count" -ne 0 ]]; then fail "$count zombie processes are left"; fi
if [[ "$(docker inspect -f '{{.State.Running}}' "$name")" != true ]]; then fail "The app has ended by itself"; fi
begin=$SECONDS
docker stop -t 10 "$name" > /dev/null
code=$(docker inspect -f '{{.State.ExitCode}}' "$name")
echo "stopped after $((SECONDS - begin)) s with exit code $code"
if [[ "$code" -ne 0 ]]; then fail "The app did not end by itself when asked to stop"; fi
found=$(refused)
if [[ -n "$found" ]]; then
  echo "$found"
  fail "AppArmor refused something"
fi
echo "All good: started, imported, subheadings fetched, no zombies, stopped, nothing refused by AppArmor"
