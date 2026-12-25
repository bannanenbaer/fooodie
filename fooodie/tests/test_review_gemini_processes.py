# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Gemini, 21.12.2026), processes and concurrency: 2.2 a browser that hangs is ended with everything it
started (its own process group) and waited for; 3.1 an import job's progress hooks are put back afterwards, and the AI
lock is never left taken when waiting fails. (3.3, the voice assistant's own pool, is tested with the integration.)"""
import io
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

    @staticmethod
    def group(alive):
        """killpg standing in: signal 0 answers “still there” `alive` times, then the group is gone."""
        left = [alive]

        def killpg(pid, sig):
            if sig == 0:
                if left[0] <= 0:
                    raise ProcessLookupError()
                left[0] -= 1
        return mock.Mock(side_effect=killpg)

    def test_a_hanging_page_ends_the_whole_process_group(self):
        _patch, p = self.popen("", hang=True)
        p.pid = 4242
        killpg = self.group(0)
        popen = self.load(p, killpg)
        self.assertTrue(popen.call_args.kwargs["start_new_session"])           # its own group with the driver
        # SIGTERM first (the script closes the browser), the group watched until empty, SIGKILL for what may be left
        self.assertEqual(killpg.call_args_list, [mock.call(4242, 15), mock.call(4242, 0), mock.call(4242, 9)])
        self.assertEqual(self.waits(p), [300, 5, 10])

    def test_the_group_is_waited_for_after_the_script_ended(self):
        # review: the script ends at once on SIGTERM – its driver may still be closing the browser: waited for a moment
        _patch, p = self.popen("")
        p.wait.side_effect = [subprocess.TimeoutExpired("x", 300), None, None]
        killpg = self.group(2)
        with mock.patch.object(recipe_import.time, "sleep") as slept:
            self.load(p, killpg)
        self.assertEqual([c.args[1] for c in killpg.call_args_list], [15, 0, 0, 0, 9])
        self.assertEqual(slept.call_count, 2)
        self.assertEqual(self.waits(p), [300, 5, 10])

    def test_a_group_that_stays_is_killed_after_a_while(self):
        _patch, p = self.popen("")
        p.wait.side_effect = [subprocess.TimeoutExpired("x", 300), None, None]
        killpg = mock.Mock()                                                    # never empty
        clock = iter(range(100))
        with mock.patch.object(recipe_import.time, "sleep"), mock.patch.object(recipe_import.time, "monotonic",
                                                                              side_effect=lambda: next(clock)):
            self.load(p, killpg)
        self.assertEqual(killpg.call_args_list[-1], mock.call(p.pid, 9))

    def test_without_process_groups_the_script_is_killed(self):
        _patch, p = self.popen("", hang=True)
        p.kill.side_effect = ProcessLookupError()                               # gone already: fine
        self.load(p, None)
        p.kill.assert_called_once_with()
        self.assertEqual(self.waits(p), [300, 10])

    def test_a_script_gone_before_it_read_the_job(self):
        _patch, p = self.popen("")
        p.stdin.write = mock.Mock(side_effect=BrokenPipeError())
        with mock.patch("builtins.print") as said:
            self.load(p, mock.Mock(side_effect=ProcessLookupError()))            # “the import browser crashed”
        self.assertEqual(self.waits(p), [5, 10])                                 # waited for: no zombie
        self.assertTrue(said.call_args[0][0].startswith("Import browser:"))     # why it ended, in the log

    def test_the_log_has_all_it_said(self):
        """Its last words arrive after its end and after its (empty) answer: waited for before they are logged."""
        for broken in (True, False):
            _patch, p = self.popen("")
            if broken:
                p.stdin.write = mock.Mock(side_effect=BrokenPipeError())
            late = threading.Event()

            def words(late=late):
                late.wait(10)
                yield "no space left on device\n"
            said_last = words()
            p.stderr = mock.Mock(readline=lambda _most, said_last=said_last: next(said_last, ""))
            p.stdout = io.StringIO("")
            timer = threading.Timer(0.3, late.set)
            timer.start()
            with mock.patch("builtins.print") as said:
                self.load(p, mock.Mock(side_effect=ProcessLookupError()))
            timer.join()
            self.assertIn(mock.call("Import browser:\nno space left on device", flush=True), said.call_args_list, broken)


class ImportHooksPutBack(Process):
    def setUp(self):
        super().setUp()
        db.reconnect(":memory:")

    def test_after_the_job_the_hooks_are_the_old_ones(self):
        before = (recipe_import.report, ai.on__wait)
        for effect in (None, RuntimeError("weg"), KeyError("unforeseen")):
            jid = db.run("INSERT INTO imports (url, who, status, ts) VALUES (?,?,?,?)", "https://x.org/a", "Anna", "waiting", 1.0)
            seen = []

            def job(i, j, seen=seen, effect=effect, jid=jid):
                seen.append((recipe_import.report, ai.on__wait))
                failed = []

                def wait():                                                    # another thread waiting for the AI
                    try:
                        ai.on__wait()
                    except (RuntimeError, KeyError, OSError) as e:             # collected: join() does not raise them
                        failed.append(e)
                other = threading.Thread(target=wait)
                other.start()
                other.join()
                seen.append((api._state.get(jid), failed))                     # while the job still runs
                if effect:
                    raise effect
            with mock.patch.object(api, "_import_job", side_effect=job), mock.patch("traceback.print_exc"), \
                    mock.patch("builtins.print"):
                api.import_run(jid)
            self.assertNotEqual(seen[0], before)                               # the job's own while it ran
            state, failed = seen[1]
            self.assertEqual(failed, [])
            self.assertNotEqual((state or (0, ""))[1], api._('Waiting for the AI (currently busy) …'))   # not another thread's
            self.assertEqual((recipe_import.report, ai.on__wait), before, effect)

    def test_an_import_that_outlives_a_reload_leaves_the_new_ones_hooks_alone(self):
        idle = (recipe_import.report, ai.on__wait)
        old, new = (db.run("INSERT INTO imports (url, who, status, ts) VALUES (?,?,?,?)", u, "Anna", "waiting", 1.0) for u in ("a", "b"))
        go, seen = {old: threading.Event(), new: threading.Event()}, []
        began = {old: threading.Event(), new: threading.Event()}

        def job(jid, _j):
            began[jid].set()
            go[jid].wait(10)
        with mock.patch.object(api, "_import_job", side_effect=job), mock.patch.object(db, "run"), mock.patch.object(api, "_batch_check"):
            runs = {j: threading.Thread(target=api.import_run, args=(j,)) for j in (old, new)}
            for j in (old, new):
                runs[j].start()
                self.assertTrue(began[j].wait(10))
            hooks = (recipe_import.report, ai.on__wait)
            for j in (old, new):
                go[j].set()
                runs[j].join(10)
                seen.append((recipe_import.report, ai.on__wait))
        self.assertNotEqual(hooks, idle)
        self.assertEqual(seen, [hooks, idle])           # the new one's display goes on; nothing finished stays behind

    def test_both_hooks_change_under_one_lock(self):
        idle, seen = (recipe_import.report, ai.on__wait), []

        class Lock:
            def __enter__(self):
                seen.append((recipe_import.report, ai.on__wait) == idle)

            def __exit__(self, *_error):
                seen.append((recipe_import.report, ai.on__wait) == idle)
        jid = db.run("INSERT INTO imports (url, who, status, ts) VALUES ('a','Anna','waiting',1.0)")
        with mock.patch.object(api, "_import_job"), mock.patch.object(api, "_HOOKS_LOCK", Lock()):
            self.assertTrue(api.import_run(jid))
        self.assertEqual(seen, [True, False, False, True])           # set inside, put back inside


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
