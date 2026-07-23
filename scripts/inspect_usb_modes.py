#!/usr/bin/env python3
"""List visible Rabbit R1 / MediaTek USB modes."""

from __future__ import annotations

import serial.tools.list_ports


KNOWN = {
    (0x0E8D, 0x0003): "MediaTek BROM",
    (0x0E8D, 0x2000): "MediaTek preloader",
    (0x0E8D, 0x201C): "MediaTek fastboot",
    (0x18D1, None): "Google/Android USB",
}


def label_for(vid: int | None, pid: int | None) -> str:
    if vid is None:
        return "unknown"
    exact = KNOWN.get((vid, pid))
    if exact:
        return exact
    vendor = KNOWN.get((vid, None))
    if vendor:
        return vendor
    return "unclassified"


def main() -> int:
    found = False
    for port in serial.tools.list_ports.comports():
        if port.vid in (0x0E8D, 0x18D1):
            found = True
            vid = f"0x{port.vid:04x}" if port.vid is not None else "unknown"
            pid = f"0x{port.pid:04x}" if port.pid is not None else "unknown"
            print(f"{port.device}\t{vid}:{pid}\t{label_for(port.vid, port.pid)}\t{port.description}")
    if not found:
        print("No Rabbit R1 / MediaTek / Android USB device detected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

