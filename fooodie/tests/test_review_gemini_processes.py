# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Gemini, 21.12.2026), processes and concurrency: 2.2 a browser that hangs is ended with everything it
started (its own process group) and waited for; 3.1 an import job's progress hooks are put back afterwards, and the AI
lock is never left taken when waiting fails. (3.3, the voice assistant's own pool, is tested with the integration.)"""
import os
import shutil
import signal
import tempfile
from unittest import mock

import ai
import api
import db
import recipe_import
from tests.test_recipe_import_browser import Base, SeparateProcess


class Process(Base):
    popen = SeparateProcess.popen          # a stand-in browser process (only the helper, not its tests)


class BrowserEnded(Process):
    def test_a_hanging_page_ends_the_whole_process_group(self):
        patch, p = self.popen("", hang=True)
        p.pid = 4242
        with patch as popen, mock.patch.object(recipe_import, "separated", return_value=True), \
                mock.patch.object(recipe_import, "report"), mock.patch("os.killpg", create=True) as killpg, \
                mock.patch.object(signal, "SIGKILL", 9, create=True):
            self.assertRaises(RuntimeError, recipe_import.page_load, "https://www.example.org/dal")
        self.assertTrue(popen.call_args.kwargs["start_new_session"])           # its own group, Chromium included
        killpg.assert_called_once_with(4242, 9)
        self.assertEqual([c.kwargs.get("timeout", c.args[0] if c.args else None) for c in p.wait.call_args_list], [300, 10])

    def test_without_process_groups_the_script_is_killed(self):
        patch, p = self.popen("", hang=True)
        with patch, mock.patch.object(recipe_import, "separated", return_value=True), mock.patch.object(recipe_import, "report"), \
                mock.patch("os.killpg", None, create=True):
            self.assertRaises(RuntimeError, recipe_import.page_load, "https://www.example.org/dal")
        p.kill.assert_called_once_with()

    def test_a_script_gone_before_it_read_the_job(self):
        patch, p = self.popen("")
        p.stdin.write = mock.Mock(side_effect=BrokenPipeError())
        with patch, mock.patch.object(recipe_import, "separated", return_value=True), mock.patch.object(recipe_import, "report"), \
                mock.patch("os.killpg", create=True, side_effect=ProcessLookupError()), \
                mock.patch.object(signal, "SIGKILL", 9, create=True):
            self.assertRaises(BrokenPipeError, recipe_import.page_load, "https://www.example.org/dal")
        p.wait.assert_called_with(10)                                             # no zombie left


class ImportHooksPutBack(Process):
    def setUp(self):
        super().setUp()
        db.reconnect(":memory:")

    def test_after_the_job_the_hooks_are_the_old_ones(self):
        before = (recipe_import.report, ai.on__wait)
        for effect in (None, RuntimeError("weg"), KeyError("unforeseen")):
            jid = db.run("INSERT INTO imports (url, who, status, ts) VALUES (?,?,?,?)", "https://x.org/a", "Anna", "waiting", 1.0)
            seen = []

            def job(i, j, seen=seen, effect=effect):
                seen.append((recipe_import.report, ai.on__wait))
                if effect:
                    raise effect
            with mock.patch.object(api, "_import_job", side_effect=job), mock.patch("traceback.print_exc"), \
                    mock.patch("builtins.print"):
                api.import_run(jid)
            self.assertNotEqual(seen[0], before)                               # the job's own while it ran
            self.assertEqual((recipe_import.report, ai.on__wait), before, effect)


class BusyLockReleased(Process):
    def test_a_failure_while_waiting_leaves_the_lock_free(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        busy = os.path.join(tmp, "busy")
        with open(busy, "w") as f:
            f.write("other program")
        with mock.patch.object(ai, "BUSY", busy), mock.patch.object(ai, "on__wait", side_effect=RuntimeError("display")), \
                mock.patch("time.sleep"):
            with self.assertRaises(RuntimeError):
                with ai.BusyLock():
                    pass
        self.assertTrue(ai._lock.acquire(blocking=False))
        ai._lock.release()
        self.assertTrue(os.path.exists(busy))                                  # the other program's file stays
        ai.idle()                                                              # the default shows nothing
