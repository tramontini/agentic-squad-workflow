"""Run external commands with time limits and captured diagnostics."""

import os
import signal
import subprocess


def execute(args, cwd, prompt=None, timeout=60):
    """Return trimmed stdout and stop the process group if communication is interrupted."""
    with subprocess.Popen(
        args,
        cwd=cwd,
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    ) as proc:
        try:
            out, err = proc.communicate(prompt, timeout=timeout)
        except BaseException:
            os.killpg(proc.pid, signal.SIGKILL)
            raise
        if proc.returncode:
            raise RuntimeError(f"{args[0]} ({proc.returncode}) {(err or out)[-2000:]}")
        return out.strip()
