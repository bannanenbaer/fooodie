# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Codex, 21.12.2026, findings 23 and 24): a translation whose start fails is not left “running”; a
batch import whose only job ends before the batch is known still reports, once."""
import os
import time
from unittest import mock

import api
import db
import runtime
import translation
from tests.test_translation_more import Base


class TranslationStart(Base):
    def test_a_failed_start_is_not_running(self):
        self.write("fr.json", {"Save": "Enregistrer"})
        def at_once(target, *args):
            target(*args)
            return mock.Mock(spec=["start"])
        with mock.patch.object(translation, "sources", return_value=["Save"]), \
                mock.patch.object(translation, "_write", side_effect=OSError("disk full")), \
                mock.patch.object(translation.runtime, "spawn", side_effect=at_once), mock.patch.object(translation, "_run") as run:
            self.assertFalse(translation.launch("fr", new=True)["running"])
        self.assertIn("disk full", translation._state["fr"]["error"])
        run.assert_not_called()
        with mock.patch.object(translation, "sources", return_value=["Save"]), \
                mock.patch("threading.Thread", return_value=mock.Mock(spec=["start"])) as th:       # (a thread has no callback)
            self.assertTrue(translation.launch("fr", new=True)["running"])     # the next start: exactly one job
        self.assertEqual(th.call_count, 1)
        # the integration stopping: no worker takes the job – not left running either
        translation._state["fr"]["running"] = False
        with mock.patch.object(translation, "sources", return_value=["Save"]), \
                mock.patch.object(translation.runtime, "spawn", return_value=None), self.assertRaises(RuntimeError):
            translation.launch("fr")
        self.assertFalse(translation._state["fr"]["running"])
        with mock.patch.object(translation, "sources", return_value=["Save"]), mock.patch.object(api, "configure_check"), \
                mock.patch.object(translation.runtime, "spawn", return_value=None), self.assertRaises(api.plan.Unavailable):
            api.route(api.Caller(), "POST", "/language/fr/translate", {}, {})              # “try again”, not HTTP 500

    def test_cancelled_while_waiting_for_a_worker(self):
        # independent review: the integration reloaded – the job in its queue never ran and stayed “running” for good
        from concurrent.futures import Future
        for cancel in (True, False):
            job: Future = Future()
            with self.subTest(cancel), mock.patch.object(translation, "sources", return_value=["Save"]), \
                    mock.patch.object(translation.runtime, "spawn", return_value=job):
                self.assertTrue(translation.launch("fr")["running"])
                job.cancel() if cancel else job.set_result(None)
            self.assertEqual(translation._state["fr"]["running"], not cancel)              # (a job that ran says so itself)
            translation._state["fr"]["running"] = False

    def together(self, *jobs):
        """Run the jobs at the same time -> the errors they ended with."""
        import threading
        errors = []

        def run(job):
            try:
                job()
            except (OSError, ValueError, RuntimeError, api.plan.Error) as e:
                errors.append(e)
        threads = [threading.Thread(target=run, args=(j,)) for j in jobs]
        for t in threads:
            t.start()
        for t in threads:
            t.join(10)
        self.assertFalse(any(t.is_alive() for t in threads))
        return errors

    def test_two_languages_at_once(self):
        # Copilot: both jobs write the card's texts to _js.json – one took the other's unfinished file away
        real, writing, most = os.replace, [], []

        def slow(a, b):
            writing.append(a)
            most.append(len(writing))
            time.sleep(0.05)
            writing.remove(a)
            real(a, b)
        with mock.patch.object(translation.os, "replace", side_effect=slow):
            self.assertEqual(self.together(*[lambda: translation.sources(["Save", "Week"])] * 4), [])
        self.assertEqual(most, [1] * 4)                       # never two at the same unfinished file

    def test_two_edits_at_once(self):
        real = translation._load

        def slow(path):
            d = real(path)
            time.sleep(0.05)
            return d
        with mock.patch.object(translation, "_load", side_effect=slow), mock.patch.object(translation, "items"):
            self.assertEqual(self.together(lambda: translation.edit("fr", {"Save": "Garder"}),
                                           lambda: translation.edit("fr", {"Week": "Semaine"})), [])
        self.assertEqual(real(translation._path("fr", ".hand")), {"Save": "Garder", "Week": "Semaine"})

    def test_an_unreadable_file_is_not_written_over(self):
        # independent review: all texts changed by hand were gone when the file could not be read for a moment
        translation.edit("fr", {"Save": "Garder"})
        with mock.patch.object(translation, "_load", side_effect=PermissionError("busy")), self.assertRaises(OSError):
            translation.edit("fr", {"Week": "Semaine"})
        self.assertEqual(translation._load(translation._path("fr", ".hand")), {"Save": "Garder"})

    def test_previews_at_once_keep_the_limit(self):
        # independent review: the limit of 3 was counted and entered without a lock
        class Slow(dict):
            def values(self):
                found = list(super().values())
                time.sleep(0.02)
                return found
        with mock.patch.object(api, "_previews", Slow()), mock.patch.object(api.runtime, "spawn", return_value=mock.Mock(spec=[])):
            errors = self.together(*[lambda: api.preview_start(None, 7, None)] * 6)
            self.assertEqual((len(api._previews), len(errors)), (3, 3))

    def test_a_start_without_a_worker_keeps_the_files(self):
        # Copilot: the files were emptied before a worker was sure; the next start put the empty file over the backup
        from concurrent.futures import Future
        self.write("fr.json", {"Save": "Enregistrer", "Week": "Semaine"})
        self.write("fr.glossary.json", {"meal plan": "menu"})
        cancelled: Future = Future()
        cancelled.cancel()
        with mock.patch.object(translation, "sources", return_value=["Save", "Week"]):
            for how in ({"new": True}, {"only_hints": True}):
                with mock.patch.object(translation.runtime, "spawn", return_value=None), self.assertRaises(translation.NotStarted):
                    translation.launch("fr", **how)
                with mock.patch.object(translation.runtime, "spawn", return_value=cancelled):
                    self.assertFalse(translation.launch("fr", **how)["running"])
                self.assertEqual(translation._read(os.path.join(self.folder, "fr.json")), {"Save": "Enregistrer", "Week": "Semaine"})
                self.assertFalse(os.path.exists(os.path.join(self.folder, "fr.json.alt")))
            # a run that broke off early (no AI, one text only): the fuller backup stays, with its glossary
            translation._prepare("fr", None, True, False)
            for so_far in ({}, {"Save": "Sauver"}):
                self.write("fr.json", so_far)
                translation._prepare("fr", None, True, False)
                self.assertEqual(translation._read(os.path.join(self.folder, "fr.json")), so_far)
                self.assertEqual(translation._read(os.path.join(self.folder, "fr.json.alt")),
                                 {"Save": "Enregistrer", "Week": "Semaine", **so_far})
                self.assertEqual(translation._read(os.path.join(self.folder, "fr.glossary.json.alt")), {"meal plan": "menu"})

    def test_again_keeps_the_old_text_until_the_new_one_is_there(self):
        # independent review: “Translate everything again” without an AI turned the whole interface back to English
        old = {"Save": "Enregistrer", "Week": "Semaine"}
        self.write("fr.json", old)
        self.write("fr.glossary.json", {"meal plan": "menu"})
        shown = []

        def broken(p):
            shown.append((translation.state("fr")["done"], dict(translation.texts("fr"))))
            raise RuntimeError("no AI set up")

        def half(p):
            if p.startswith("Translate these terms"):
                return {}, "t"
            if "failed a check" in p:
                return broken(p)
            return {"Save": "Sauvegarder"}, "t"
        with mock.patch.object(translation, "sources", return_value=["Save", "Week", "Shipped"]), \
                mock.patch.object(translation, "bundled", return_value={"Shipped": "Fourni"}), \
                mock.patch.object(translation, "check", return_value=[{"en": e, "manual": False, "with_": False} for e in old]), \
                mock.patch.object(translation.runtime, "spawn", side_effect=lambda f, *a: f(*a) or mock.Mock(spec=["start"])):
            for how in ({"new": True}, {"only_hints": True}):
                translation.launch("fr", question=broken, **how)
                self.assertEqual(translation._state["fr"]["error"], "no AI set up")
                self.assertEqual(translation.texts("fr"), {**old, "Shipped": "Fourni"})
            self.assertEqual(translation.launch("fr", question=half, new=True)["done"], 3)      # over: all there again
            self.assertEqual(shown[-1], (1, {**old, "Save": "Sauvegarder", "Shipped": "Fourni"}))  # meanwhile: the renewed ones
            self.assertEqual(translation.texts("fr"), {**old, "Save": "Sauvegarder", "Shipped": "Fourni"})
            glossary = os.path.join(self.folder, "fr.glossary.json")
            self.assertEqual(translation._read(glossary), {"meal plan": "menu"})     # kept: no new terms came
            # a run that renews only some, or nothing, says so; the flagged texts show no count of their own
            for how, answer, kept in (({"new": True}, {"Save": "Sauver", "recipe": "recette"}, 1), ({"new": True}, ["?"], 2),
                                      ({"only_hints": True}, {"Save": "Garder"}, 1)):
                translation.launch("fr", question=lambda p, answer=answer: (answer, "t"), **how)
                self.assertIn(str(kept), translation._state["fr"]["error"])
                self.assertEqual("renewed" in translation._state["fr"], "new" in how)
            self.assertEqual(translation._read(glossary), {"recipe": "recette"})
            self.assertEqual(translation.texts("fr"), {**old, "Save": "Garder", "Shipped": "Fourni"})
            asked = mock.Mock(side_effect=broken)
            with mock.patch.object(translation, "bundled", return_value={**old, "Shipped": "Fourni"}):
                translation.launch("fr", question=asked, new=True)
            asked.assert_not_called()                  # a built-in language: the AI's texts would never be shown

    def test_notes_in_the_language_of_the_request(self):
        import i18n
        self.addCleanup(i18n.apply, i18n.language())
        i18n.apply("de")

        def worker(f, *args):
            i18n.apply("en")                       # left behind by the job before
            f(*args)
            self.assertEqual(i18n.language(), "en")
            i18n.apply("de")
            return mock.Mock(spec=["start"])
        with mock.patch.object(translation, "sources", return_value=["Save"]), \
                mock.patch.object(translation.runtime, "spawn", side_effect=worker):
            translation.launch("pl", question=lambda p: (["?"], "t"), new=True)
        self.assertIn("haben ihre alte", translation._state["pl"]["error"])

    def test_unreadable_texts_are_not_written_over(self):
        # independent review: a file that could not be read for a moment counted as empty – and was emptied
        self.write("fr.json", {"Save": "Enregistrer"})
        locked = mock.patch.object(translation, "open", side_effect=PermissionError("locked"), create=True)
        with mock.patch.object(translation, "sources", return_value=["Save"]):
            for how in ({"new": True}, {"only_hints": True}, {}):
                with self.subTest(how), locked, mock.patch.object(translation, "check", return_value=[]), \
                        mock.patch.object(translation.runtime, "spawn", side_effect=lambda f, *a: f(*a) or mock.Mock(spec=["start"])):
                    translation.launch("fr", question=lambda p: ({}, "t"), **how)
                self.assertIn("locked", translation._state["fr"]["error"])
                self.assertFalse(translation._state["fr"]["running"])
                self.assertEqual(translation._read(os.path.join(self.folder, "fr.json")), {"Save": "Enregistrer"})

    def test_a_late_cancel_does_not_end_the_next_run(self):
        from concurrent.futures import Future
        first: Future = Future()
        with mock.patch.object(translation, "sources", return_value=["Save"]), \
                mock.patch.object(translation.runtime, "spawn", side_effect=[first, Future()]):
            translation.launch("fr")
            translation._state["fr"]["running"] = False
            translation.launch("fr")
            first.cancel()                              # its callback comes only now
            self.assertTrue(translation._state["fr"]["running"])
            self.assertIsNone(translation._state["fr"]["error"])
        translation._state["fr"]["running"] = False


class NoWorker(Base):
    """Independent review: the other jobs that mark themselves “running” – no worker, or dropped while they wait."""
    def starts(self):
        from concurrent.futures import Future
        dropped: Future = Future()
        dropped.cancel()
        return (None, dropped)

    def test_recipe_search(self):
        import recipe_search
        for job in self.starts():
            with self.subTest(job), mock.patch.object(recipe_search, "_started", []), \
                    mock.patch.object(recipe_search.runtime, "spawn", return_value=job):
                got = recipe_search.launch("anna", None, 7, [{"date": "2026-12-24"}])
                self.assertEqual(recipe_search._started, [])       # nothing searched: the day's quota is not used up (Copilot)
            self.assertEqual(got, [] if job is None else ["2026-12-24"])
            self.assertEqual((recipe_search._jobs[0], recipe_search.running), (0, {}))

    def test_shopping_preview(self):
        # independent review: three previews without a worker blocked every further one until a restart
        for job in self.starts():
            with self.subTest(job), mock.patch.dict(api._previews, clear=True), \
                    mock.patch.object(api.runtime, "spawn", return_value=job):
                for _i in range(4):
                    j = api._previews[api.preview_start(None, 7, None)]
                    self.assertTrue(j["done"])
                    self.assertEqual(j["error"], api._("Too many requests at once – please try again in a moment."))

    def test_recipe_search_that_ran_counts(self):
        import recipe_search
        from concurrent.futures import Future
        ran: Future = Future()
        with mock.patch.object(recipe_search, "_started", []) as started, mock.patch.dict(recipe_search.running, clear=True), \
                mock.patch.object(recipe_search, "_jobs", [0]), mock.patch.object(recipe_search.runtime, "spawn", return_value=ran):
            recipe_search.launch("anna", None, 7, [{"date": "2026-12-24"}, {"date": "2026-12-25"}])
            ran.set_result(None)
            self.assertEqual(len(started), 2)
            started.clear()                                    # older than a day by now: nothing left to give back
            recipe_search._never_ran([{"date": "2026-12-24"}], 1.0)
            self.assertEqual(started, [])

    def test_the_job_speaks_the_language_of_its_start(self):
        """The worker keeps the language of the job before: each job gets the one of the request that started it."""
        import i18n
        said, jobs = [], []
        with mock.patch.object(runtime, "spawn", side_effect=lambda target, *args: jobs.append((target, args)) or object()):
            with i18n.temporarily("de"):
                self.assertTrue(runtime.spawn_or(self.fail, lambda x: said.append((x, i18n.language())), 1))
        with i18n.temporarily("en"):
            jobs[0][0](*jobs[0][1])
            self.assertEqual(i18n.language(), "en")
        self.assertEqual(said, [(1, "de")])

    def test_mealie(self):
        import mealie
        for job in self.starts():
            with self.subTest(job), mock.patch.dict(mealie.state), mock.patch.object(mealie, "access"), \
                    mock.patch.object(mealie.runtime, "spawn", return_value=job):
                r = mealie.launch("http://m", "t", "anna")
                self.assertFalse(r["running"])
                self.assertEqual(r["text"], mealie._("Too many requests at once – please try again in a moment."))


class BatchImport(Base):
    def setUp(self):
        super().setUp()
        db.reconnect(":memory:")
        p = mock.patch.dict(api._batch, clear=True)      # batches other tests left behind (same ids) do not count
        p.start()
        self.addCleanup(p.stop)

    def test_two_batches_at_the_same_moment(self):
        # independent review: the id was the time in milliseconds – the first batch never reported
        with mock.patch.object(api.time, "time", return_value=1.0), mock.patch.object(api.plan, "check_who"), \
                mock.patch.object(api, "import_trigger", side_effect=[1, 2]), mock.patch.object(api, "_batch_finished"):
            for x in "ab":
                api.batch_import("https://example.org/" + x, "anna")
        self.assertEqual(sorted(s["jobs"] for s in api._batch.values()), [[1], [2]])

    def test_a_job_ending_before_the_batch_is_known_still_reports_once(self):
        def trigger(url, who, auto=True):
            jid = db.run("INSERT INTO imports (url, who, status, ts, auto, error) VALUES (?,?,?,?,?,?)",
                         url, who, "error", time.time(), 1, "refused at once")
            api._batch_check(jid)                    # the worker finished it before batch_import registered the batch
            return jid
        with mock.patch.object(api, "import_trigger", side_effect=trigger), mock.patch("ha.available", return_value=True), \
                mock.patch("ha.call_service") as notify:
            res = api.batch_import(["https://www.example.org/x"], "Alex Example")
            self.assertEqual(notify.call_count, 1)   # reported when the batch became known (it waited for good before)
            api._batch_check(res["jobs"][0])         # a late second look: no second message
        self.assertEqual(notify.call_count, 1)
        self.assertNotIn(res["batch"], api._batch)                              # nothing left behind in memory
