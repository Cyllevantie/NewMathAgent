"""Small helpers for bounded subprocess output collection."""
from __future__ import annotations

import subprocess


def collect_process_output(proc, timeout, cleanup_timeout=10):
    """Collect both output streams with a bounded timeout cleanup.

    On timeout, stop only the direct child represented by ``proc``. A descendant
    can inherit either output pipe and keep ``communicate()`` waiting after the
    direct child exits, so the second collection attempt and pipe cleanup are
    also bounded.
    """
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        return stdout or b"", stderr or b"", False
    except subprocess.TimeoutExpired as initial_timeout:
        _kill_if_running(proc)
        try:
            stdout, stderr = proc.communicate(timeout=cleanup_timeout)
            return stdout or b"", stderr or b"", True
        except subprocess.TimeoutExpired as cleanup_error:
            _kill_if_running(proc)
            try:
                proc.wait(timeout=cleanup_timeout)
            except subprocess.TimeoutExpired:
                pass
            _close_pipe(proc.stdout)
            _close_pipe(proc.stderr)
            stdout = cleanup_error.output or initial_timeout.output or b""
            stderr = cleanup_error.stderr or initial_timeout.stderr or b""
            return stdout, stderr, True


def _kill_if_running(proc):
    try:
        if proc.poll() is None:
            proc.kill()
    except OSError:
        pass


def _close_pipe(pipe):
    if pipe is None:
        return
    try:
        pipe.close()
    except OSError:
        pass
