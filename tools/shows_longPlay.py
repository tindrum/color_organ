#!/usr/bin/env python3
"""Repeat: run command 1, pause, run command 2 for 2 minutes, Ctrl-C it, run command 3.

Loops until you halt this script (Ctrl-C in its terminal, or `kill <pid>`).
"""

import os
import signal
import subprocess
import sys
import time

# Edit these to the terminal commands you want to run (exactly as you'd type them)
COMMAND_INIT = "python3 tools/pixelpaint.py 10.0.0.44 --file shows/fcbuild.txt" 
COMMAND_TRAIN_ACCEL = "python3 tools/pixelpaint.py 10.0.0.44 --file shows/trainAccel.txt"
COMMAND_TRAIN_RUNNING = "python3 tools/pixlelpaint.py 10.0.0.44 --file shows/trainRunning.txt --loop"
COMMAND_TRAIN_DECEL = "python3 tools/pixelpaint.py 10.0.0.44 --file shows/trainDecel.txt"
COMMAND_TRAIN_IN_STATION = "python3 tools/pixelpaint.py 10.0.0.44 --file shows/trainStation.txt --loop"
COMMAND_TRAIN_LEAVING_STATION = "python3 tools/pixelpaint.py 10.0.0.44 --file shows/trainLeaving.txt"

COMMAND_1 = "python3 tools/pixelpaint.py 10.0.0.44 --file shows/fcbuild.txt" 
COMMAND_2 = "python3 tools/pixelpaint.py 10.0.0.44 --file shows/smoke_test2.txt --loop"  # a long-running command
COMMAND_3 = "python3 tools/pixelpaint.py 10.0.0.44 --file shows/fcbuild.txt"
COMMAND_4 = "python3 tools/pixelpaint.py 10.0.0.43 --demo & python3 tools/pixelpaint.py 10.0.0.44 --file shows/fcbuild.txt"  #turn overhead string to something

PAUSE_SECONDS = 2
SHOW_PAUSE_SECONDS = 0
RUN_SECONDS_moving = 120  # two minutes
RUN_SECONDS_starting = 20  # two minutes
RUN_SECONDS_stopping = 20  # two minutes
RUN_SECONDS_station = 60  # two minutes
SHUTDOWN_GRACE = 10  # seconds to wait for command 2 to exit after Ctrl-C
DELAY_BETWEEN_CYCLES = 0  # seconds to rest after command 3, before starting over
STOP_ON_ERROR = False  # True: halt the loop if command 1 or 3 fails

IS_WINDOWS = sys.platform == "win32"


def interrupt(proc):
    """Send the equivalent of Ctrl-C to the command and anything it spawned."""
    if IS_WINDOWS:
        proc.send_signal(signal.CTRL_BREAK_EVENT)
    else:
        os.killpg(proc.pid, signal.SIGINT)


def force_stop(proc, kill=False):
    if IS_WINDOWS:
        proc.kill() if kill else proc.terminate()
    else:
        os.killpg(proc.pid, signal.SIGKILL if kill else signal.SIGTERM)


def stop_gracefully(proc):
    """Ctrl-C the process, escalating to terminate/kill if it won't exit."""
    if proc.poll() is not None:
        return
    interrupt(proc)
    try:
        proc.wait(timeout=SHUTDOWN_GRACE)
        return
    except subprocess.TimeoutExpired:
        print("Command 2 ignored Ctrl-C; terminating.")
    force_stop(proc)
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        force_stop(proc, kill=True)
        proc.wait()


def run_step(command):
    result = subprocess.run(command, shell=True)
    if result.returncode != 0:
        print(f"Command failed (exit {result.returncode}): {command}")
        if STOP_ON_ERROR:
            sys.exit(result.returncode)


def run_cycle():


    # 1. Start with train in station, in its own process group
    print(f"Starting: {COMMAND_TRAIN_IN_STATION}  (for {RUN_SECONDS_station} seconds)")
    if IS_WINDOWS:
        kwargs = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    else:
        kwargs = {"start_new_session": True}
    proc = subprocess.Popen(COMMAND_TRAIN_IN_STATION, shell=True, **kwargs)

    try:
        try:
            proc.wait(timeout=RUN_SECONDS_station)
            print(f"Command 2 exited on its own (code {proc.returncode}).")
        except subprocess.TimeoutExpired:
            # 4. Time's up: Ctrl-C it
            print("Sending Ctrl-C to command 2...")
            stop_gracefully(proc)
    except BaseException:
        # The whole script is being halted: don't leave command 2 running
        stop_gracefully(proc)
        raise

    # 2. Train preparing to leave station, wait for it to finish
    # ALL ABOARD!
    print(f"Running: {COMMAND_TRAIN_LEAVING_STATION}")
    run_step(COMMAND_TRAIN_LEAVING_STATION)

    # Pause
    time.sleep(SHOW_PAUSE_SECONDS)

    # 3. Train Accelerating, wait for it to finish
    print(f"Running: {COMMAND_TRAIN_ACCEL}")
    run_step(COMMAND_TRAIN_ACCEL)

    # Pause
    time.sleep(SHOW_PAUSE_SECONDS)

    # 4. Train running full, in its own process group
    print(f"Starting: {COMMAND_TRAIN_RUNNING}  (for {RUN_SECONDS_moving} seconds)")
    if IS_WINDOWS:
        kwargs = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    else:
        kwargs = {"start_new_session": True}
    proc = subprocess.Popen(COMMAND_TRAIN_RUNNING, shell=True, **kwargs)

    try:
        try:
            proc.wait(timeout=RUN_SECONDS_moving)
            print(f"Command 2 exited on its own (code {proc.returncode}).")
        except subprocess.TimeoutExpired:
            # 4. Time's up: Ctrl-C it
            print("Sending Ctrl-C to command 2...")
            stop_gracefully(proc)
    except BaseException:
        # The whole script is being halted: don't leave command 2 running
        stop_gracefully(proc)
        raise

    # 5. Train Accelerating, wait for it to finish
    print(f"Running: {COMMAND_TRAIN_DECEL}")
    run_step(COMMAND_TRAIN_DECEL)

    # Pause
    time.sleep(SHOW_PAUSE_SECONDS)



def main():
    # Treat `kill <pid>` like Ctrl-C so cleanup always happens
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))

    # 1. Startup command, wait for it to finish
    print(f"Running: {COMMAND_1}")
    run_step(COMMAND_INIT)

    # 2. Pause
    time.sleep(PAUSE_SECONDS)


    cycle = 0
    try:
        while True:
            cycle += 1
            print(f"\n=== Cycle {cycle} ===")
            run_cycle()
            if DELAY_BETWEEN_CYCLES:
                time.sleep(DELAY_BETWEEN_CYCLES)
    except KeyboardInterrupt:
        print("\nHalted. Exiting.")


if __name__ == "__main__":
    main()
