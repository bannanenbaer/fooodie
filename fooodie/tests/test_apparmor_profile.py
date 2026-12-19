# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""apparmor.txt: what the import browser may do (scan 2026-12-19 F25, F29). The profile itself was tried on Home Assistant
OS as a local test app: recipe imports, PDF sheets and a new preferences key worked, and no refusal was logged."""
import pathlib
import unittest

TEXT = pathlib.Path(__file__).resolve().parents[1].joinpath("apparmor.txt").read_text(encoding="utf-8")
MAIN, BROWSER = TEXT.split("  profile browser", 1)


def rules(part):
    return [line.strip() for line in part.splitlines() if line.strip() and not line.strip().startswith("#")]


class Browser(unittest.TestCase):
    def test_no_ip_sockets(self):
        # F29: Playwright speaks over a pipe and the app answers every page request – a renderer reaches no network.
        # abstractions/nameservice, included above, allows inet and inet6: only a deny rule takes them away again
        self.assertFalse([r for r in rules(BROWSER) if r.startswith("network inet")])
        for rule in ("deny network inet,", "deny network inet6,"):
            self.assertIn(rule, rules(BROWSER))
        self.assertIn("network unix,", rules(BROWSER))

    def test_no_file_may_be_mapped_executable_from_tmp_or_shm(self):
        # F25: a file written to /tmp or /dev/shm must not be loaded as code – nor through a broader glob or alternation
        # (“/** m”, “/{tmp,dev/shm}/** m”), so every allowing file rule with m must name a fixed, read-only place
        mappable = []
        for r in rules(BROWSER):
            path, _space, perms = r.rstrip(",").rpartition(" ")
            words = path.split()
            if r.startswith(("deny", "audit deny")) or not words or not words[-1].startswith("/") or "m" not in perms:
                continue
            mappable.append(words[-1])
            self.assertNotIn("tmp", words[-1], r)
            self.assertNotIn("shm", words[-1], r)
            self.assertNotIn("home", words[-1], r)
            self.assertFalse(words[-1].startswith(("/**", "/*", "/{")), r)
        self.assertTrue(mappable)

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
