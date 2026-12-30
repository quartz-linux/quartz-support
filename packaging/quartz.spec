# everything for the hp googlebook (quartz) that isn't the kernel, libfprint or
# alloy: one source tree, a handful of small packages. all of it is scripts,
# config and prebuilt data, so it builds as noarch.
Name:           quartz
Version:        %{quartz_version}
Release:        1%{?dist}
Summary:        Hardware support for the HP Googlebook 14 (Snapdragon X Elite)
License:        GPL-3.0-or-later
URL:            %{quartz_url}
Source0:        quartz-%{version}.tar.gz
# the packages were called googlebook-* up to 0.1.2
Obsoletes:      googlebook < 0.2.0
BuildArch:      noarch

BuildRequires:  systemd-rpm-macros
BuildRequires:  selinux-policy-devel
BuildRequires:  make

Requires:       quartz-release = %{version}-%{release}
Requires:       quartz-config = %{version}-%{release}
Requires:       quartz-boot = %{version}-%{release}
Requires:       quartz-audio = %{version}-%{release}
Requires:       kernel-core
Requires:       alloyd
Recommends:     alloy-manager
# the device firmware can't be shipped from everywhere this repository is, so
# it stays optional. the installer takes it from the laptop's own stock disk
Recommends:     quartz-firmware
# the patched build, which the release package keeps fedora's from replacing
Recommends:     libfprint
Recommends:     fprintd-pam

%description
Installs everything a Fedora system needs to run well on the HP Googlebook 14:
the board's kernel, audio setup, fingerprint reader support, power saving
settings, and the Alloy control service with its thermal profiles.

The signed device firmware (DSP, GPU, Wi-Fi, video) is not included. It comes
from the quartz-firmware package where that is available, or from the laptop's
own stock system through the installer.

%package release
Summary:        Package repository and dnf settings for the Googlebook
Obsoletes:      googlebook-release < 0.2.0
Requires:       dnf5

%description release
The repository definition for the Googlebook packages, and dnf settings that
keep Fedora's own kernel and libfprint from replacing the patched ones.

%package config
Summary:        Boot, power, keyboard and fingerprint reader settings for the Googlebook
Requires:       dracut
Requires:       systemd-udev
%{?systemd_requires}
%{?selinux_requires}
Requires:       selinux-policy-targeted
Obsoletes:      googlebook-config < 0.2.0
Obsoletes:      googlebook-fprint-selinux < 0.2.0

%description config
Small settings the board needs: the initramfs must leave out the DSP loader,
cpu frequency scaling needs a module loaded by hand, suspend has to be s2idle,
unused USB controllers are allowed to power down, the key in the caps lock
position is mapped to caps lock, and an SELinux policy module lets fprintd use
the fingerprint reader's device node.

%package boot
Summary:        U-Boot boot menu and devicetree image for the Googlebook
# u-boot is gpl 2 as a whole: most files "or later", some version 2 only, and
# parts it takes from elsewhere carry their own terms (see Licenses/ in its
# tree). the update script is under this package's own licence.
License:        GPL-3.0-or-later AND GPL-2.0-only AND GPL-2.0-or-later AND BSD-2-Clause AND BSD-3-Clause AND LGPL-2.1-or-later AND Zlib AND bzip2-1.0.6 AND eCos-2.0
Requires:       util-linux
Requires:       coreutils
Requires:       diffutils
Requires:       python3
# quartz-fwcheck fetch unpacks an erofs partition with fsck.erofs
Recommends:     erofs-utils
Obsoletes:      googlebook-boot < 0.2.0

%description boot
U-Boot built for this laptop, and the board devicetree image, for the slot A
boot partitions. The firmware starts U-Boot in place of a kernel. It shows a
menu of the boot loader specification entries in /boot, with the default GRUB
has saved, and starts the chosen kernel. Installing or updating this package
does not write the partitions: run quartz-boot-update when you want that.

The source is upstream U-Boot at a pinned commit plus the patches in the
quartz-uboot repository. See boot.md.

