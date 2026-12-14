# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Shopping at retailers: the registry, the country, each retailer's state, the settings and the card's list.
Home Assistant is mocked: its config, its services, the integrations' entries and the states."""
import unittest
from unittest import mock

import ha
import retailers
import settings
from i18n import _
from tests.test_http_api import A, Base

SERVICES = [{"domain": "picnic", "services": {"add_product": {}}}, {"domain": "todo", "services": {"add_item": {}}},
            {"domain": "rewe", "services": {"show_offers": {}}}]
STATES = [{"entity_id": "todo.bring"}, {"entity_id": "script.to_knuspr"}]


def fake_ha(country="DE", entries=None, services=SERVICES, fail=()):
    """ha.call for these answers; a path in fail raises OSError (Home Assistant does not answer)."""
    def call(path, data=None, timeout=30):
        for f in fail:
            if path.startswith(f):
                raise OSError("down")
        if path == "/config":
            return {"country": country}
        if path == "/services":
            return services
        if path == "/states":
            return STATES
        if path.startswith("/config/config_entries/entry?domain="):
            return (entries or {}).get(path.split("=")[1], [])
        raise AssertionError(path)
    return call


class Retailers(unittest.TestCase):
    def setUp(self):
        retailers._country.update(ts=0.0, value="")
        for p in (mock.patch.object(ha, "available", return_value=True),):
            p.start()
            self.addCleanup(p.stop)

    def states(self, values, **kw):
        with mock.patch.object(ha, "call", side_effect=fake_ha(**kw)):
            return {r["id"]: r for r in retailers.status(values)}

    def test_only_offered_where_a_retailer_serves(self):
        with mock.patch.object(ha, "call", side_effect=fake_ha(country="de")):
            self.assertEqual((retailers.country(), retailers.offered()), ("DE", True))
        retailers._country["ts"] = 0.0
        with mock.patch.object(ha, "call", side_effect=fake_ha(country="AT")):
            self.assertFalse(retailers.offered())
            with mock.patch.object(ha, "call", side_effect=AssertionError("cached")):
                self.assertEqual(retailers.country(), "AT")          # asked once per 5 minutes
        retailers._country["ts"] = 0.0
        with mock.patch.object(ha, "call", side_effect=OSError("down")), mock.patch("traceback.print_exc"):
            self.assertEqual(retailers.country(), "")                # Home Assistant does not answer: not offered
        retailers._country["ts"] = 0.0
        with mock.patch.object(ha, "available", return_value=False):
            self.assertEqual(retailers.country(), "")

    def test_each_retailer_has_a_state(self):
        values = {"retailers": ["picnic", "todo"], "retailer_todo": "todo.bring", "retailer_script": ""}
        found = self.states(values, entries={"picnic": [{"entry_id": "e1", "state": "loaded"}]})
        self.assertEqual({k: (v["state"], v["enabled"]) for k, v in found.items()},
                         {"picnic": ("ok", True), "knuspr": ("missing", False), "rewe": ("missing", False),
                          "flink": ("missing", False), "todo": ("ok", True), "script": ("not_set", False)})
        self.assertNotIn("install", found["knuspr"])                 # no link for an integration Fooodie does not know
        self.assertEqual((found["todo"]["name"], found["script"]["name"]), (_("To-do list in Home Assistant"), _("Own script")))

    def test_picnic_installed_signed_in_or_not(self):
        missing = self.states({}, services=[])["picnic"]
        self.assertEqual((missing["state"], missing["install"]), ("missing", "/_my_redirect/config_flow_start?domain=picnic"))
        self.assertEqual(self.states({}, entries={})["picnic"]["state"], "missing")                  # action, no entry
        self.assertEqual(self.states({}, entries={"picnic": [{"entry_id": "e1", "state": "setup_error"}, "x"]})["picnic"]["state"],
                         "signed_out")                                                              # not signed in
        self.assertEqual(self.states({}, fail=("/config/config_entries",))["picnic"]["state"], "ok")   # entries unreadable

    def test_scripts_lists_regions_and_ha_down(self):
        found = self.states({"retailer_script": "script.to_knuspr", "retailer_todo": "todo.gone"})
        self.assertEqual((found["script"]["state"], found["todo"]["state"]), ("ok", "not_set"))
        retailers._country["ts"] = 0.0
        self.assertEqual({r["state"] for r in self.states({}, country="FR").values()}, {"region"})
        retailers._country["ts"] = 0.0
        self.assertEqual({r["state"] for r in self.states({}, fail=("/services",)).values()}, {"unreachable"})
        with mock.patch.object(ha, "call", side_effect=fake_ha()):
            retailers.country()
        with mock.patch.object(ha, "available", return_value=False):
            self.assertEqual({r["state"] for r in retailers.status({})}, {"unreachable"})

    def test_choices_are_checked(self):
        self.assertEqual(retailers.check_choice(["todo", "picnic", "picnic"]), ["picnic", "todo"])
        self.assertEqual(retailers.check_choice(None), [])
        with self.assertRaises(ValueError):
            retailers.check_choice(["amazon"])
        self.assertEqual(retailers.check_script(" script.to_knuspr "), "script.to_knuspr")
        self.assertEqual(retailers.check_script(None), "")
        for wrong in ("picnic.add_product", "script.", "shell_command.x", "script.a b"):
            with self.assertRaises(ValueError):
                retailers.check_script(wrong)

    def test_settings_show_the_retailers_only_where_offered(self):
        quiet = mock.patch.dict(settings.SOURCES, {"people": list, "phones": list, "ha_ai": list, "storage_place": list,
                                                   "model": list})
        quiet.start()
        self.addCleanup(quiet.stop)
        with mock.patch.object(ha, "call", side_effect=fake_ha(entries={"picnic": [{"entry_id": "e", "state": "loaded"}]})):
            fields = {f["key"]: f for f in settings.form()["fields"]}
        self.assertEqual(fields["retailers"]["classify"][0], ["picnic", "Picnic"])
        self.assertEqual(fields["retailers"]["retailers"][0]["state"], "ok")
        self.assertIn("retailer_todo", fields)
        self.assertEqual(fields["retailer_script"]["domains"], ["script"])
        retailers._country["ts"] = 0.0
        with mock.patch.object(ha, "call", side_effect=fake_ha(country="NL")):
            keys = {f["key"] for f in settings.form()["fields"]}
        self.assertFalse({"retailers", "retailer_todo", "retailer_script"} & keys)
        self.assertEqual(settings._check("retailers", ["todo"]), ["todo"])
        with self.assertRaises(ValueError):
            settings._check("retailer_script", "light.kitchen")


class RetailerList(Base):
    def setUp(self):
        super().setUp()
        retailers._country.update(ts=0.0, value="")
        self.addCleanup(retailers._country.update, ts=0.0, value="")

    def test_the_card_gets_the_switched_on_retailers(self):
        values = {"retailers": ["picnic"], "retailer_todo": "", "retailer_script": ""}
        with mock.patch("ha.available", return_value=True), mock.patch.object(ha, "call", side_effect=fake_ha()), \
                mock.patch.object(settings, "value", side_effect=lambda k: values[k]):
            code, r = self.ingress(A, "/api/retailers")
        self.assertEqual(code, 200)
        self.assertEqual([(x["id"], x["state"]) for x in r["retailers"]], [("picnic", "missing")])
        retailers._country["ts"] = 0.0
        with mock.patch("ha.available", return_value=True), mock.patch.object(ha, "call", side_effect=fake_ha(country="AT")):
            self.assertEqual(self.ingress(A, "/api/retailers")[1], {"offered": False, "retailers": []})
