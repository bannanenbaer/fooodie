# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""tools/integration_build.py --check: manifest.json's requirements follow tools/requirements-integration.in, the file
Dependabot keeps up to date (it does not read manifest.json)."""
import importlib.util
import os
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
spec = importlib.util.spec_from_file_location("integration_build", os.path.join(ROOT, "tools", "integration_build.py"))
ib = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ib)

PINNED = "# tests\npytest-homeassistant==2026.12.3\n# the integration's own requirement\nPyPDF==7.4.0  # pdf\n"


class Pins(unittest.TestCase):
    def test_the_same_version_fits(self):
        self.assertEqual(ib.pin_problems(["pypdf==7.4.0"], PINNED), [])
        self.assertEqual(ib.pin_problems(["pypdf[crypto]==7.4.0"], PINNED), [])     # extras and spelling do not count
        self.assertEqual(ib.pin_problems([], PINNED), [])

    def test_a_newer_pin_asks_to_lift_the_manifest(self):
        self.assertEqual(ib.pin_problems(["pypdf==7.2.0"], PINNED),
                         ["manifest.json: pypdf==7.2.0, but tools/requirements-integration.in has 7.4.0 – lift "
                          "manifest.json"])

    def test_unwatched_or_loose_requirements_are_named(self):
        problems = ib.pin_problems(["lxml==6.0.0", "pypdf>=7"], PINNED)
        self.assertIn("lxml==6.0.0 is missing in tools/requirements-integration.in", problems[0])
        self.assertEqual(problems[1], "manifest.json: pypdf>=7 has no fixed version (name==version)")

    def test_wildcards_are_no_fixed_version(self):
        # "==7.*" allows many versions: neither file may pin like that, even when both say the same
        self.assertIn("no fixed version", ib.pin_problems(["pypdf==7.*"], "pypdf==7.*\n")[0])
        self.assertEqual(ib.pin_problems(["pypdf==7.4.0"], "pypdf==7.*\n"),
                         ["tools/requirements-integration.in: pypdf has no fixed version (name==version)"])
        self.assertIn("no fixed version", ib.pin_problems(["pypdf==7.4,<8"], PINNED)[0])

    def test_no_version_grammar_no_fixed_version(self):
        for version in ("7_4_0", "7.4.", "v", "7..4", "7.4.0+"):
            with self.subTest(version):
                self.assertIn("no fixed version", ib.pin_problems(["pypdf==" + version], "pypdf==%s\n" % version)[0])

    def test_other_exact_spellings_are_fixed_versions(self):
        for version in ("v7.4.0", "1.0_rc1", "2!1.0.post1", "1.0+local.7", "7.4.0.dev3", "1.0-1"):
            with self.subTest(version):
                self.assertEqual(ib.pin_problems(["pypdf==" + version], "pypdf==%s\n" % version), [])

    def test_the_repository_fits(self):
        self.assertEqual([p for p in ib.check() if "requirements-integration.in" in p or "fixed version" in p], [])

    def test_config_and_manifest_versions_match(self):
        """The gate catches a version mismatch between fooodie/config.yaml and custom_components/fooodie/manifest.json:
        images.yml ships whatever is on main at once, so the add-on and the integration must always carry the same
        version. (A release bumps both together; this fails until they do.)"""
        self.assertEqual(ib.app_version(), ib.integration_version())
        self.assertEqual([p for p in ib.check() if "Version differs" in p], [])


if __name__ == "__main__":
    unittest.main()
