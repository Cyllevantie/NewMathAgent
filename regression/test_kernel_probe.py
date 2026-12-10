"""The optional live probe has a deadline and only stops its own direct child."""
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from runtime.kernel_probe import _collect_live_output
from lib.web.kernel.process import collect_process_output


class KernelProbeTimeoutTests(unittest.TestCase):
    def test_live_output_returns_normally_without_killing(self):
        proc = Mock()
        proc.communicate.return_value = (b'{"type":"result"}\n', None)

        output, timed_out = _collect_live_output(proc, timeout=1)

        self.assertEqual(output, b'{"type":"result"}\n')
        self.assertFalse(timed_out)
        proc.kill.assert_not_called()
        proc.communicate.assert_called_once_with(timeout=1)

    def test_timeout_kills_only_the_owned_direct_child_then_drains_output(self):
        proc = Mock()
        proc.pid = 12345
        proc.poll.return_value = None
        proc.communicate.side_effect = [
            subprocess.TimeoutExpired("probe", 1, output=b"partial"),
            (b"partial and drained", None),
        ]

        output, timed_out = _collect_live_output(proc, timeout=1)

        self.assertEqual(output, b"partial and drained")
        self.assertTrue(timed_out)
        proc.kill.assert_called_once_with()
        self.assertEqual(proc.communicate.call_count, 2)
        self.assertEqual(proc.communicate.call_args_list[1].kwargs["timeout"], 10)

    def test_timeout_does_not_kill_if_direct_child_already_exited(self):
        proc = Mock()
        proc.poll.return_value = 0
        proc.communicate.side_effect = [
            subprocess.TimeoutExpired("probe", 1),
            (b"finished", None),
        ]

        output, timed_out = _collect_live_output(proc, timeout=1)

        self.assertEqual(output, b"finished")
        self.assertTrue(timed_out)
        proc.kill.assert_not_called()

    def test_inherited_pipe_does_not_make_timeout_cleanup_unbounded(self):
        proc = Mock()
        proc.pid = 12345
        proc.poll.return_value = None
        proc.stdout = Mock()
        proc.communicate.side_effect = [
            subprocess.TimeoutExpired("probe", 1, output=b"partial"),
            subprocess.TimeoutExpired("probe", 10, output=b"partial output"),
        ]
        proc.wait.side_effect = subprocess.TimeoutExpired("probe", 10)

        output, timed_out = _collect_live_output(proc, timeout=1)

        self.assertEqual(output, b"partial output")
        self.assertTrue(timed_out)
        self.assertEqual(proc.kill.call_count, 2)
        proc.wait.assert_called_once_with(timeout=10)
        proc.stdout.close.assert_called_once_with()

    def test_shared_collector_bounds_cleanup_for_both_inherited_pipes(self):
        proc = Mock()
        proc.poll.return_value = None
        proc.stdout = Mock()
        proc.stderr = Mock()
        proc.communicate.side_effect = [
            subprocess.TimeoutExpired("probe", 1, output=b"partial out", stderr=b"partial err"),
            subprocess.TimeoutExpired("probe", 10, output=b"partial out 2", stderr=b"partial err 2"),
        ]
        proc.wait.side_effect = subprocess.TimeoutExpired("probe", 10)

        stdout, stderr, timed_out = collect_process_output(proc, timeout=1, cleanup_timeout=10)

        self.assertEqual(stdout, b"partial out 2")
        self.assertEqual(stderr, b"partial err 2")
        self.assertTrue(timed_out)
        self.assertEqual(proc.kill.call_count, 2)
        proc.stdout.close.assert_called_once_with()
        proc.stderr.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
