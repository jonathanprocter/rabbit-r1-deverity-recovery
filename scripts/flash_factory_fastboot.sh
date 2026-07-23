#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${FW:-}" ]]; then
  echo "Set FW to the extracted Rabbit firmware folder." >&2
  echo "Example: FW=\$HOME/Downloads/rabbit_OS_v0.8.293/rabbit_OS_v0.8.293_20250516110545" >&2
  exit 2
fi

if [[ "${I_UNDERSTAND_THIS_WIPES_R1:-}" != "1" ]]; then
  echo "Refusing to run without I_UNDERSTAND_THIS_WIPES_R1=1." >&2
  echo "This flashes/wipes Rabbit R1 partitions." >&2
  exit 2
fi

required=(
  logo.bin md1img.img spmfw.img scp.img sspm.img gz.img lk.img boot.img dtbo.img tee.img
  vbmeta.img vbmeta_system.img vbmeta_vendor.img super_empty.img super_sparse_backup.img userdata.img
)

for file in "${required[@]}"; do
  if [[ ! -f "$FW/$file" ]]; then
    echo "Missing firmware file: $FW/$file" >&2
    exit 2
  fi
done

run() {
  printf '\n$'
  printf ' %q' "$@"
  printf '\n'
  "$@"
}

echo "About to flash official Rabbit R1 images from: $FW"
fastboot devices -l

run fastboot flash logo "$FW/logo.bin"

for slot in a b; do
  run fastboot flash "md1img_${slot}" "$FW/md1img.img"
  run fastboot flash "spmfw_${slot}" "$FW/spmfw.img"
  run fastboot flash "scp_${slot}" "$FW/scp.img"
  run fastboot flash "sspm_${slot}" "$FW/sspm.img"
  run fastboot flash "gz_${slot}" "$FW/gz.img"
  run fastboot flash "lk_${slot}" "$FW/lk.img"
  run fastboot flash "boot_${slot}" "$FW/boot.img"
  run fastboot flash "dtbo_${slot}" "$FW/dtbo.img"
  run fastboot flash "tee_${slot}" "$FW/tee.img"
  run fastboot flash "vbmeta_${slot}" "$FW/vbmeta.img"
  run fastboot flash "vbmeta_system_${slot}" "$FW/vbmeta_system.img"
  run fastboot flash "vbmeta_vendor_${slot}" "$FW/vbmeta_vendor.img"
done

run fastboot wipe-super "$FW/super_empty.img"
run fastboot erase super
run fastboot flash super "$FW/super_sparse_backup.img"
run fastboot flash userdata "$FW/userdata.img"
run fastboot erase metadata
run fastboot erase frp
run fastboot erase expdb
run fastboot erase boot_para
run fastboot erase para
run fastboot --set-active=a

echo
echo "Factory fastboot pass complete."
echo "Recommended next step: fastboot reboot bootloader, catch fastboot again, then re-check slot variables."

