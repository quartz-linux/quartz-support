#!/bin/sh
# usage: make-dtbo.sh out.img
# makes the dtbo image from the devicetree of the newest kernel in
# quartz-kernel/out (a checkout next to this one).
# the firmware builds the devicetree every kernel is started with from this
# image, so the loader's partitions, the usb images and the package must all
# carry the same one. an old copy boots fine but hides the tpm and the video
# decoder and breaks the speaker feedback paths.
set -e
repos=$(cd "$(dirname "$0")/../.." && pwd)
ref=${QUARTZ_REF:-$repos/../ref/hp-googlebook-linux}
core=$(ls -v "$repos"/quartz-kernel/out/kernel-core-*.aarch64.rpm | tail -n 1)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
(cd "$work" && rpm2cpio "$core" | cpio -id --quiet '*/dtb/qcom/x1e80100-google-quartz.dtb')
python3 -I "$ref/tools/mkimages.py" dtbo \
	--base "$(find "$work" -name x1e80100-google-quartz.dtb)" \
	--overlay "$ref/out/placeholder.dtbo" -o "$1" > /dev/null
