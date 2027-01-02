# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Shopping at retailers: the registry, the country, each retailer's state, the settings and the card's list.
Home Assistant is mocked: its config, its services, the integrations' entries and the states."""
import datetime as dt
import os
import unittest
from unittest import mock

import api
import bought
import ha
import i18n
import plan
import retailers
import settings
import shopping
from i18n import _
from tests.test_http_api import A, B, Base, new_key

SERVICES = [{"domain": "picnic", "services": {"add_product": {}}}, {"domain": "todo", "services": {"add_item": {}}},
            {"domain": "rewe", "services": {"show_offers": {}}}, "odd", {"domain": "x", "services": ["a"]}]
STATES = {"todo.bring", "script.to_knuspr", "todo.gone_away"}


def fake_ha(country="DE", entries=None, services=SERVICES, fail=(), config=None):
    """ha.call for these answers; a path in fail raises OSError (Home Assistant does not answer)."""
    def call(path, data=None, timeout=30):
        for f in fail:
            if path.startswith(f):
                raise OSError("down")
        if path == "/config":
            return config if config is not None else {"country": country}
        if path == "/services":
            return services
        if path.startswith("/states/"):
            return {"entity_id": path[8:], "state": "unavailable" if "gone" in path else "3"} if path[8:] in STATES else None
        if path.startswith("/config/config_entries/entry?domain="):
            return (entries or {}).get(path.split("=")[1], [])
        raise AssertionError(path)
    return call


def fresh():
    retailers._country.update(ts=0.0, value="", ok=False)


