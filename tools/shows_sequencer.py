#!/usr/bin/env python3
"""Run command 1, pause, run command 2 for 2 minutes, Ctrl-C it, then run command 3."""

import os
import signal
import subprocess
import sys
import time

# Edit these to the terminal commands you want to run (exactly as you'd type them)
COMMAND_1 = "python3 tools/pixelpaint.py 10.0.0.44 --file shows/fcbuild.txt"
COMMAND_2 = "python3 tools/pixelpaint.py 10.0.0.44 --file shows/smoke_test2.txt --loop"  # a long-running command
COMMAND_3 = "python3 tools/pixelpaint.py 10.0.0.44 --file shows/fcbuild.txt"

PAUSE_SECONDS = 2
RUN_SECONDS = 120  # two minutes
SHUTDOWN_GRACE = 10  # seconds to wait for command 2 to exit after Ctrl-C

IS_WINDOWS = sys.platform == "win32"


def interrupt(proc):
    """Send the equivalent of Ctrl-C to the command and anything it spawned."""
    if IS_WINDOWS:
        proc.send_signal(signal.CTRL_BREAK_EVENT)
    else:
        os.killpg(proc.pid, signal.SIGINT)


def stop(proc, sig):
    if IS_WINDOWS:
        proc.terminate() if sig == signal.SIGTERM else proc.kill()
    else:
        os.killpg(proc.pid, sig)


def main():
    # 1. Run the first command and wait for it to finish
    print(f"Running: {COMMAND_1}")
    subprocess.run(COMMAND_1, shell=True, check=True)

    # 2. Wait a couple seconds
    time.sleep(PAUSE_SECONDS)

    # 3. Start the second command (don't block on it)
    print(f"Starting: {COMMAND_2}  (for {RUN_SECONDS} seconds)")
    if IS_WINDOWS:
        kwargs = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    else:
        # Own process group, so Ctrl-C reaches the command itself, not just the shell
        kwargs = {"start_new_session": True}
    proc = subprocess.Popen(COMMAND_2, shell=True, **kwargs)

    try:
        proc.wait(timeout=RUN_SECONDS)
        print(f"Command 2 exited on its own (code {proc.returncode}).")
    except subprocess.TimeoutExpired:
        # 4. Two minutes are up: Ctrl-C
        print("Sending Ctrl-C to command 2...")
        interrupt(proc)
        try:
            proc.wait(timeout=SHUTDOWN_GRACE)
        except subprocess.TimeoutExpired:
            print("Command 2 ignored Ctrl-C; terminating.")
            stop(proc, signal.SIGTERM)
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                stop(proc, getattr(signal, "SIGKILL", signal.SIGTERM))
                proc.wait()

    # 5. Run the third command
    print(f"Running: {COMMAND_3}")
    subprocess.run(COMMAND_3, shell=True, check=True)


if __name__ == "__main__":
    main()
