# Rabbit R1 Recovery Notes: Bad State, dm-verity/de-verity Corruption, Boot Loops, and Factory Restore

This is a writeup of the recovery path that finally brought a Rabbit R1 back from a bad AVB/dm-verity state after flashing experiments. It is intended for people who see messages like:

- `bad state`
- `download boot image with correct signature`
- `dm-verity corruption`
- `de-verity corruption`
- repeated Rabbit logo / mouse logo / camera movement / reboot loops
- repeated MediaTek preloader enumeration instead of Android boot

This is not a beginner procedure. You can make the device worse if you write the wrong partition. Use the official Rabbit flashing tools first. The raw MediaTek/`seccfg` steps should be treated as last-resort recovery notes.

## Official Files Used

Use the official firmware and official flasher as the starting point:

- Official firmware repo: https://github.com/rabbit-hmi-oss/firmware
- Official web flasher: https://rabbit-hmi-oss.github.io/flashing/

The firmware used in this recovery was:

```text
rabbitOS_v0.8.293
```

The extracted firmware folder contained files like:

```text
MT6765_Android_scatter.txt
boot.img
dtbo.img
gz.img
lk.img
logo.bin
md1img.img
preloader_k65v1_64_bsp.bin
preloader_emmc.img
scp.img
spmfw.img
sspm.img
super_empty.img
super_sparse_backup.img
tee.img
userdata.img
vbmeta.img
vbmeta_system.img
vbmeta_vendor.img
vbmeta_disabled.img
vbmeta_system_disabled.img
vbmeta_vendor_disabled.img
```

## What Went Wrong

There were several separate problems layered on top of each other:

1. The wrong preloader format can leave the device dropping into BROM/preloader instead of booting normally.
2. Flashing disabled vbmeta and then locking the bootloader can produce the `bad state` / `download boot image with correct signature` message.
3. The A/B slot metadata can get burned down until both slots are marked unbootable.
4. The bootloader can persist a dm-verity error state in `seccfg`, causing LK to keep passing:

```text
androidboot.veritymode=eio androidboot.veritymode.managed=yes
```

That last point was the real blocker. Even after reflashing stock images, the R1 kept recreating the AVB managed-verity state and would loop back to preloader.

## Important Warning About vbmeta

Do not relock the bootloader while disabled vbmeta images are flashed.

If you want the device back to factory behavior, use the stock files:

```text
vbmeta.img
vbmeta_system.img
vbmeta_vendor.img
```

Do not use these while relocking:

```text
vbmeta_disabled.img
vbmeta_system_disabled.img
vbmeta_vendor_disabled.img
```

Disabled vbmeta is useful for development on an unlocked device. It is not the correct final factory state for a locked boot chain.

## Symptoms and What They Usually Mean

### `download boot image with correct signature`

This usually points to a locked bootloader trying to boot unsigned/disabled/modified boot-chain content. In this case, the fix was to restore stock vbmeta images and keep the bootloader unlocked during recovery.

### `dm-verity corruption` or `de-verity corruption`

This can persist even after reflashing stock images. In this case, the bootloader was storing dm-verity error state in `seccfg`.

The bootloader log showed:

```text
androidboot.veritymode=eio androidboot.veritymode.managed=yes
```

That line means the bootloader is still telling Android that managed dm-verity is in an error mode.

### Both slots unbootable

Fastboot showed:

```text
slot-retry-count:a: 0
slot-unbootable:a: yes
slot-retry-count:b: 0
slot-unbootable:b: yes
```

That has to be cleared before the device will boot normally.

### The camera moved / mouse logo appeared

That was a good sign. It meant the device had gotten past the earliest boot-chain failure and was actually running more of the Rabbit boot process.

## Tools

These notes used:

- `fastboot`
- `adb` only for passive observation; the R1 did not reliably expose ADB during the broken state
- `mtkclient` for raw MediaTek partition work
- Python with `pyserial` for sending `FASTBOOT` to the MediaTek preloader serial port

On macOS, the R1 appeared in these modes:

```text
0e8d:0003  BROM / IOUSBHostDevice
0e8d:2000  MT65xx Preloader
0e8d:201c  Fastboot
```