quartz-fwcheck reads the laptop's own firmware from its flash chip: which
builds are in the two slots, which one is running, and whether they match the
build in Google's recovery image.

%package audio
Summary:        Speakers and microphones on the Googlebook
Requires:       alsa-ucm
Requires:       alsa-utils
Requires:       python3
Requires:       pipewire-utils
%{?systemd_requires}
Obsoletes:      googlebook-audio < 0.2.0
Obsoletes:      googlebook-audio-quiet < 0.2.0
Obsoletes:      googlebook-audio-loud < 0.2.0

%description audio
AudioReach topology, UCM card entry, the service that loads the factory
speaker calibration, and the speaker sense feedback service with its tools.

It carries two speaker profiles, and quartz-speaker-profile switches
between them. quiet, the default, leaves every amplifier limit in place: safe
on any unit, and noticeably quieter than the stock system. loud raises the
speakers to a level picked by ear on one laptop, about 15 dB over quiet and
still under the stock system. It lifts the kernel's amplifier limits and relies
on the sense feedback service to drop the level when a stream has no sense
data. The DSP's own speaker protection has not been seen limiting at that
level.

%prep
%autosetup

%build
mkdir selinux
cp fingerprint/quartz-fprint.te packaging/files/quartz-fprint.fc selinux/
make -C selinux -f %{_datadir}/selinux/devel/Makefile quartz-fprint.pp

%install
# release
install -Dm644 packaging/files/quartz.repo %{buildroot}%{_sysconfdir}/yum.repos.d/quartz.repo
install -Dm644 packaging/files/50-quartz.repo %{buildroot}%{_datadir}/dnf5/repos.override.d/50-quartz.repo

# config
install -Dm644 packaging/files/dracut-quartz.conf %{buildroot}%{_prefix}/lib/dracut/dracut.conf.d/50-quartz.conf
install -Dm644 packaging/files/modules-load-quartz.conf %{buildroot}%{_modulesloaddir}/quartz.conf
install -Dm644 packaging/files/sleep-quartz.conf %{buildroot}%{_prefix}/lib/systemd/sleep.conf.d/50-quartz.conf
install -Dm644 keyboard/61-quartz-keyboard.hwdb %{buildroot}%{_udevhwdbdir}/61-quartz-keyboard.hwdb
install -Dm755 power/quartz-usb-power %{buildroot}%{_libexecdir}/quartz-usb-power
install -Dm644 -t %{buildroot}%{_unitdir} power/quartz-usb-power.service power/quartz-usb-power.timer
install -Dm755 power/quartz-wait-battery %{buildroot}%{_libexecdir}/quartz-wait-battery
install -Dm644 power/upower-quartz.conf %{buildroot}%{_unitdir}/upower.service.d/50-quartz.conf
install -d %{buildroot}%{_presetdir}
echo 'enable quartz-usb-power.timer' > %{buildroot}%{_presetdir}/80-quartz-config.preset

# boot
install -Dm644 -t %{buildroot}%{_datadir}/quartz-boot boot/boot.img boot/init_boot.img boot/vendor_boot.img boot/dtbo.img
install -Dm755 packaging/files/quartz-boot-update %{buildroot}%{_sbindir}/quartz-boot-update
install -Dm755 firmware/quartz-fwcheck %{buildroot}%{_sbindir}/quartz-fwcheck

