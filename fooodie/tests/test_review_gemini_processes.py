# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Gemini, 21.12.2026), processes and concurrency: 2.2 a browser that hangs is ended with everything it
started (its own process group) and waited for; 3.1 an import job's progress hooks are put back afterwards, and the AI
lock is never left taken when waiting fails. (3.3, the voice assistant's own pool, is tested with the integration.)"""
import os
import shutil
import signal
import subprocess
import tempfile
import threading
from unittest import mock

import ai
import api
import db
import recipe_import
from tests import test_recipe_import_browser as browser


class Process(browser.Base):
    popen = browser.SeparateProcess.popen   # a stand-in browser process (the helper only, not its tests)


class BrowserEnded(Process):
    def load(self, p, killpg, **more):
        with mock.patch("subprocess.Popen", return_value=p) as popen, mock.patch.object(recipe_import, "separated", return_value=True), \
                mock.patch.object(recipe_import, "report"), mock.patch("os.killpg", killpg, create=True), \
                mock.patch.object(signal, "SIGTERM", 15), mock.patch.object(signal, "SIGKILL", 9, create=True):
            self.assertRaises(more.get("raises", RuntimeError), recipe_import.page_load, "https://www.example.org/dal")
        return popen

    def waits(self, p):
        return [c.kwargs.get("timeout", c.args[0] if c.args else None) for c in p.wait.call_args_list]

    def test_a_hanging_page_ends_the_whole_process_group(self):
        _patch, p = self.popen("", hang=True)
        p.pid = 4242
        killpg = mock.Mock()
        popen = self.load(p, killpg)
        self.assertTrue(popen.call_args.kwargs["start_new_session"])           # its own group with the driver
        # SIGTERM first (the driver ends Chromium's own group and its profile), SIGKILL for what is left
        self.assertEqual(killpg.call_args_list, [mock.call(4242, 15), mock.call(4242, 9)])
        self.assertEqual(self.waits(p), [300, 5, 10])

    def test_sigterm_is_enough_when_it_ends(self):
        _patch, p = self.popen("")
        p.wait.side_effect = [subprocess.TimeoutExpired("x", 300), None]
        killpg = mock.Mock()
        self.load(p, killpg)
        self.assertEqual(killpg.call_args_list, [mock.call(p.pid, 15)])
        self.assertEqual(self.waits(p), [300, 5])

    def test_without_process_groups_the_script_is_killed(self):
        _patch, p = self.popen("", hang=True)
        p.kill.side_effect = ProcessLookupError()                               # gone already: fine
        self.load(p, None)
        p.kill.assert_called_once_with()
        self.assertEqual(self.waits(p), [300, 10])

    def test_a_script_gone_before_it_read_the_job(self):
        _patch, p = self.popen("")
        p.stdin.write = mock.Mock(side_effect=BrokenPipeError())
        self.load(p, mock.Mock(side_effect=ProcessLookupError()), raises=BrokenPipeError)
        self.assertEqual(self.waits(p), [5])                                     # waited for: no zombie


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
                other = threading.Thread(target=ai.on__wait)                   # another thread waiting for the AI
                other.start()
                other.join()
                if effect:
                    raise effect
            with mock.patch.object(api, "_import_job", side_effect=job), mock.patch("traceback.print_exc"), \
                    mock.patch("builtins.print"):
                api.import_run(jid)
            self.assertNotEqual(seen[0], before)                               # the job's own while it ran
            self.assertNotIn("Waiting", api._state.get(jid, (0, ""))[1])       # nothing shown by another thread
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