class Retailers(unittest.TestCase):
    def setUp(self):
        fresh()
        p = mock.patch.object(ha, "available", return_value=True)
        p.start()
        self.addCleanup(p.stop)

    def states(self, values, **kw):
        fresh()
        with mock.patch.object(ha, "call", side_effect=fake_ha(**kw)):
            return {r["id"]: r for r in retailers.status(values)}

    def test_only_offered_where_a_retailer_serves(self):
        with mock.patch.object(ha, "call", side_effect=fake_ha(country="de")):
            self.assertEqual((retailers.country(), retailers.offered()), ("DE", True))
        fresh()
        with mock.patch.object(ha, "call", side_effect=fake_ha(country="AT")):
            self.assertFalse(retailers.offered())
        with mock.patch.object(ha, "call", side_effect=AssertionError("cached")):
            self.assertEqual(retailers.country(), "AT")              # asked once per 5 minutes
        fresh()
        with mock.patch.object(ha, "call", side_effect=fake_ha(config=["no", "dict"])):
            self.assertEqual(retailers.country(), "")
        self.assertFalse(retailers._country["ok"])                   # an odd answer counts as none: asked again soon

    def test_a_failure_keeps_the_last_country_and_asks_again_soon(self):
        with mock.patch.object(ha, "call", side_effect=fake_ha()):
            self.assertEqual(retailers.country(), "DE")
        retailers._country["ts"] = 0.0
        with mock.patch.object(ha, "call", side_effect=OSError("down")), mock.patch("traceback.print_exc"):
            self.assertEqual(retailers.country(), "DE")              # HA busy: the last answer stays
        self.assertFalse(retailers._country["ok"])                   # … and is asked again after 30 s, not 5 min
        fresh()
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
        for entry, shown in (("setup_error", "signed_out"), ("setup_retry", "starting"), ("not_loaded", "disabled"),
                             ("migration_error", "starting")):
            got = self.states({}, entries={"picnic": [{"entry_id": "e1", "state": entry}, "x"]})["picnic"]["state"]
            self.assertEqual(got, shown)
        two = {"picnic": [{"entry_id": "e1", "state": "not_loaded"}, {"entry_id": "e2", "state": "loaded"}]}
        self.assertEqual(self.states({}, entries=two)["picnic"]["state"], "ok")                       # one of them runs
        self.assertEqual(self.states({}, fail=("/config/config_entries",))["picnic"]["state"], "ok")   # entries unreadable
        self.assertEqual(self.states({}, entries={"picnic": {"message": "?"}})["picnic"]["state"], "ok")   # odd answer
        off = self.states({}, services=[], entries={"picnic": [{"entry_id": "e1", "state": "not_loaded"}]})["picnic"]
        self.assertEqual((off["state"], "install" in off), ("disabled", False))                       # switched off: no action
        on = {"picnic": [{"entry_id": "e1", "state": "loaded"}]}
        self.assertEqual(self.states({}, services=[], entries=on)["picnic"]["state"], "starting")     # loaded, action not yet
        self.assertEqual(self.states({}, services=[], fail=("/config/config_entries",))["picnic"]["state"], "unreachable")

    def test_scripts_lists_regions_and_ha_down(self):
        found = self.states({"retailer_script": "script.to_knuspr", "retailer_todo": "todo.gone"})
        self.assertEqual((found["script"]["state"], found["todo"]["state"]), ("ok", "not_set"))
        self.assertEqual(self.states({"retailer_todo": "todo.gone_away"})["todo"]["state"], "not_set")   # unavailable
        self.assertEqual({r["state"] for r in self.states({}, country="FR").values()}, {"region"})
        self.assertEqual({r["state"] for r in self.states({}, fail=("/services",)).values()}, {"unreachable"})
        self.assertEqual({r["state"] for r in self.states({}, services={"a": 1}).values()}, {"unreachable"})
        fresh()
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
        for wrong in ("picnic.add_product", "script.", "shell_command.x", "script.a b", "script.reload", "script.turn_on"):
            with self.assertRaises(ValueError):
                retailers.check_script(wrong)
        self.assertEqual((retailers.check_todo("todo.bring"), retailers.check_todo("")), ("todo.bring", ""))
        with self.assertRaises(ValueError):
            retailers.check_todo("light.kitchen")
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.a"}), mock.patch.object(settings, "value", return_value="todo.a"), \
                mock.patch("options.save", return_value=True), mock.patch.object(settings, "form", return_value={"values": {}}), \
                mock.patch.object(settings, "_set_env"), mock.patch.dict(settings.current, clear=False):
            with self.assertRaises(ValueError):
                settings.apply({"retailer_todo": "todo.a"})                 # its own lines would come back onto it
            with self.assertRaises(ValueError):
                settings.apply({"shopping_list": "todo.b", "retailer_todo": "todo.b"})   # the same, in one save
            with mock.patch("options.save", return_value=True) as save:
                self.assertTrue(settings.apply({"shopping_list": "todo.b", "retailer_todo": "todo.a"})["ok"])   # a swap is fine
                settings.apply({"shopping_list": "todo.c"})
            self.assertEqual(save.call_args[0][0], {"shopping_list": "todo.c", "retailer_todo": "todo.a"})     # stored as a pair

    def test_settings_show_the_retailers_only_where_offered(self):
        quiet = mock.patch.dict(settings.SOURCES, {"people": list, "phones": list, "ha_ai": list, "storage_place": list,
                                                   "model": list, "todo": lambda: [["todo.bring", "Bring"], ["einkaufsliste", "E"],
                                                                            ["todo.shopping_list", "S"]]})
        quiet.start()
        self.addCleanup(quiet.stop)
        players = mock.patch.object(settings, "_unreachable_players", return_value=[])   # the speaker list asks no one here
        players.start()
        self.addCleanup(players.stop)
        with mock.patch.object(ha, "call", side_effect=fake_ha(entries={"picnic": [{"entry_id": "e", "state": "loaded"}]})), \
                mock.patch.object(settings, "_entities", return_value=[]), mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.shopping_list"}):
            fields = {f["key"]: f for f in settings.form()["fields"]}
        self.assertEqual(fields["retailers"]["classify"][0], ["picnic", "Picnic"])
        self.assertEqual(fields["retailers"]["retailers"][0]["state"], "ok")
        self.assertEqual(fields["retailer_todo"]["classify"], [["todo.bring", "Bring"]])   # no Einkaufsliste, not the list itself
        self.assertEqual(len(fields["shopping_list"]["classify"]), 3)                       # … but for the shopping list
        self.assertEqual(fields["retailer_script"]["domains"], ["script"])
        fresh()
        with mock.patch.object(ha, "call", side_effect=fake_ha(country="NL")), mock.patch.object(settings, "_entities", return_value=[]):
            keys = {f["key"] for f in settings.form()["fields"]}
        self.assertFalse({"retailers", "retailer_todo", "retailer_script"} & keys)
        self.assertEqual(settings._check("retailers", ["todo"]), ["todo"])
        self.assertEqual(settings._check("retailer_todo", "todo.bring"), "todo.bring")
        with self.assertRaises(ValueError):
            settings._check("retailer_script", "light.kitchen")