# audio
install -Dm644 audio/X1E80100-Google-Quartz-tplg.bin %{buildroot}%{_prefix}/lib/firmware/updates/qcom/x1e80100/X1E80100-Google-Quartz-tplg.bin
install -Dm644 audio/ucm2/X1E80100-Google-Quartz.conf %{buildroot}%{_datadir}/alsa/ucm2/conf.d/x1e80100/X1E80100-Google-Quartz.conf
install -Dm755 -t %{buildroot}%{_libexecdir} audio/quartz-speaker-cal audio/vi-feedback/quartz-vi-feedback audio/vi-feedback/quartz-vi-recover
install -Dm755 audio/vi-feedback/quartz-spkr-status %{buildroot}%{_bindir}/quartz-spkr-status
install -Dm644 -t %{buildroot}%{_unitdir} audio/quartz-speaker-cal.service audio/vi-feedback/quartz-vi-feedback.service
install -Dm644 audio/vi-feedback/quartz-vi-recover.service %{buildroot}%{_userunitdir}/quartz-vi-recover.service
install -Dm644 audio/90-quartz-speaker-cal.rules %{buildroot}%{_udevrulesdir}/90-quartz-speaker-cal.rules
echo 'enable quartz-vi-feedback.service' > %{buildroot}%{_presetdir}/80-quartz-audio.preset
install -d %{buildroot}%{_userpresetdir}
echo 'enable quartz-vi-recover.service' > %{buildroot}%{_userpresetdir}/80-quartz-audio.preset

# both speaker profiles are installed. quartz-speaker-profile links the
# chosen one into place
install -Dm644 audio/ucm2/Google-Quartz-HiFi.conf %{buildroot}%{_datadir}/quartz-audio/quiet/Google-Quartz-HiFi.conf
install -Dm644 -t %{buildroot}%{_datadir}/quartz-audio/loud audio/loud/Google-Quartz-HiFi.conf audio/loud/quartz-speaker-loud.conf audio/loud/quartz-vi-feedback.conf
install -Dm755 audio/quartz-speaker-profile %{buildroot}%{_sbindir}/quartz-speaker-profile
install -d %{buildroot}%{_sysconfdir}
touch %{buildroot}%{_sysconfdir}/quartz-speaker-profile

# fingerprint reader policy, part of config
install -Dm644 selinux/quartz-fprint.pp %{buildroot}%{_datadir}/selinux/packages/targeted/quartz-fprint.pp

%pre config
%selinux_relabel_pre -s targeted

%post config
%systemd_post quartz-usb-power.timer
%udev_hwdb_update
# the module had another name up to 0.1.2, and both can't define the reader's type
semodule -s targeted -X 200 -r googlebook-fprint > /dev/null 2>&1 || :
%selinux_modules_install -s targeted %{_datadir}/selinux/packages/targeted/quartz-fprint.pp
# the dracut setting only matters for initramfs images made from now on, and
# every kernel install makes its own

%preun config
%systemd_preun quartz-usb-power.timer

%postun config
%systemd_postun quartz-usb-power.timer
%udev_hwdb_update
if [ $1 -eq 0 ]; then
    %selinux_modules_uninstall -s targeted quartz-fprint
fi

%posttrans config
%selinux_relabel_post -s targeted

%post boot
# backups of the boot partitions made under the package's old name
if [ -d %{_sharedstatedir}/googlebook-boot ] && [ ! -e %{_sharedstatedir}/quartz-boot ]; then
    mv %{_sharedstatedir}/googlebook-boot %{_sharedstatedir}/quartz-boot
fi
echo "quartz-boot: images are in %{_datadir}/quartz-boot. 'quartz-boot-update' shows whether the boot partitions match them." >&2 || :

