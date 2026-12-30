#!/bin/bash
# rebuilds fedora's libfprint with the chromeos fingerprint mcu driver (crfpmoc)
# that the googlebook's reader needs. run on the laptop itself: it's a small
# native build, and cross-building a meson/gobject-introspection package isn't
# worth the trouble. the patches sit next to this script: the first two are
# the community repo's, the third is ours.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
top=$HOME/fpbuild/rpmbuild
rm -rf "$top"
mkdir -p "$HOME/fpbuild/srpm"
cd "$HOME/fpbuild/srpm"
ls libfprint-*.src.rpm > /dev/null 2>&1 || dnf -q -y download --source libfprint
srpm=$(ls -v libfprint-*.src.rpm | tail -n 1)
rpm -i --define "_topdir $top" "$srpm" 2> /dev/null

spec=$top/SPECS/libfprint.spec
cp "$here"/libfprint-*-crfpmoc*.patch "$top/SOURCES/"
# numbered high so they go on after anything fedora carries. a release suffix of
# our own keeps the package from being mistaken for fedora's.
sed -i -E 's/^(Release:\s*.*)$/\1.quartz2/' "$spec"
sed -i '0,/^%description/s//Patch9001: libfprint-1.94.100-crfpmoc.patch\nPatch9002: libfprint-1.94.100-crfpmoc-newer-firmware.patch\nPatch9003: libfprint-1.94.100-crfpmoc-enroll-progress.patch\n\n%description/' "$spec"
grep -q '^Patch9003' "$spec"

sudo -n dnf -q -y builddep "$spec" 2> /dev/null || echo "build dependencies not installed by this run: sudo needs a password"
rpmbuild -bb --define "_topdir $top" "$spec" > "$HOME/fpbuild/build.log" 2>&1
ls -la "$top"/RPMS/*/
