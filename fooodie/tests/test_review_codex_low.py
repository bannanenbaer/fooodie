# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Codex, 21.12.2026, findings 23 and 24): a translation whose start fails is not left “running”; a
batch import whose only job ends before the batch is known still reports, once."""
import time
from unittest import mock

import api
import db
import translation
from tests.test_translation_more import Base


class TranslationStart(Base):
    def test_a_failed_start_is_not_running(self):
        with mock.patch.object(translation, "sources", return_value=["Save"]), \
                mock.patch.object(translation, "_write", side_effect=OSError("disk full")), \
                mock.patch("threading.Thread") as th, self.assertRaises(OSError):
            translation.launch("fr", new=True)
        self.assertFalse(translation._state["fr"]["running"])
        self.assertIn("disk full", translation._state["fr"]["error"])
        th.assert_not_called()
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


class BatchImport(Base):
    def setUp(self):
        super().setUp()
        db.reconnect(":memory:")
        p = mock.patch.dict(api._batch, clear=True)      # batches other tests left behind (same ids) do not count
        p.start()
        self.addCleanup(p.stop)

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
