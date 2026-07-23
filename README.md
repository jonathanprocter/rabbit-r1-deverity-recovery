# Rabbit R1 dm-verity Recovery Toolkit

Community recovery notes and helper scripts for Rabbit R1 devices that get stuck after flashing with messages such as:

- `bad state`
- `download boot image with correct signature`
- `dm-verity corruption`
- `de-verity corruption`
- repeated Rabbit logo / mouse logo / preloader boot loops

This repository does not include Rabbit firmware images. Use Rabbit's official firmware and flasher:

- Official firmware: https://github.com/rabbit-hmi-oss/firmware
- Official flasher: https://rabbit-hmi-oss.github.io/flashing/

## Start Here

Read the full recovery writeup first:

[docs/rabbit-r1-de-verity-recovery-community-writeup.md](docs/rabbit-r1-de-verity-recovery-community-writeup.md)

The short version of the recovery that worked:

1. Restore official Rabbit firmware images.
2. Restore stock vbmeta, not disabled vbmeta.
3. Reset A/B slot metadata.
4. If the device still reports dm-verity/de-verity corruption, clear the dm-verity state in `seccfg`.
5. Stop sending commands as soon as the device begins a real first boot.

## Repository Contents

```text
docs/
  rabbit-r1-de-verity-recovery-community-writeup.md
scripts/
  build_seccfg_clear_verity.py
  flash_factory_fastboot.sh
  inspect_usb_modes.py
  preloader_to_fastboot.py
patches/
  mtkclient-seccfg-critical0.patch
requirements.txt
```

## Install Helper Dependencies

The Python helper scripts only require `pyserial`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

You will also need external tools for recovery work:

- `fastboot`
- `adb` for passive observation, if available
- `mtkclient` for raw MediaTek partition work

## Safety Notes

This is advanced recovery work. Read these before running anything:

- Do not relock the bootloader while disabled vbmeta images are flashed.
- Do not publish or share your device serial, MEID, SOCID, or dumps of identity/calibration partitions.
- Do not erase NVRAM, protect, proinfo, or calibration partitions unless you know exactly why.
- Do not run multiple tools against the preloader port at the same time.
- If macOS serial opens start timing out, unplug from the Mac, hold the side button for 15 seconds, then plug back in.
- Firmware images are intentionally not redistributed here. Download them from Rabbit's official repository.

## Helper Script Overview

### `inspect_usb_modes.py`

Lists visible MediaTek/Google USB modes:

```bash
python scripts/inspect_usb_modes.py
```

### `preloader_to_fastboot.py`

Watches for the MT65xx preloader and sends the ASCII `FASTBOOT` trigger:

```bash
python scripts/preloader_to_fastboot.py --timeout 90
```

### `flash_factory_fastboot.sh`

Runs the official fastboot flash sequence used in the writeup. This is destructive and requires explicit confirmation:

```bash
FW=/path/to/rabbit_OS_v0.8.293_20250516110545 \
I_UNDERSTAND_THIS_WIPES_R1=1 \
bash scripts/flash_factory_fastboot.sh
```

### `build_seccfg_clear_verity.py`

Builds a full corrected `seccfg` image from:

- a full current `seccfg` dump
- a 512-byte signed/generated V4 seccfg header

It sets no bytes itself in the authenticated header; it only verifies the header and merges it into a full image, then clears the `avb.managed_verity_mode` record area.

```bash
python scripts/build_seccfg_clear_verity.py \
  --current /tmp/r1_seccfg_current.bin \
  --generated-header /tmp/r1_generated_unlock_critical0_seccfg.bin \
  --output /tmp/r1_seccfg_unlock_critical0_clear_verity_full.bin
```

Expected checks:

```text
lock_state: 3
critical_state: 0
managed_verity_record_nonzero: False
```

## mtkclient Patch

The patch in [patches/mtkclient-seccfg-critical0.patch](patches/mtkclient-seccfg-critical0.patch) adds an environment-variable controlled way to generate a V4 seccfg unlock header with the critical/dm-verity state word set to `0`.

This patch is only for generating a corrected header. Review the writeup before using it.

## License

MIT for the scripts and documentation in this repository. Rabbit firmware remains owned/licensed by its upstream project and is not redistributed here.