## Getting From Preloader to Fastboot

When the R1 appears as `MT65xx Preloader` but not as fastboot, the preloader can be nudged into fastboot by writing ASCII `FASTBOOT` to the serial port.

This watcher worked reliably after a fresh unplug / 15-second side-button hold / replug:

```bash
python3 - <<'PY'
import time, serial, serial.tools.list_ports, subprocess

end = time.time() + 90
while time.time() < end:
    for p in serial.tools.list_ports.comports():
        if p.vid == 0x0e8d and p.pid == 0x2000:
            try:
                with serial.Serial(p.device, 115200, timeout=0.2, write_timeout=1) as ser:
                    ser.write(b"FASTBOOT")
                    ser.flush()
                print("sent FASTBOOT to", p.device, flush=True)
            except Exception as e:
                print("send failed", type(e).__name__, e, flush=True)

    fb = subprocess.run(
        ["fastboot", "devices", "-l"],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    if fb.stdout.strip():
        print("FASTBOOT READY")
        print(fb.stdout, end="", flush=True)
        raise SystemExit(0)

    time.sleep(0.5)

raise SystemExit(2)
PY
```

If serial opens start timing out on macOS, unplug from the Mac, hold the R1 side button for 15 seconds, then plug back in. Do not keep stacking helper processes; make sure nothing is holding `/dev/cu.usbmodem*`.

## Factory Flash Pass

The official scatter for this firmware only supplied A-slot images plus shared `logo`, `super`, and `userdata`. I flashed the official package to slot A first, then mirrored the supplied A-slot boot-chain images to slot B because the device kept falling back after consuming slot retries.

Set a firmware path:

```bash
FW="$HOME/Downloads/rabbit_OS_v0.8.293/rabbit_OS_v0.8.293_20250516110545"
```

Flash the official A-slot set:

```bash
fastboot flash logo "$FW/logo.bin"
fastboot flash md1img_a "$FW/md1img.img"
fastboot flash spmfw_a "$FW/spmfw.img"
fastboot flash scp_a "$FW/scp.img"
fastboot flash sspm_a "$FW/sspm.img"
fastboot flash gz_a "$FW/gz.img"
fastboot flash lk_a "$FW/lk.img"
fastboot flash boot_a "$FW/boot.img"
fastboot flash dtbo_a "$FW/dtbo.img"
fastboot flash tee_a "$FW/tee.img"
fastboot flash vbmeta_a "$FW/vbmeta.img"
fastboot flash vbmeta_system_a "$FW/vbmeta_system.img"
fastboot flash vbmeta_vendor_a "$FW/vbmeta_vendor.img"
```

Rebuild shared dynamic/system partitions:

```bash
fastboot wipe-super "$FW/super_empty.img"
fastboot erase super
fastboot flash super "$FW/super_sparse_backup.img"
fastboot flash userdata "$FW/userdata.img"
fastboot erase metadata
fastboot erase frp
fastboot erase expdb
```

Mirror the supplied boot-chain images to B as a recovery measure:

```bash
fastboot flash md1img_b "$FW/md1img.img"
fastboot flash spmfw_b "$FW/spmfw.img"
fastboot flash scp_b "$FW/scp.img"
fastboot flash sspm_b "$FW/sspm.img"
fastboot flash gz_b "$FW/gz.img"
fastboot flash lk_b "$FW/lk.img"
fastboot flash boot_b "$FW/boot.img"
fastboot flash dtbo_b "$FW/dtbo.img"
fastboot flash tee_b "$FW/tee.img"
fastboot flash vbmeta_b "$FW/vbmeta.img"
fastboot flash vbmeta_system_b "$FW/vbmeta_system.img"
fastboot flash vbmeta_vendor_b "$FW/vbmeta_vendor.img"
```

Reset slot metadata:

```bash
fastboot erase boot_para
fastboot erase para
fastboot reboot bootloader
```

Catch fastboot again, then:

```bash
fastboot --set-active=a

fastboot getvar current-slot
fastboot getvar slot-retry-count:a
fastboot getvar slot-unbootable:a
fastboot getvar slot-successful:a
fastboot getvar slot-retry-count:b
fastboot getvar slot-unbootable:b
fastboot getvar slot-successful:b
```