class RetailerList(Base):
    def setUp(self):
        super().setUp()
        fresh()
        self.addCleanup(fresh)

    def test_the_card_gets_the_switched_on_retailers(self):
        values = {"retailers": ["picnic"], "retailer_todo": "", "retailer_script": ""}
        with mock.patch("ha.available", return_value=True), mock.patch.object(ha, "call", side_effect=fake_ha()), \
                mock.patch.object(settings, "value", side_effect=lambda k: values[k]):
            code, r = self.ingress(A, "/api/retailers")
        self.assertEqual(code, 200)
        self.assertEqual([(x["id"], x["state"]) for x in r["retailers"]], [("picnic", "missing")])
        fresh()
        with mock.patch("ha.available", return_value=True), mock.patch.object(ha, "call", side_effect=fake_ha(country="AT")):
            self.assertEqual(self.ingress(A, "/api/retailers")[1], {"offered": False, "retailers": []})


class Packages(unittest.TestCase):
    @staticmethod
    def timed(fn):
        import time
        start = time.monotonic()
        fn()
        return time.monotonic() - start

    def test_lines_become_packs(self):
        got = {x: retailers.package(x) for x in ("3 Eier", "2 Dosen Tomaten", "Toastbrot 3x", "Salz", "500 g Mehl",
                                                 "1,5 l Milch", "2 Zehen Knoblauch", "0.5 Bund Dill", "200 Eier", "")}
        self.assertEqual(got["3 Eier"], ("Eier", 1, True))                     # pieces are no packs: Picnic sells 10 eggs as one
        self.assertEqual(retailers.package("2 Stück Paprika")[1:], (1, True))
        self.assertEqual(retailers.package("1 Gurke"), ("Gurke", 1, False))     # one piece is one product
        self.assertEqual(retailers.package("3 Packungen Nudeln")[1:], (3, False))
        for line, what in (("2 Flaschen Wasser", "Wasser"), ("2 Köpfe Salat", "Salat"), ("2 bottles of water", "water"),
                           ("2 botellas de agua", "agua"), ("2 bouteilles d'eau", "eau"), ("2 bottiglie di acqua", "acqua"),
                           ("2 flessen water", "water"), ("3 Tafeln Schokolade", "Schokolade")):
            self.assertEqual(retailers.package(line)[0], what)
            self.assertFalse(retailers.package(line)[2])          # packs the parser keeps no unit for: counted
        self.assertEqual(retailers.package("2 Flaschen Wasser und Salz")[1:], (1, True))   # two in one line stays as it is
        self.assertEqual(retailers.package("2 filets de poulet")[1:], (1, True))   # fillets are no nets: pieces
        for line, amount in (("2-3 Flaschen Wasser", 3), ("1,5 Flaschen Wasser", 2), ("1000 Flaschen Wasser", 99),
                             ("2  Flaschen   Wasser", 2)):
            self.assertEqual(retailers.package(line), ("Wasser", amount, False))   # any amount the parser reads
        self.assertLess(self.timed(lambda: retailers.package("2 Flaschen" + " " * 20000 + "\nx")), 1)   # no slow regex
        self.assertEqual(got["2 Dosen Tomaten"], ("Tomaten", 2, False))
        self.assertEqual(got["Toastbrot 3x"], ("Toastbrot", 3, False))
        self.assertEqual(retailers.package("Salz und Pfeffer"), ("Salz und Pfeffer", 1, True))   # two in one line: as it is
        self.assertEqual(got["Salz"], ("Salz", 1, False))
        self.assertEqual(got["500 g Mehl"], ("Mehl", 1, True))                 # the retailer picks the pack: check it
        self.assertEqual(got["1,5 l Milch"], ("Milch", 1, True))
        self.assertEqual(got["2 Zehen Knoblauch"], ("Knoblauch", 1, True))
        self.assertEqual(got["0.5 Bund Dill"], ("Dill", 1, False))
        self.assertEqual(retailers.package("200 Dosen Mais")[1], 99)           # at most 99 of one thing
        self.assertEqual(got[""], ("", 1, False))
        self.assertEqual(retailers.package("Eier 3x"), ("Eier", 3, False))

    def test_frozen_products_are_searched_as_frozen_ones(self):
        for line, found in (("TK-Himbeeren: 300 g", ("TK-Himbeeren", 1, True)),
                            ("TK-Himbeeren 2x", ("TK-Himbeeren", 2, False)),
                            ("TK-Blattspinat: 300 g", ("TK-Blattspinat", 1, True)),
                            ("3 TK-Hähnchenbrust", ("TK-Hähnchenbrust", 1, True)),
                            ("300 g TK-Himbeeren oder frische", ("Himbeeren", 1, True))):          # either will do
            self.assertEqual(retailers.package(line), found)
        with i18n.temporarily("en"):
            self.assertEqual(retailers.package("2 packs frozen spinach"), ("Frozen spinach", 2, False))


