#!/bin/bash
# builds a disk image depthcharge's "boot from external disk" should accept:
# a gpt carrying the android slot-a boot partitions, laid out like the stock nvme.
# usage: tools/make-usb-image.sh <dir with boot.img etc> <output.img>
set -euo pipefail

src=$1
out=$2

# name, size in MiB, type guid. types and the vbmeta attrs are copied from the stock gpt:
# vboot finds a slot by the android vbmeta type guid and orders slots by the cros
# priority/successful bits on that entry (priority 15, successful).
parts=(
    "vbmeta_a 4 88434509-D9D1-487D-B82C-15EF964CBD4B"
    "init_boot_a 8 0FC63DAF-8483-4772-8E79-3D69D8477DE4"
    "vendor_boot_a 32 0FC63DAF-8483-4772-8E79-3D69D8477DE4"
    "boot_a 64 FE3A2A5D-4F32-41A7-B725-ACCC3285A309"
    "dtbo_a 8 0FC63DAF-8483-4772-8E79-3D69D8477DE4"
    "misc 4 0FC63DAF-8483-4772-8E79-3D69D8477DE4"
)

rm -f "$out"
truncate -s 128M "$out"

{
    echo "label: gpt"
    for p in "${parts[@]}"; do
        read -r name mib type <<< "$p"
        attrs=""
        [ "$name" = vbmeta_a ] && attrs=', attrs="GUID:48,49,50,51,56"'
        echo "size=${mib}MiB, type=$type, name=\"$name\"$attrs"
    done
} | sfdisk --quiet "$out"

sfdisk --dump "$out" | while read -r line; do
    name=$(sed -n 's/.*name="\([^"]*\)".*/\1/p' <<< "$line")
    [ -n "$name" ] || continue
    img=$src/${name%_a}.img
    [ -f "$img" ] || continue
    start=$(sed -n 's/.*start= *\([0-9]*\).*/\1/p' <<< "$line")
    dd if="$img" of="$out" bs=512 seek="$start" conv=notrunc status=none
    echo "wrote $(basename "$img") to $name at sector $start"
done

sfdisk --dump "$out"