A healthy recovery state looked like:

```text
current-slot: a
slot-retry-count:a: 7
slot-unbootable:a: no
slot-successful:a: yes
slot-retry-count:b: 7
slot-unbootable:b: no
```

## The Final Blocker: seccfg dm-verity State

After a full stock flash, the R1 still looped. Fresh boot logs from `expdb` showed AVB verification was passing, but the bootloader still appended:

```text
androidboot.veritymode=eio androidboot.veritymode.managed=yes
```

The string table in `lk.img` showed relevant functions and messages:

```text
get_dm_verity_status
seccfg_set_dm_verity_state
seccfg_get_dm_verity_state
clear_dm_verity_status
avb.managed_verity_mode
dm-verity corruption
```

That pointed to `seccfg`.

The bad `seccfg` V4 header looked like this:

```text
offset 0x00: magic                  4d4d4d4d  ("MMMM")
offset 0x04: version                04000000
offset 0x08: size                   3c000000
offset 0x0c: lock_state             03000000
offset 0x10: critical/dm-verity     01000000
offset 0x14: sboot_runtime          00000000
offset 0x18: end flag               45454545  ("EEEE")
```

In this case, `lock_state=3` meant unlocked, but the word at offset `0x10` was still `1`. On this device/build, LK treated that as the persistent dm-verity error state. Clearing only the named `avb.managed_verity_mode` record was not enough; LK recreated it on the next boot because the header still had the error state.

The fix that finally moved the device into a real boot was:

- keep `lock_state=3`
- set the offset `0x10` word to `0`
- zero the `avb.managed_verity_mode` record at `0x240-0x2c0`
- write that corrected `seccfg` back

After that write, the camera moved and the R1 booted into first-boot setup.

## Generating a Corrected seccfg Header

I used `mtkclient`'s V4 seccfg code to generate a properly signed/authenticated V4 header rather than hand-editing the encrypted hash.

I patched `mtkclient/Library/Hardware/seccfg.py` so unlock would generate `critical_lock_state=0` instead of `1`.

Patch:

```diff
--- a/mtkclient/Library/Hardware/seccfg.py
+++ b/mtkclient/Library/Hardware/seccfg.py
@@
-        elif lockflag == "unlock" and self.lock_state == 3:
+        elif lockflag == "unlock" and self.lock_state == 3 and self.critical_lock_state == 0:
             return False, "Device is already unlocked"
         if lockflag == "unlock":
             self.lock_state = 3
-            self.critical_lock_state = 1
+            self.critical_lock_state = int(os.environ.get("MTK_SECCFG_UNLOCK_CRITICAL_STATE", "0"), 0)
```

I also patched the xflash seccfg path to dump the generated candidate before writing, because the short direct write path was unreliable:

```diff
--- a/mtkclient/Library/DA/xflash/extension/xflash.py
+++ b/mtkclient/Library/DA/xflash/extension/xflash.py
@@
         ret, writedata = sc_org.create(lockflag=lockflag)
         if ret is False:
             return False, writedata
+        dump_path = os.environ.get("R1_SECCFG_DUMP")
+        if dump_path:
+            with open(dump_path, "wb") as wf:
+                wf.write(writedata)
+            self.info(f"Wrote generated seccfg candidate to {dump_path}")
```

Then generate the 512-byte header:

```bash
MTK_SECCFG_UNLOCK_CRITICAL_STATE=0 \
R1_SECCFG_DUMP=/tmp/r1_generated_unlock_critical0_seccfg.bin \
R1_SKIP_BYPASS=1 \
mtk da seccfg unlock \
  --serialport DETECT \
  --preloader "$FW/preloader_k65v1_64_bsp.bin"
```

The direct `da seccfg unlock` write may fail. In my case that was OK because it produced the generated header dump.

## Building the Full Corrected seccfg Image

First dump the existing full seccfg:

```bash
R1_SKIP_BYPASS=1 \
mtk r seccfg /tmp/r1_seccfg_current.bin \
  --serialport DETECT \
  --preloader "$FW/preloader_k65v1_64_bsp.bin"
```

