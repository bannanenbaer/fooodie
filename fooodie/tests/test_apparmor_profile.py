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
MAIN, BROWSER = TEXT.split("  profile browser", 1)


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


# a file rule: [audit] [allow|deny] [owner] PATH PERMISSIONS [-> target],
FILE_RULE = re.compile(r"^(?:audit\s+)?(?:allow\s+)?(deny\s+)?(?:owner\s+)?(\S+)\s+([rwaklmixpPUuCcD]+)(?:\s*->\s*\S+)?\s*,$")
# what else may stand in a profile; a line that is none of these (a rule form the check does not know) fails the check
# (the whole line: a second rule behind a known one would otherwise go unseen)
OTHER = re.compile(r"^(?:#include <[\w/.-]+>|(?:profile \S+ )?flags=\([a-z_,]+\) \{|\}|"
                   r"(?:audit\s+)?(?:deny\s+)?(?:network|capability|signal|ptrace)\b(?:[^,()]|\([^()]*\))*,)$")
# the only places code may be mapped from: the browser itself and the system libraries – all read-only
MAPPABLE = {"/ms-playwright/**", "/lib/**", "/lib64/**", "/usr/lib/**", "/usr/local/lib/**"}
INCLUDES = {"#include <tunables/global>", "#include <abstractions/base>", "#include <abstractions/nameservice>",
            "#include <abstractions/fonts>"}
# the only programs that may be started: system tools, the Playwright driver and the browser – all read-only
EXECUTABLE = {"/bin/**", "/usr/bin/**", "/usr/local/bin/**", "/usr/local/lib/python3*/dist-packages/playwright/driver/node",
              "/usr/lib/python3/dist-packages/playwright/driver/node", "/ms-playwright/**"}


class Browser(unittest.TestCase):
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
        for part in (MAIN, BROWSER):
            mappable = []
            for r in rules(part):
                m = FILE_RULE.match(r)
                self.assertTrue(m and m.group(2)[0] in "/@\"" or OTHER.match(r), r)
                if m and not m.group(1) and "m" in m.group(3):
                    mappable.append(m.group(2))
                    self.assertIn(m.group(2), MAPPABLE, r)
                if m and not m.group(1) and "x" in m.group(3).lower():                  # ix, px, cx, Px, Ux …
                    self.assertIn(m.group(2), EXECUTABLE, r)
            self.assertTrue(mappable)
        # the abstractions are fixed: a new include (with rules of its own) is a change to review here
        self.assertEqual({r for r in rules(TEXT) if r.startswith("#include")}, INCLUDES)

    def test_the_check_sees_every_way_of_writing_a_rule(self):
        for bad in ("/tmp/** rm,  # for chromium", "@{HOME}/** m,", "/x mix -> child,", "owner /dev/s?m/** rwm,",
                    "/tmp/** rmpix,", "allow /tmp/** m,"):
            m = FILE_RULE.match(rules(bad)[0])
            self.assertTrue(m and m.group(2) not in MAPPABLE and "m" in m.group(3), bad)
        for bad in ("/tmp/** ix,", "owner /home/pwuser/** px,"):
            m = FILE_RULE.match(bad)
            self.assertTrue(m and m.group(2) not in EXECUTABLE and "x" in m.group(3), bad)
        for bad in ("m /tmp/**,", "file,", "owner file,", "priority=1 /tmp/** m,", "allow file,",
                    "network inet, /tmp/** m,", "profile x /tmp/** m,", "} /tmp/** m,"):
            m = FILE_RULE.match(bad)
            self.assertFalse(m and m.group(2)[0] in "/@\"" or OTHER.match(bad), bad)       # unknown: the check fails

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
