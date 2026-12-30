#!/bin/sh
# builds the quartz packages and a dnf repository in a fedora container.
# usage: packaging/build.sh
#   REPO_URL=https://example.org/quartz   where the repository will be served from
#   GPG_KEY_URL=https://example.org/key.asc   public key the packages are signed with.
#                                             without it the repo file says gpgcheck=0
#   FEDORA=45
# output: packaging/repo/fedora-$FEDORA/{noarch,aarch64}/ with repository metadata.
#
# the other repositories are expected as checkouts next to this one. the kernel
# comes from quartz-kernel/out, the boot loader from quartz-uboot/out,
# and the packages that need a native aarch64 build (alloy, libfprint) from
# packaging/aarch64-rpms, where quartz-alloy's packaging/build-native.sh and
# fingerprint/build-libfprint.sh leave them when run on the laptop.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
top=$(dirname "$here")
repos=$(dirname "$top")
fedora=${FEDORA:-45}
version=$(cat "$here/VERSION")
url=${REPO_URL:-https://example.invalid/quartz}

work=$here/work
podman unshare rm -rf "$work" 2> /dev/null || rm -rf "$work"
src=$work/quartz-$version
mkdir -p "$src/boot" "$src/packaging" "$src/fingerprint"
cp -r "$top/audio" "$top/power" "$top/keyboard" "$top/firmware" "$top/LICENSE" "$top/NOTICE" "$top/LICENSES" "$src/"
# the docs the packages ship live in the private docs repository for now
cp -r "$repos/quartz-private/docs" "$src/"
rm -rf "$src"/audio/old-* "$src"/audio/vi-feedback/__pycache__
cp "$top/fingerprint/quartz-fprint.te" "$src/fingerprint/"
cp -r "$here/files" "$src/packaging/"
uboot=$repos/quartz-uboot/out
for p in boot init_boot vendor_boot; do
	[ -f "$uboot/$p.img" ] || {
		echo "$uboot/$p.img is missing: run quartz-uboot/build.sh first" >&2
		exit 1
	}
	cp "$uboot/$p.img" "$src/boot/"
done
# the binary is gpl, so its licence text goes along with it
cp "$repos/quartz-uboot/src/Licenses/gpl-2.0.txt" "$src/boot/"
# every kernel is started with the devicetree the firmware builds from dtbo_a,
# so the image is made from the devicetree of the kernel that goes into the
# repository
sh "$top/tools/make-dtbo.sh" "$src/boot/dtbo.img"

if [ -n "${GPG_KEY_URL:-}" ]; then
	gpgcheck=1 keyline="gpgkey=$GPG_KEY_URL"
else
	gpgcheck=0 keyline="# unsigned build. sign the packages and set gpgkey before publishing"
fi
# without a real address the repo file ships switched off, so dnf doesn't
# fail on a server that isn't there
[ -n "${REPO_URL:-}" ] && enabled=1 || enabled=0
sed -e "s|^enabled=1|enabled=$enabled|" -e "s|@REPO_URL@|$url|" -e "s|@GPGCHECK@|$gpgcheck|" -e "s|@GPGKEY_LINE@|$keyline|" \
	"$here/files/quartz.repo.in" > "$src/packaging/files/quartz.repo"

mkdir -p "$work/SOURCES" "$work/out"
tar -C "$work" -czf "$work/SOURCES/quartz-$version.tar.gz" "quartz-$version"

repo=$here/repo/fedora-$fedora
podman unshare rm -rf "$repo" 2> /dev/null || rm -rf "$repo"
mkdir -p "$repo/noarch" "$repo/aarch64" "$here/aarch64-rpms"
podman run --rm -v "$here:/packaging:ro" -v "$work:/work" -v "$repo:/repo" \
	-v "$repos/quartz-kernel/out:/kernel:ro" "registry.fedoraproject.org/fedora:$fedora" sh -euc '
	dnf -q -y install rpm-build systemd-rpm-macros selinux-policy-devel make createrepo_c > /dev/null 2>&1
	rpmbuild -bb --define "_topdir /work" --define "quartz_version '"$version"'" \
		--define "quartz_url '"$url"'" /packaging/quartz.spec > /work/build.log 2>&1 \
		|| { tail -n 30 /work/build.log; exit 1; }
	cp /work/RPMS/noarch/*.rpm /repo/noarch/
	cp /kernel/kernel-*.aarch64.rpm /repo/aarch64/
	ls /packaging/aarch64-rpms/*.rpm > /dev/null 2>&1 && cp /packaging/aarch64-rpms/*.rpm /repo/aarch64/
	# one repository per arch directory, with the noarch packages in both views
	cp /repo/noarch/*.rpm /repo/aarch64/ && rm -rf /repo/noarch
	createrepo_c -q /repo/aarch64
'
ls "$repo/aarch64"