def cart_ha(missing=("Unbekanntes",), entries=None, fail_script=False, slow=(), **kw):
    """ha.call answering the retailer checks, plus the cart, list and script actions (seen in calls)."""
    calls = []
    base = fake_ha(entries=entries if entries is not None else {"picnic": [{"entry_id": "e1", "state": "loaded"}]},
                   services=SERVICES + [{"domain": "script", "services": {"turn_on": {}}}], **kw)

    def call(path, data=None, timeout=30):
        if path.startswith("/services/"):
            calls.append((path, data))
            if (data or {}).get("product_name") in slow:
                raise TimeoutError("HA took too long")
            if (data or {}).get("product_name") in missing or (fail_script and "script" in path):
                raise OSError("HTTP 500: no product")
            return []
        return base(path, data, timeout)
    return call, calls


class Send(unittest.TestCase):
    def setUp(self):
        import db
        db.reconnect(":memory:")
        fresh()
        retailers._tried.clear()
        retailers._ticked.clear()
        self.values = {"retailers": ["picnic", "todo", "script"], "retailer_todo": "todo.bring", "retailer_script": "script.to_knuspr"}
        for p in (mock.patch.object(ha, "available", return_value=True),
                  mock.patch.object(settings, "value", side_effect=lambda k: self.values[k])):
            p.start()
            self.addCleanup(p.stop)

    def send(self, retailer, items, again=False, **kw):
        """items: lines (their text is their key) or (key, text) pairs as the shopping list gives them."""
        fresh()
        call, calls = cart_ha(**kw)
        entries = [x if isinstance(x, tuple) else (x, x) for x in items]
        with mock.patch.object(ha, "call", side_effect=call):
            return retailers.send(retailer, lambda: entries, again), calls

    def test_picnic_gets_one_cart_action_per_line_and_lines_are_sent_once(self):
        r, calls = self.send("picnic", ["3 Eier", "500 g Mehl", "Unbekanntes", "3 Eier", " "])
        self.assertEqual([(x["text"], x["state"], x["check"]) for x in r["items"]],
                         [("3 Eier", "found", True), ("500 g Mehl", "found", True), ("Unbekanntes", "not_found", False)])
        self.assertEqual(calls[0], ("/services/picnic/add_product", {"config_entry_id": "e1", "product_name": "Eier", "amount": 1}))
        self.assertTrue(all(c[0] == "/services/picnic/add_product" for c in calls))   # nothing but the cart action
        again, calls = self.send("picnic", ["3 Eier", "500 g Mehl", "Butter"])
        self.assertEqual(([x["text"] for x in again["items"]], again["left_out"]), (["Butter"], 2))   # “im Warenkorb” already
        self.assertEqual(retailers.sent_items("picnic"), {"3 Eier", "500 g Mehl", "Butter"})
        forced, calls = self.send("picnic", ["3 Eier"], again=True)
        self.assertEqual(([x["text"] for x in forced["items"]], forced["left_out"]), (["3 Eier"], 0))
        self.assertEqual(retailers.sent_items("picnic"), {"3 Eier"})                 # ticked off since: forgotten
        back, _calls = self.send("picnic", ["3 Eier", "500 g Mehl"])
        self.assertEqual([x["text"] for x in back["items"]], ["500 g Mehl"])        # back on the list next week: new

    def test_a_retailers_own_error_is_not_found_and_the_rest_goes_on(self):
        class PicnicServiceException(Exception):
            pass
        with mock.patch.object(ha, "call_service", side_effect=[PicnicServiceException("no match"), None]):
            picnic = next(r for r in retailers.RETAILERS if r["id"] == "picnic")
            out = retailers._send_lines(picnic, ("picnic", "add_product", {}), [("a", "Zeug"), ("b", "Salz")], "picnic")
        self.assertEqual([x["state"] for x in out], ["not_found", "found"])

    def test_lines_not_found_do_not_hold_up_the_others(self):
        lines = ["A", "B", "C", "D", "E"]

        def press(*missing, **kw):
            r, _calls = self.send("picnic", lines, missing=missing, **kw)
            return [(x["text"], x["state"]) for x in r["items"]], r["more"]
        nothing = "not_found"
        with mock.patch.object(retailers, "MAX_ITEMS", 2):
            self.assertEqual(press(*lines), ([("A", nothing), ("B", nothing)], 3))
            self.assertEqual(press(*lines), ([("C", nothing), ("D", nothing)], 3))
            self.assertEqual(press("A", "B"), ([("E", "found"), ("A", nothing)], 3))   # the oldest after the new
            self.assertEqual(press("A", "B", again=True), ([("A", nothing), ("B", nothing)], 3))
            lines.remove("B")                                                           # ticked off, then back: new
            press("A", "C", "D")
            self.assertNotIn("B", retailers._tried["picnic"])

    def test_a_line_seen_ticked_off_is_new_when_it_comes_back(self):
        for retailer in ("picnic", "todo"):
            self.send(retailer, [("milch", "Milch"), ("milch\n2", "Milch"), ("milchreis", "Milchreis")])
        for minute, open_now, done in ((0, ["Milch", "Milchreis"], []), (5, ["Milchreis"], [" Milch"])):
            bought.watch(dt.datetime(2026, 12, 29, 9, minute), lambda done=done: done, lambda now=open_now: now)
        for retailer in ("picnic", "todo"):
            r, _calls = self.send(retailer, [("milch", "Milch"), ("milchreis", "Milchreis")])
            self.assertEqual(([x["text"] for x in r["items"]], r["left_out"]), (["Milch"], 1))

    def look(self, minute, open_now, done=()):
        bought.watch(dt.datetime(2026, 12, 29, 9, minute), lambda: done, lambda: open_now)

    def test_a_line_still_open_in_another_spelling_keeps_its_mark(self):
        self.send("picnic", [("milch", "milch"), ("2 eier", "2 Eier")])
        self.look(0, ["Milch", "milch", "2  Eier", "2 Eier"])
        self.look(5, ["milch", "2 Eier"], ["Milch", "2  Eier"])
        self.assertEqual(retailers.sent_items("picnic"), {"milch", "2 eier"})

    def test_a_line_open_and_sent_between_two_looks_is_forgotten_when_ticked_off_again(self):
        self.look(0, [], ["Milch"])
        self.send("picnic", [("milch", "Milch")])                       # unticked, sent and ticked off again
        self.look(5, [], ["Milch"])
        self.assertEqual(retailers.sent_items("picnic"), set())

    def test_a_look_that_began_before_the_send_keeps_the_mark(self):
        self.look(0, ["Milch"])
        self.send("picnic", [("milch", "Milch")])
        with mock.patch("bought.time.time", return_value=0):
            self.look(5, [], ["Milch"])
        self.assertEqual(retailers.sent_items("picnic"), {"milch"})

    def test_ticked_off_while_it_is_sent(self):
        """The look runs while the cart answers, or the cart answers while the look reads: no mark is left."""
        for answer_first in (False, True):
            with self.subTest(answer_first=answer_first):
                self.look(0, ["Milch"])
                clock = iter(range(100, 200))

                def cart(r, target, todo, key, answer_first=answer_first):
                    def read():
                        if answer_first:
                            retailers._remember("milch", key, "found")
                        return ["Milch"]
                    bought.watch(dt.datetime(2026, 12, 29, 9, 5), read, list)
                    if not answer_first:
                        retailers._remember("milch", key, "found")
                    return []
                with mock.patch.object(retailers, "_send_lines", cart), \
                        mock.patch("time.time", side_effect=lambda clock=clock: next(clock)):
                    self.send("picnic", [("milch", "Milch")])
                self.assertEqual(retailers.sent_items("picnic"), set())
                # sent anew later: that old look does not count any more
                self.send("picnic", [("milch", "Milch")])
                self.assertEqual(retailers.sent_items("picnic"), {"milch"})

    def test_a_line_written_anew_by_a_fill_is_not_sent_again(self):
        self.send("picnic", [("milch", "Milch")])
        r, _calls = self.send("picnic", [("milch", "Milch")])                      # same text, new id in the list
        self.assertEqual((r["items"], r["left_out"]), ([], 1))
        with mock.patch.object(ha, "call", side_effect=cart_ha()[0]):
            with self.assertRaisesRegex(retailers.Error, "."):
                retailers.send("picnic", mock.Mock(side_effect=OSError("down")))   # the list cannot be read

    def test_a_new_list_or_script_starts_empty(self):
        self.send("todo", ["Salz"])
        self.values["retailer_todo"] = "todo.other"
        self.values["retailer_script"] = "script.to_knuspr"
        with mock.patch.object(retailers, "_exists", return_value=True):
            r, _calls = self.send("todo", ["Salz"])
        self.assertEqual([x["text"] for x in r["items"]], ["Salz"])                # not in the new list yet
        self.assertEqual(retailers.marker("script", self.values), "script:script.to_knuspr")

    def test_slow_ha_and_the_time_for_one_press(self):
        r, _calls = self.send("picnic", ["Salz", "Pfeffer"], slow=("Salz",))
        self.assertEqual([x["state"] for x in r["items"]], ["unclear", "found"])   # maybe in the cart: check, not again
        self.assertEqual(retailers.sent_items("picnic"), {"Salz", "Pfeffer"})
        with mock.patch.object(retailers, "DEADLINE", -1):
            r, calls = self.send("picnic", ["Zucker"])
        self.assertEqual((r["items"][0]["state"], calls), ("not_sent", []))
        self.assertNotIn("Zucker", retailers.sent_items("picnic"))
        with mock.patch.object(retailers, "MAX_ITEMS", 1):
            r, _calls = self.send("picnic", ["Mehl", "Zimt", "Nelken"])
            self.assertEqual((len(r["items"]), r["more"]), (1, 2))
            r, _calls = self.send("picnic", ["Mehl", "Zimt", "Nelken"], again=True)     # all once more: start over …
            self.assertEqual(([x["text"] for x in r["items"]], r["more"]), (["Mehl"], 2))
            r, _calls = self.send("picnic", ["Mehl", "Zimt", "Nelken"])                 # … and go on with the rest
            self.assertEqual([x["text"] for x in r["items"]], ["Zimt"])

    def test_an_integration_without_a_needed_entry_sends_anyway(self):
        self.values["retailers"] = ["rewe"]
        asked = []

        def entries(domain):                                  # REWE's entry is read for its state, then no longer
            asked.append(domain)
            if domain == "rewe" and asked.count("rewe") > 1:
                raise OSError("down")
            return [("r1", "loaded")] if domain == "rewe" else []
        with mock.patch.object(retailers, "_entries", side_effect=entries), \
                mock.patch.object(retailers, "_services", return_value={"rewe": {"add_to_cart"}}):
            r, calls = self.send("rewe", ["Salz"])
        self.assertEqual((r["items"][0]["state"], calls), ("found", [("/services/rewe/add_to_cart", {"product_name": "Salz", "amount": 1})]))

    def test_picnic_without_its_entry_or_action_is_not_ready(self):
        with self.assertRaises(retailers.Error):
            self.send("picnic", ["Salz"], fail=("/config/config_entries",))      # cannot tell which Picnic account
        with mock.patch.object(retailers, "_services", side_effect=[{"picnic": {"add_product"}}, {}]):
            with self.assertRaises(retailers.Error):
                self.send("picnic", ["Salz"])                                  # the action went away meanwhile
        with mock.patch.object(retailers, "_services", side_effect=[{"picnic": {"add_product"}}, OSError("down")]):
            with self.assertRaises(retailers.Error):
                self.send("picnic", ["Salz"])                                  # Home Assistant stopped answering

    def test_todo_list_and_script(self):
        r, calls = self.send("todo", ["2 Dosen Tomaten"])
        self.assertEqual((r["items"][0]["state"], calls), ("sent", [("/services/todo/add_item",
                                                                    {"entity_id": "todo.bring", "item": "2 Dosen Tomaten"})]))
        r, calls = self.send("script", ["3 Eier", "500 g Mehl"])
        self.assertEqual(calls, [("/services/script/to_knuspr", {"items": [                 # the stored script, run to its end
            {"what": "Eier", "amount": 1, "check": True, "text": "3 Eier"},
            {"what": "Mehl", "amount": 1, "check": True, "text": "500 g Mehl"}]})])
        self.assertEqual({x["state"] for x in r["items"]}, {"sent"})
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.bring"}), self.assertRaises(retailers.Error):
            self.send("todo", ["Salz"])                                 # the shopping list became the list later on
        r, _calls = self.send("script", ["Salz"], fail_script=True)
        self.assertEqual(r["items"][0]["state"], "not_found")
        self.assertEqual(self.send("script", [])[0]["items"], [])

    def test_refused_when_off_not_ready_unknown_or_abroad(self):
        self.values["retailers"] = ["todo"]
        with self.assertRaisesRegex(retailers.Error, "Picnic"):
            self.send("picnic", ["Salz"])                                       # switched off
        self.values["retailers"] = ["picnic"]
        with self.assertRaises(retailers.Error):
            self.send("picnic", ["Salz"], entries={"picnic": [{"entry_id": "e1", "state": "setup_error"}]})   # not signed in
        with self.assertRaises(retailers.Error):
            self.send("amazon", ["Salz"])
        with self.assertRaises(retailers.Error):
            self.send("picnic", ["Salz"], country="AT")

    def test_a_second_press_does_not_wait_for_the_whole_send(self):
        retailers._send_lock.acquire()
        self.addCleanup(retailers._send_lock.release)
        with mock.patch.object(retailers, "LOCK_WAIT", 0.01), self.assertRaisesRegex(retailers.Error, "."):
            self.send("picnic", ["Salz"])

    def test_timeouts_are_told_apart(self):
        import urllib.error
        self.assertTrue(retailers._timed_out(urllib.error.URLError(TimeoutError("timed out"))))
        self.assertFalse(retailers._timed_out(OSError("refused")))