Then combine the signed corrected header with the current full partition image and clear the managed-verity record:

```bash
python3 - <<'PY'
from pathlib import Path

base = bytearray(Path("/tmp/r1_seccfg_current.bin").read_bytes())
head = Path("/tmp/r1_generated_unlock_critical0_seccfg.bin").read_bytes()

# Replace authenticated V4 seccfg header.
base[:len(head)] = head

# Clear AVB managed-verity persistent record.
base[0x240:0x2c0] = b"\x00" * (0x2c0 - 0x240)

out = Path("/tmp/r1_seccfg_unlock_critical0_clear_verity_full.bin")
out.write_bytes(base)

print("wrote", out)
print("size", len(base))
print("lock_state", int.from_bytes(base[0x0c:0x10], "little"))
print("critical/dm-verity state", int.from_bytes(base[0x10:0x14], "little"))
print("managed-verity record nonzero?", any(base[0x240:0x2c0]))
PY
```

Expected output:

```text
lock_state 3
critical/dm-verity state 0
managed-verity record nonzero? False
```

Write it:

```bash
R1_SKIP_BYPASS=1 \
mtk w seccfg /tmp/r1_seccfg_unlock_critical0_clear_verity_full.bin \
  --serialport DETECT \
  --preloader "$FW/preloader_k65v1_64_bsp.bin"
```

In this recovery, the write reported a failure late in the partition at offset `0x00600000`, but the critical header and AVB record area are at the beginning of the partition and had already been written. Immediately after that, the camera moved and the device booted.

If you get a late write error, do not immediately assume failure. Watch the device. If the camera moves or the first-boot UI appears, stop sending commands and let it boot.

## After the seccfg Fix

Once the corrected `seccfg` is written:

1. Do not send more flash commands if the device starts booting.
2. If you still need fastboot, catch fastboot and reset the slot metadata again:

```bash
fastboot erase boot_para
fastboot erase para
fastboot reboot bootloader
```

Then:

```bash
fastboot --set-active=a
fastboot reboot
```

3. Let first boot settle.
4. When the screen says `click to continue`, single-click the side button. Do not hold it.

## What Not To Do

- Do not relock while disabled vbmeta is flashed.
- Do not repeatedly hammer the preloader port if macOS serial opens are timing out; unplug, hold side button 15 seconds, replug.
- Do not erase NVRAM/protect/proinfo/calibration partitions unless you know exactly why. The official scatter marks many of those as not-downloadable/protected.
- Do not assume `fastboot --set-active=a` has actually changed live slot state until you reboot the bootloader and re-check.
- Do not keep helper scripts running while the device is trying to boot.

## Helpful Checks

Check fastboot state:

```bash
fastboot devices -l
fastboot getvar unlocked
fastboot getvar secure
fastboot getvar current-slot
fastboot getvar slot-retry-count:a
fastboot getvar slot-unbootable:a
fastboot getvar slot-successful:a
fastboot getvar slot-retry-count:b
fastboot getvar slot-unbootable:b
fastboot getvar slot-successful:b
fastboot getvar battery-voltage
fastboot getvar battery-soc-ok
```

Look for USB modes on macOS:

```bash
python3 - <<'PY'
import serial.tools.list_ports

for p in serial.tools.list_ports.comports():
    if p.vid in (0x0e8d, 0x18d1):
        print(p.device, hex(p.vid), hex(p.pid), p.description)
PY
```

Check that nothing is holding the port:

```bash
lsof /dev/cu.usbmodem* /dev/tty.usbmodem* 2>/dev/null || true
```

## The Short Version

The actual winning sequence was:

1. Restore official firmware images.
2. Restore stock vbmeta.
3. Mirror boot-chain images to both A and B.
4. Reset `boot_para` and `para`.
5. Keep the bootloader unlocked.
6. Clear the dm-verity/seccfg state:
   - `lock_state=3`
   - offset `0x10` word set to `0`
   - zero `avb.managed_verity_mode` record at `0x240-0x2c0`
7. Stop touching it when the camera moves / first boot starts.

That final `seccfg` correction is what changed the device from looping with de-verity corruption into actually booting.

