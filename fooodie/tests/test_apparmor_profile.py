# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""apparmor.txt: what the import browser may do (scan 2026-12-19 F25, F29). The profile itself was tried on Home Assistant
OS as a local test app: recipe imports, PDF sheets and a new preferences key worked, and no refusal of a missing allow
rule was logged (plain deny rules are silent by design)."""
import pathlib
import re
import unittest

TEXT = pathlib.Path(__file__).resolve().parents[1].joinpath("apparmor.txt").read_text(encoding="utf-8")


def rules(part):
    """The rules of a part, without comments – a comment at the end of a line, too (#include stays: it is a rule)."""
    out = []
    for line in part.splitlines():
        line = line.strip()
        if not line.startswith("#include"):
            line = line.split("#", 1)[0].strip()
        if line:
            out.append(line)
    return out


def profiles(text):
    """The rules of the main profile and of the browser child, by the depth of the braces: a rule after the browser's
    closing brace belongs to the main profile again, wherever it stands in the text."""
    parts, stack = {"main": [], "browser": [], "outside": []}, ["outside"]
    for r in rules(text):
        if r.endswith("{"):
            # each profile in its place only: main at the top, browser right inside main – anything else is a part of its own
            if r.startswith("profile fooodie ") and stack == ["outside"]:
                stack.append("main")
            elif r.startswith("profile browser ") and stack == ["outside", "main"]:
                stack.append("browser")
            else:
                stack.append(r)
        parts.setdefault(stack[-1], []).append(r)
        if r == "}":
            if len(stack) == 1:
                parts.setdefault("a closing brace too many", []).append(r)
            else:
                stack.pop()
    if stack != ["outside"]:
        parts["not closed"] = stack[1:]
    return parts


PARTS = profiles(TEXT)
MAIN, BROWSER = "\n".join(PARTS["main"]), "\n".join(PARTS["browser"])


# a file rule: [audit] [allow|deny] [owner] PATH PERMISSIONS [-> target],
FILE_RULE = re.compile(r"^(?:audit\s+)?(?:allow\s+)?(deny\s+)?(?:owner\s+)?(\S+)\s+([rwaklmixpPUuCcD]+)(?:\s*->\s*(\S+))?\s*,$")
# every line that is no file rule, exactly as it stands: a new one (a capability, a network or signal rule, an include
# with rules of its own, a second rule on the same line) fails the check until it is reviewed and added here
KNOWN = {
    "abi <abi/3.0>,",
    "#include <tunables/global>", "#include <abstractions/base>", "#include <abstractions/nameservice>",
    "#include <abstractions/fonts>",
    "profile fooodie flags=(attach_disconnected,mediate_deleted) {", "profile browser flags=(attach_disconnected,mediate_deleted) {",
    "}",
    "capability setgid,", "capability setuid,", "capability kill,", "capability sys_admin,", "capability sys_chroot,",
    "deny capability sys_ptrace,",
    "network inet stream,", "network inet6 stream,", "network inet dgram,", "network inet6 dgram,", "network unix,",
    "network netlink raw,", "deny network inet,", "deny network inet6,",
    "ptrace (read, trace) peer=@{profile_name},",
    "signal,", "signal (receive) peer=unconfined,", "signal (receive) peer=runc,", "signal (send) peer=@{profile_name}//browser,",
    "signal (send, receive) peer=@{profile_name},",
}
# the only places code may be mapped from: the browser itself and the system libraries – all read-only
MAPPABLE = {"/ms-playwright/**", "/lib/**", "/lib64/**", "/usr/lib/**", "/usr/local/lib/**"}
# the only programs that may be started: system tools, the Playwright driver and the browser – all read-only
EXECUTABLE = {"/usr/sbin/docker-init", "/sbin/docker-init", "/bin/**", "/usr/bin/**", "/usr/local/bin/**",
              "/usr/local/lib/python3*/dist-packages/playwright/driver/node",
              "/usr/lib/python3/dist-packages/playwright/driver/node", "/ms-playwright/**"}


# every rule that allows something, per profile, exactly as reviewed: any new or wider permission (a capability,
# write access to a place code comes from, px to another profile, a rule moved into the other profile) fails
# the check until it is looked at and added here
ALLOWED_MAIN = {
    '#include <abstractions/base>',
    '#include <abstractions/nameservice>',
    'capability setuid,',
    'capability setgid,',
    'capability kill,',
    'network inet stream,',
    'network inet6 stream,',
    'network inet dgram,',
    'network inet6 dgram,',
    'network unix,',
    'network netlink raw,',
    'signal (send, receive) peer=@{profile_name},',
    'signal (send) peer=@{profile_name}//browser,',
    'signal (receive) peer=unconfined,',
    'signal (receive) peer=runc,',
    '/ r,',
    '/etc/** r,',
    '/usr/** r,',
    '/lib/** mr,',
    '/lib64/** mr,',
    '/usr/lib/** mr,',
    '/usr/local/lib/** mr,',
    '/proc/ r,',
    '/proc/** r,',
    '/sys/fs/cgroup/** r,',
    '/sys/devices/system/cpu/** r,',
    'owner /proc/*/fd/ r,',
    '/dev/shm/** rwk,',
    '/dev/tty rw,',
    '/usr/sbin/docker-init rix,',
    '/sbin/docker-init rix,',
    '/bin/** rix,',
    '/usr/bin/** rix,',
    '/usr/local/bin/** rix,',
    '/usr/local/lib/python3*/dist-packages/playwright/driver/node rix,',
    '/usr/lib/python3/dist-packages/playwright/driver/node rix,',
    '/app/ r,',
    '/app/** r,',
    '/data/ rw,',
    '/data/** rwkl,',
    '/share/ r,',
    '/share/** rwk,',
    '/tmp/ r,',
    '/tmp/** rwlk,',
    'owner /var/tmp/etilqs_* rw,',
    '/home/pwuser/ r,',
    'owner /home/pwuser/** rwlk,',
    '/ms-playwright/ r,',
    '/ms-playwright/** r,',
    '/ms-playwright/** cx -> browser,',
}
ALLOWED_BROWSER = {
    '#include <abstractions/base>',
    '#include <abstractions/nameservice>',
    '#include <abstractions/fonts>',
    'network unix,',
    'network netlink raw,',
    'signal,',
    'ptrace (read, trace) peer=@{profile_name},',
    'capability sys_admin,',
    'capability sys_chroot,',
    '/ms-playwright/** rmix,',
    '/ r,',
    '/etc/** r,',
    '/usr/** r,',
    '/lib/** mr,',
    '/usr/lib/** mr,',
    '/usr/share/** r,',
    '/proc/ r,',
    '/proc/** r,',
    'owner /proc/*/oom_score_adj rw,',
    'owner /proc/*/setgroups rw,',
    'owner /proc/*/uid_map rw,',
    'owner /proc/*/gid_map rw,',
    '/sys/ r,',
    '/sys/fs/cgroup/** r,',
    '/sys/devices/** r,',
    '/sys/bus/** r,',
    '/sys/class/** r,',
    '/dev/shm/ r,',
    '/dev/shm/** rwk,',
    '/tmp/ r,',
    'owner /tmp/** rwlk,',
    '/home/pwuser/ r,',
    'owner /home/pwuser/** rwlk,',
}

DENIED_MAIN = {
    'deny /app/** wl,',
    'deny /home/pwuser/.node_modules/** rmx,',
    'deny /home/pwuser/.node_libraries/** rmx,',
    'deny /ms-playwright/** wl,',
}
DENIED_BROWSER = {
    'deny network inet,',
    'deny network inet6,',
    'deny capability sys_ptrace,',
    'deny /dev/dri/ r,',
    'deny /dev/dri/** rw,',
    'deny /var/cache/fontconfig/ w,',
    'deny /var/cache/fontconfig/** w,',
    'deny /ms-playwright/** wl,',
    'deny /home/pwuser/.node_modules/** wl,',
    'deny /home/pwuser/.node_libraries/** wl,',
    'deny /home/pwuser/.node_modules wl,',
    'deny /home/pwuser/.node_libraries wl,',
    'deny /home/pwuser/.node_modules/ wl,',
    'deny /home/pwuser/.node_libraries/ wl,',
    'deny /home/pwuser/.pki/** wl,',
    'deny /home/pwuser/.pki/ wl,',
    'deny /home/pwuser/.pki wl,',
    'deny /home/pwuser/{.fonts,.fonts.conf,.fonts.conf.d,.config/fontconfig,.local/share/fonts} wl,',
    'deny /home/pwuser/{.fonts,.fonts.conf.d,.config/fontconfig,.local/share/fonts}/ wl,',
    'deny /home/pwuser/{.fonts,.fonts.conf.d,.config/fontconfig,.local/share/fonts}/** wl,',
    'deny /data/** rwklx,',
    'deny /share/** rwklx,',
    'deny /app/** wl,',
}


class Browser(unittest.TestCase):
    def test_the_allowed_rules_are_exactly_the_reviewed_ones(self):
        for part, allowed in ((MAIN, ALLOWED_MAIN), (BROWSER, ALLOWED_BROWSER)):
            got = [r for r in rules(part) if not r.startswith(("deny", "audit deny", "profile ")) and r != "}"]
            self.assertEqual(sorted(got), sorted(allowed))
            self.assertEqual(len(got), len(set(got)))
        # nothing but these two profiles and the tunables: no third profile, hat or rule outside them
        self.assertEqual(set(PARTS), {"main", "browser", "outside"})
        # the abi line first: without it "deny network inet" of the browser reaches the app on newer kernels
        self.assertEqual(PARTS["outside"], ["abi <abi/3.0>,", "#include <tunables/global>"])

    def test_the_deny_rules_are_all_still_there(self):
        # a deny that goes away widens nothing today, but it is a promise of this profile: removing one is a change
        for part, denied in ((MAIN, DENIED_MAIN), (BROWSER, DENIED_BROWSER)):
            self.assertEqual(sorted(r for r in rules(part) if r.startswith(("deny", "audit deny"))), sorted(denied))

    def test_a_rule_after_the_browser_profile_belongs_to_the_main_profile(self):
        parts = profiles(TEXT.replace("\n  }\n}", "\n  }\n  capability sys_admin,\n}"))
        self.assertIn("capability sys_admin,", parts["main"])
        # a profile out of its place, a brace too many or one missing: parts of their own, so the checks above fail
        main = "profile fooodie flags=(attach_disconnected,mediate_deleted) {"
        browser = "profile browser flags=(attach_disconnected,mediate_deleted) {"
        for text, misplaced in ((main + "\n}\n" + browser + "\n}\n", browser),                 # browser at the top
                                (main + "\n" + browser + "\n" + main + "\n}\n}\n}\n", main)):  # main inside browser
            parts = profiles(text)
            self.assertIn(misplaced, parts)                                     # its own part: the checks above fail
            self.assertNotIn("a closing brace too many", parts)                 # and only for the place, the braces match
            self.assertNotIn("not closed", parts)
        self.assertNotEqual(set(profiles(TEXT + "}\n/x r,\n")), {"main", "browser", "outside"})
        self.assertNotEqual(set(profiles(TEXT.rstrip().rstrip("}"))), {"main", "browser", "outside"})

    def test_no_ip_sockets(self):
        # F29: Playwright speaks over a pipe and the app answers every page request – a renderer reaches no network.
        # abstractions/nameservice, included above, allows inet and inet6: only a deny rule takes them away again
        self.assertFalse([r for r in rules(BROWSER) if r.startswith("network inet")])
        for rule in ("deny network inet,", "deny network inet6,"):
            self.assertIn(rule, rules(BROWSER))
        self.assertIn("network unix,", rules(BROWSER))

    def test_no_file_may_be_mapped_executable_from_tmp_or_shm(self):
        # F25: a file written to /tmp, /dev/shm or $HOME must not be loaded as code – nor through a broader glob, a
        # variable or another way of writing the rule: every allowing rule with m names one of the read-only places
        for r in rules(TEXT):
            m = FILE_RULE.match(r)
            self.assertTrue(m and m.group(2)[0] in "/@\"" or r in KNOWN, r)
        for part in (MAIN, BROWSER):
            mappable = []
            for r in rules(part):
                m = FILE_RULE.match(r)
                if not m or m.group(1):
                    continue
                if "m" in m.group(3):
                    mappable.append(m.group(2))
                    self.assertIn(m.group(2), MAPPABLE, r)
                if "x" in m.group(3).lower():                                          # ix, px, cx, Px …
                    self.assertIn(m.group(2), EXECUTABLE, r)
                    self.assertFalse(set(m.group(3)) & set("uU"), r)                   # never without a profile
                    self.assertIn(m.group(4), (None, "browser"), r)                    # a child: only the browser one
            self.assertTrue(mappable)

    def test_the_check_sees_every_way_of_writing_a_rule(self):
        for bad in ("/tmp/** rm,  # for chromium", "@{HOME}/** m,", "/x mix -> child,", "owner /dev/s?m/** rwm,",
                    "/tmp/** rmpix,", "allow /tmp/** m,"):
            m = FILE_RULE.match(rules(bad)[0])
            self.assertTrue(m and m.group(2) not in MAPPABLE and "m" in m.group(3), bad)
        for bad in ("/tmp/** ix,", "owner /home/pwuser/** px,"):
            m = FILE_RULE.match(bad)
            self.assertTrue(m and m.group(2) not in EXECUTABLE and "x" in m.group(3), bad)
        for bad, why in (("/usr/bin/** Ux,", "U"), ("/ms-playwright/** cx -> other,", "other")):
            m = FILE_RULE.match(bad)
            self.assertTrue(m and (why in m.group(3) or m.group(4) == why), bad)
        for bad in ("m /tmp/**,", "file,", "owner file,", "priority=1 /tmp/** m,", "allow file,",
                    "network inet, /tmp/** m,", "profile x /tmp/** m,", "} /tmp/** m,", "capability,", "network,",
                    "network (inet, /tmp/** m,),", "capability sys_admin /tmp/** m,", "#include <local/x>"):
            m = FILE_RULE.match(bad)
            self.assertFalse(m and m.group(2)[0] in "/@\"" or bad in KNOWN, bad)          # unknown: the check fails

    def test_the_browser_files_and_fonts_cannot_be_changed(self):
        # what is mapped executable is never writable; fontconfig reads these places at every start
        self.assertIn("deny /ms-playwright/** wl,", rules(MAIN))
        self.assertIn("deny /ms-playwright/** wl,", rules(BROWSER))
        for rule in ("deny /home/pwuser/{.fonts,.fonts.conf,.fonts.conf.d,.config/fontconfig,.local/share/fonts} wl,",
                     "deny /home/pwuser/{.fonts,.fonts.conf.d,.config/fontconfig,.local/share/fonts}/ wl,",
                     "deny /home/pwuser/{.fonts,.fonts.conf.d,.config/fontconfig,.local/share/fonts}/** wl,"):
            self.assertIn(rule, rules(BROWSER))

    def test_no_nss_module_can_be_planted(self):
        # F25: NSS loads every module listed in $HOME/.pki/nssdb/pkcs11.txt at each start
        # the folder itself needs its own rule with a trailing slash, or a prepared folder could be renamed to .pki
        for rule in ("deny /home/pwuser/.pki/** wl,", "deny /home/pwuser/.pki/ wl,", "deny /home/pwuser/.pki wl,",
                     "deny /home/pwuser/.node_modules/ wl,", "deny /home/pwuser/.node_libraries/ wl,"):
            self.assertIn(rule, rules(BROWSER))

    def test_what_chromium_asks_for_but_never_needs_is_denied_quietly(self):
        for rule in ("deny capability sys_ptrace,", "deny /dev/dri/ r,", "deny /var/cache/fontconfig/** w,"):
            self.assertIn(rule, rules(BROWSER))

    def test_no_app_data(self):
        self.assertIn("deny /data/** rwklx,", rules(BROWSER))


class App(unittest.TestCase):
    def test_data_folder_can_be_closed_and_keys_appear_by_link(self):
        # server.main() makes /data 0700 against the browser's user; keys appear by hard link, never replacing a file
        self.assertIn("/data/ rw,", rules(MAIN))
        self.assertIn("/data/** rwkl,", rules(MAIN))


if __name__ == "__main__":
    unittest.main()
