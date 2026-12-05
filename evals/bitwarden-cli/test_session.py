import os
import queue
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path


DEFAULT_SCRIPT = Path(__file__).resolve().parents[2] / "skills/bitwarden-cli/scripts/session.sh"
SESSION_SCRIPT = Path(os.environ.get("TEST_BITWARDEN_SESSION_SCRIPT", DEFAULT_SCRIPT))
FAKE_BW = """#!/usr/bin/env bash
case "$1" in
  status)
    if [[ "${BW_SESSION:-}" == fixture-session && ! -e "$FIXTURE_DIR/locked" ]]; then
      printf '%s\\n' '{"status":"unlocked","account":"fixture-account"}'
    else
      printf '%s\\n' '{"status":"locked","account":"fixture-account"}'
    fi
    ;;
  sync)
    [[ "${BW_SESSION:-}" == fixture-session ]] || exit 9
    printf '%s\\n' sync >> "$FIXTURE_DIR/calls"
    if [[ ! -e "$FIXTURE_DIR/synced" ]]; then
      touch "$FIXTURE_DIR/synced"
      exit 1
    fi
    ;;
  get)
    [[ "${BW_SESSION:-}" == fixture-session && ! -e "$FIXTURE_DIR/locked" ]] || exit 9
    printf '%s\\n' fixture-secret
    ;;
  lock)
    [[ "${BW_SESSION:-}" == fixture-session ]] || exit 9
    printf '%s\\n' lock >> "$FIXTURE_DIR/calls"
    touch "$FIXTURE_DIR/locked"
    ;;
  *) exit 99 ;;
esac
"""


class SessionTest(unittest.TestCase):
    def test_sync_and_job_failure_keep_session_alive(self):
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Path(temporary)
            fake_bw = fixture / "bw"
            fake_bw.write_text(FAKE_BW)
            fake_bw.chmod(0o700)
            environment = dict(
                os.environ, FIXTURE_DIR=temporary, TMPDIR=temporary,
                PATH=f"{temporary}{os.pathsep}{os.environ['PATH']}",
            )
            with subprocess.Popen(
                ["/bin/bash", str(SESSION_SCRIPT), "10"], env=environment,
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True,
            ) as worker:
                lines = queue.Queue()

                def collect_output():
                    for line in worker.stdout:
                        lines.put(line.rstrip())

                reader = threading.Thread(target=collect_output, daemon=True)
                reader.start()

                def next_line():
                    try:
                        return lines.get(timeout=6)
                    except queue.Empty:
                        self.fail(f"Timed out waiting for the session worker: exit={worker.poll()}")

                try:
                    ready = next_line()
                    self.assertTrue(ready.startswith("SESSION_DIR "))
                    directory = Path(ready.removeprefix("SESSION_DIR "))
                    self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
                    unlock = directory / "session.fifo"
                    jobs = directory / "jobs.fifo"
                    self.assertEqual(unlock.stat().st_mode & 0o777, 0o600)
                    self.assertEqual(jobs.stat().st_mode & 0o777, 0o600)

                    def send(channel, value):
                        descriptor = os.open(channel, os.O_WRONLY | os.O_NONBLOCK)
                        with os.fdopen(descriptor, "w") as stream:
                            stream.write(value + "\n")

                    send(unlock, "fixture-session")
                    self.assertEqual(next_line(), "UNLOCKED")
                    self.assertFalse(unlock.exists())

                    job = directory / "check.sh"
                    job.write_text("exit 42\n")
                    send(jobs, job.name)
                    self.assertEqual(next_line(), "JOB_SYNC_FAILED check.sh")

                    send(jobs, job.name)
                    self.assertEqual(next_line(), "JOB_EXIT check.sh 42")
                    send(jobs, "status")
                    self.assertEqual(next_line(), "UNLOCKED")

                    job.write_text('[[ "$(bw get password fixture)" == fixture-secret ]]\n')
                    send(jobs, job.name)
                    self.assertEqual(next_line(), "JOB_EXIT check.sh 0")
                    send(jobs, "finish")
                    self.assertEqual(next_line(), "LOCKED")
                    self.assertEqual(worker.wait(timeout=6), 0)
                    self.assertFalse(directory.exists())
                    self.assertEqual((fixture / "calls").read_text().splitlines(), ["sync", "sync", "sync", "lock"])
                    reader.join(timeout=6)
                    self.assertFalse(reader.is_alive())
                    self.assertTrue(lines.empty())
                finally:
                    if worker.poll() is None:
                        worker.terminate()
                        worker.wait(timeout=6)


if __name__ == "__main__":
    unittest.main()
