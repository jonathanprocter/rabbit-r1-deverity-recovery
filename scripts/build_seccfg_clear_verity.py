#!/usr/bin/env python3
"""Build a full Rabbit R1 seccfg image with dm-verity state cleared.

This script does not sign or encrypt a seccfg header. It expects a signed/generated
512-byte V4 seccfg header from mtkclient and merges it into a full seccfg dump.
"""

from __future__ import annotations

import argparse
from pathlib import Path


MAGIC = b"MMMM"
END_FLAG_OFFSET = 0x18
END_FLAG = b"EEEE"
LOCK_STATE_OFFSET = 0x0C
CRITICAL_STATE_OFFSET = 0x10
MANAGED_VERITY_START = 0x240
MANAGED_VERITY_END = 0x2C0


def u32le(data: bytes | bytearray, offset: int) -> int:
    return int.from_bytes(data[offset : offset + 4], "little")


def validate_header(header: bytes) -> None:
    if len(header) % 0x200 != 0:
        raise ValueError("generated header length must be sector-aligned")
    if len(header) < 0x200:
        raise ValueError("generated header is too small")
    if header[:4] != MAGIC:
        raise ValueError("generated header does not start with V4 seccfg magic")
    if header[END_FLAG_OFFSET : END_FLAG_OFFSET + 4] != END_FLAG:
        raise ValueError("generated header does not contain the V4 end flag")
    lock_state = u32le(header, LOCK_STATE_OFFSET)
    critical_state = u32le(header, CRITICAL_STATE_OFFSET)
    if lock_state != 3:
        raise ValueError(f"expected unlocked lock_state=3, got {lock_state}")
    if critical_state != 0:
        raise ValueError(f"expected critical/dm-verity state=0, got {critical_state}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", required=True, type=Path, help="Full current seccfg dump.")
    parser.add_argument(
        "--generated-header",
        required=True,
        type=Path,
        help="Signed/generated seccfg header, usually 512 bytes.",
    )
    parser.add_argument("--output", required=True, type=Path, help="Output full seccfg image.")
    args = parser.parse_args()

    current = bytearray(args.current.read_bytes())
    header = args.generated_header.read_bytes()
    validate_header(header)

    if len(current) < MANAGED_VERITY_END:
        raise ValueError("current seccfg dump is too small")
    if current[:4] != MAGIC:
        raise ValueError("current seccfg dump does not start with V4 seccfg magic")

    current[: len(header)] = header
    current[MANAGED_VERITY_START:MANAGED_VERITY_END] = b"\x00" * (
        MANAGED_VERITY_END - MANAGED_VERITY_START
    )

    args.output.write_bytes(current)

    print(f"wrote: {args.output}")
    print(f"size: {len(current)}")
    print(f"lock_state: {u32le(current, LOCK_STATE_OFFSET)}")
    print(f"critical_state: {u32le(current, CRITICAL_STATE_OFFSET)}")
    print(
        "managed_verity_record_nonzero:",
        any(current[MANAGED_VERITY_START:MANAGED_VERITY_END]),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