%post audio
%systemd_post quartz-vi-feedback.service
%systemd_user_post quartz-vi-recover.service
# a system that had the loud profile's package keeps the loud profile
if [ ! -s %{_sysconfdir}/quartz-speaker-profile ]; then
    case "$(readlink %{_datadir}/alsa/ucm2/Qualcomm/x1e80100/Google-Quartz-HiFi.conf 2> /dev/null)" in
    */loud/*) echo loud ;;
    *) echo quiet ;;
    esac > %{_sysconfdir}/quartz-speaker-profile
fi

# after the old profile packages are gone, since they take their links with them
%posttrans audio
%{_sbindir}/quartz-speaker-profile apply || :
# the service reads its levels file once, at start
systemctl try-restart quartz-vi-feedback.service > /dev/null 2>&1 || :

# the old package stops and disables its feedback service on the way out. the
# loud profile depends on that service to drop the level, so start the new one
%triggerpostun audio -- googlebook-audio
systemctl start quartz-vi-feedback.service > /dev/null 2>&1 || :

%preun audio
%systemd_preun quartz-vi-feedback.service
%systemd_user_preun quartz-vi-recover.service
if [ $1 -eq 0 ]; then
    rm -f %{_datadir}/alsa/ucm2/Qualcomm/x1e80100/Google-Quartz-HiFi.conf %{_sysconfdir}/modprobe.d/quartz-speaker-loud.conf
    [ -L %{_sysconfdir}/quartz-vi-feedback.conf ] && rm -f %{_sysconfdir}/quartz-vi-feedback.conf || :
fi

%postun audio
%systemd_postun_with_restart quartz-vi-feedback.service

%files
%license LICENSE NOTICE LICENSES
%doc docs/README.md docs/install.md docs/status.md docs/CREDITS.md docs/thermal.md

%files release
%config(noreplace) %{_sysconfdir}/yum.repos.d/quartz.repo
%{_datadir}/dnf5/repos.override.d/50-quartz.repo

%files config
%{_prefix}/lib/dracut/dracut.conf.d/50-quartz.conf
%{_modulesloaddir}/quartz.conf
%{_prefix}/lib/systemd/sleep.conf.d/50-quartz.conf
%{_udevhwdbdir}/61-quartz-keyboard.hwdb
%{_libexecdir}/quartz-usb-power
%{_unitdir}/quartz-usb-power.service
%{_unitdir}/quartz-usb-power.timer
%{_libexecdir}/quartz-wait-battery
%{_unitdir}/upower.service.d/
%{_presetdir}/80-quartz-config.preset
%{_datadir}/selinux/packages/targeted/quartz-fprint.pp

%files boot
%license boot/gpl-2.0.txt
%doc docs/boot.md docs/rescue-loader.md
%{_datadir}/quartz-boot/
%{_sbindir}/quartz-boot-update
%{_sbindir}/quartz-fwcheck

%files audio
%doc docs/audio.md
%{_prefix}/lib/firmware/updates/qcom/x1e80100/X1E80100-Google-Quartz-tplg.bin
%{_datadir}/alsa/ucm2/conf.d/x1e80100/X1E80100-Google-Quartz.conf
%{_libexecdir}/quartz-speaker-cal
%{_libexecdir}/quartz-vi-feedback
%{_libexecdir}/quartz-vi-recover
%{_bindir}/quartz-spkr-status
%{_unitdir}/quartz-speaker-cal.service
%{_unitdir}/quartz-vi-feedback.service
%{_userunitdir}/quartz-vi-recover.service
%{_udevrulesdir}/90-quartz-speaker-cal.rules
%{_presetdir}/80-quartz-audio.preset
%{_userpresetdir}/80-quartz-audio.preset
%{_datadir}/quartz-audio/
%{_sbindir}/quartz-speaker-profile
%ghost %config(noreplace) %{_sysconfdir}/quartz-speaker-profile

%changelog
* Thu Dec 31 2026 Quartz packagers - 0.2.2-1
- quartz-boot: quartz-fwcheck shows which firmware builds are on the flash
  chip, fetches google's bundle and compares. it only reads
- quartz-release: keep fedora's kernel and libfprint out of updates-testing too

* Thu Dec 31 2026 Quartz packagers - 0.2.1-1
- ships its licence and notice
- quartz-audio: the feedback service is restarted once its levels file is in
  place after an upgrade

* Thu Dec 31 2026 Quartz packagers - 0.2.0-1
- everything is named quartz, after the board: packages, commands, units and
  paths. the googlebook-* packages are replaced on upgrade
- quartz-audio carries both speaker profiles, switched with
  quartz-speaker-profile. a system that had the loud profile's package stays
  on the loud profile
- quartz-config carries the fingerprint reader's selinux policy
- the thermal daemon moved into the alloyd package
- quartz-boot: the boot loader is u-boot with a menu of the boot loader
  specification entries
