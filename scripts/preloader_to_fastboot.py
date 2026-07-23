#!/usr/bin/env python3
"""Watch for MT65xx preloader and send the Rabbit R1 FASTBOOT trigger."""

from __future__ import annotations

import argparse
import subprocess
import time

import serial
import serial.tools.list_ports


MTK_VID = 0x0E8D
PRELOADER_PID = 0x2000


def fastboot_devices() -> str:
    proc = subprocess.run(
        ["fastboot", "devices", "-l"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    return proc.stdout.strip()


def send_fastboot(device: str) -> None:
    with serial.Serial(device, 115200, timeout=0.2, write_timeout=1) as ser:
        ser.write(b"FASTBOOT")
        ser.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=90.0, help="Seconds to wait for fastboot.")
    parser.add_argument("--interval", type=float, default=0.5, help="Polling interval in seconds.")
    args = parser.parse_args()

    deadline = time.time() + args.timeout
    last_state = None

    while time.time() < deadline:
        ports = [
            p
            for p in serial.tools.list_ports.comports()
            if p.vid == MTK_VID and p.pid == PRELOADER_PID
        ]

        state = tuple((p.device, p.vid, p.pid, p.description) for p in ports)
        if state != last_state:
            if ports:
                for port in ports:
                    print(f"preloader: {port.device} {port.description}", flush=True)
            else:
                print("waiting for preloader...", flush=True)
            last_state = state

        for port in ports:
            try:
                send_fastboot(port.device)
                print(f"sent FASTBOOT to {port.device}", flush=True)
            except Exception as exc:  # noqa: BLE001 - diagnostic helper
                print(f"send failed on {port.device}: {type(exc).__name__}: {exc}", flush=True)

        devices = fastboot_devices()
        if devices:
            print("FASTBOOT READY")
            print(devices)
            return 0

        time.sleep(args.interval)

    print("Timed out waiting for fastboot.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