class SendRoute(Base):
    def setUp(self):
        super().setUp()
        fresh()
        self.addCleanup(fresh)
        self.values = {"retailers": ["picnic"], "retailer_todo": "", "retailer_script": ""}
        call, self.calls = cart_ha()
        lists = {"todo.shopping_list": {"items": [{"summary": "3 Eier", "uid": "a"}, {"summary": "Salz"}, {"summary": ""}]}}

        self.list_down = False

        def with_list(path, data=None, timeout=30):
            if path.startswith("/services/todo/get_items"):
                if self.list_down:
                    raise OSError("list not readable")
                return {"service_response": lists}
            return call(path, data, timeout)
        for p in (mock.patch("ha.available", return_value=True), mock.patch.object(ha, "call", side_effect=with_list),
                  mock.patch.object(settings, "value", side_effect=lambda k: self.values[k]),
                  mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.shopping_list"})):
            p.start()
            self.addCleanup(p.stop)

    def test_a_planner_sends_the_list_others_may_not(self):
        code, r = self.ingress(A, "/api/retailers/send", {"retailer": "picnic"})
        self.assertEqual((code, [x["text"] for x in r["items"]]), (200, ["3 Eier", "Salz"]))
        code, r = self.ingress(A, "/api/retailers")
        self.assertEqual(r["retailers"][0]["sent"], ["3 Eier", "Salz"])            # marked “im Warenkorb bei Picnic”
        code, r = self.ingress(A, "/api/retailers/send", {"retailer": "picnic"})
        self.assertEqual((r["items"], r["left_out"]), ([], 2))
        self.assertEqual(self.ingress(A, "/api/retailers/send", {"retailer": "nope"})[0], 400)
        key = new_key(A, "full")
        self.assertEqual(self.as_key(key, "/api/retailers/send", {"retailer": "picnic"})[0], 400)   # an automation's key
        with mock.patch.dict(os.environ, {"FOOODIE_READ_ONLY": B, "FOOODIE_VOTERS": A}):
            self.assertEqual(self.ingress(B, "/api/retailers/send", {"retailer": "picnic"})[0], 400)   # only viewing
        self.assertEqual(self.call("/api/retailers/send", {"retailer": "picnic"})[0], 400)            # nobody
        self.assertEqual(self.from_ha("/api/retailers/send", {"retailer": "picnic"})[0], 400)            # voice / HA itself

    def test_not_while_the_list_is_written(self):
        # review: old and new entries stand next to each other then – both amounts would go into the cart
        with mock.patch.object(api, "FILL_WAIT", 0.01), shopping.FILL_LOCK:
            self.assertEqual(self.ingress(A, "/api/retailers/send", {"retailer": "picnic"})[0], 503)
            self.assertEqual(self.ingress(A, "/api/print", {})[0], 503)                      # nor on paper (CodeRabbit)
        code, r = self.ingress(A, "/api/retailers/send", {"retailer": "picnic"})
        self.assertEqual((code, len(r["items"])), (200, 2))

    def test_an_unreadable_list_is_told_plainly(self):
        self.list_down = True
        code, r = self.ingress(A, "/api/retailers/send", {"retailer": "picnic"})
        self.assertEqual((code, "list not readable" in str(r)), (400, False))

    def test_the_sent_marks_survive_an_unreadable_list(self):
        self.ingress(A, "/api/retailers/send", {"retailer": "picnic"})
        self.list_down = True
        code, r = self.ingress(A, "/api/retailers")
        self.assertEqual((code, r["retailers"][0]["sent"]), (200, []))
        self.list_down = False
        self.assertEqual(self.ingress(A, "/api/retailers/send", {"retailer": "picnic"})[1]["left_out"], 2)   # still known


    def test_the_help_only_asks_whether(self):
        with mock.patch.object(retailers, "status", side_effect=AssertionError("no HA calls")):
            self.assertEqual(self.ingress(A, "/api/retailers?only=offered"), (200, {"offered": True, "retailers": []}))

class Entries(Base):
    def test_entries_are_known_by_their_text(self):
        import api
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": ""}):
            self.assertEqual(api.open_shopping_entries(), [])                          # no shopping list chosen
        open_ = {"service_response": {"items": [{"id": 7, "name": "Milch", "quantity": "1 l"}, {"name": ""}, "odd", {"name": "Milch", "quantity": "1 L"}]}}
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": "einkaufsliste"}), mock.patch.object(ha, "call_service", return_value=open_):
            self.assertEqual(api.open_shopping_entries(), [("1 l milch", "1 l Milch"), ("1 l milch\n2", "1 L Milch")])   # twice: both
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": "einkaufsliste"}):
            for answer in ({"service_response": {"items": None}}, {}, "odd"):       # no list in the answer: not empty
                with mock.patch.object(ha, "call_service", return_value=answer), self.assertRaises(plan.Unavailable):
                    api.open_shopping_entries()
            with mock.patch.object(ha, "call_service", return_value={"service_response": {"items": []}}):
                self.assertEqual(api.open_shopping_entries(), [])                      # all ticked off: really empty

    def test_the_retailers_are_shown_without_the_list(self):
        import api
        found = [{"id": "todo", "name": "Bring", "state": "ok"}]
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.shopping_list"}), \
                mock.patch.object(retailers, "offered", return_value=["todo"]), \
                mock.patch.object(retailers, "status", return_value=found), \
                mock.patch.object(ha, "call_service", return_value={"service_response": {}}):
            shown = api.route(api.Caller(), "GET", "/retailers", {}, {})["retailers"]
        self.assertEqual([(r["id"], r["sent"]) for r in shown], [("todo", [])])

    def test_an_answer_without_the_list_is_no_empty_list(self):
        import api
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.shopping_list"}):
            for answer in ({"service_response": {}}, [], {"service_response": {"todo.shopping_list": {"items": "x"}}}):
                with mock.patch.object(ha, "call_service", return_value=answer), self.assertRaises(plan.Unavailable):
                    api.open_shopping_entries()
            fine = {"service_response": {"todo.shopping_list": {"items": [{"summary": " Grobes  Salz", "uid": "u"}, "odd", {}]}}}
            with mock.patch.object(ha, "call_service", return_value=fine):
                self.assertEqual(api.open_shopping_entries(), [("grobes salz", "Grobes  Salz")])
