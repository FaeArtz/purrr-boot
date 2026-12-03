#!/usr/bin/env bash
# Builds a .deb (Debian, Ubuntu, Mint, Pop!_OS) and a .rpm (Fedora, openSUSE) of purrr-boot.
# The package puts the whole theme (generator, palettes, ready made builds) into
# /usr/share/purrr-boot and touches nothing else. Users then run, once:
#   sudo /usr/share/purrr-boot/install.sh refind   --palette purrr
#   sudo /usr/share/purrr-boot/install.sh plymouth --palette purrr
#
# Usage: packaging/build-packages.sh <version> [outdir]      e.g. packaging/build-packages.sh v1.0 dist
# THEME_SRC: where the theme files are (default: this repo); the release action checks the tag
# out into its own folder. Needs dpkg-deb and rpmbuild (the action installs them).
set -euo pipefail

VERSION=${1:?usage: build-packages.sh <version> [outdir]}
VERSION=${VERSION#v}
ROOT=$(cd "${THEME_SRC:-$(dirname "$0")/..}" && pwd)
OUT=$(mkdir -p "${2:-dist}" && cd "${2:-dist}" && pwd)
NAME=purrr-boot
SUMMARY="Minimal cat theme for rEFInd and Plymouth"
URL=https://github.com/FaeArtz/purrr-boot
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

# 1. staging tree: everything install.sh needs next to it
stage=$WORK/stage
dst=$stage/usr/share/$NAME
mkdir -p "$dst"
cp -a "$ROOT"/{install.sh,LICENSE,palettes,src,build} "$dst/"
find "$dst" -name __pycache__ -prune -exec rm -rf {} +
install -Dm644 -t "$stage/usr/share/doc/$NAME" "$ROOT/README.md" "$ROOT/LICENSE"

HINT='purrr-boot is in /usr/share/purrr-boot. Pick a palette (cream, night, oled, purrr) and run: sudo /usr/share/purrr-boot/install.sh refind --palette purrr   and/or   sudo /usr/share/purrr-boot/install.sh plymouth --palette purrr'
DESC=" Line drawn kitties as OS icons, a cushion for the selected entry and a cat
 napping in the corner, plus a matching Plymouth splash. Installs to
 /usr/share/purrr-boot, run the install.sh there to set it up. With pillow
 installed the theme is drawn fresh for your screen size."

# 2. .deb
deb=$WORK/deb
cp -a "$stage" "$deb"
# Debian wants the license as usr/share/doc/<package>/copyright
cp "$ROOT/LICENSE" "$deb/usr/share/doc/$NAME/copyright"
mkdir -p "$deb/DEBIAN"
cat > "$deb/DEBIAN/control" <<CTRL
Package: $NAME
Version: $VERSION
Architecture: all
Maintainer: FaeArtz <239072306+FaeArtz@users.noreply.github.com>
Recommends: python3, python3-pil
Suggests: refind, plymouth
Section: misc
Priority: optional
Homepage: $URL
Description: $SUMMARY
$DESC
CTRL
printf '#!/bin/sh\nset -e\necho "%s"\n' "$HINT" > "$deb/DEBIAN/postinst"
chmod 755 "$deb/DEBIAN/postinst"
# xz instead of the zstd default of newer dpkg, so Debian 11 and other older dpkg can read it
dpkg-deb -Zxz --root-owner-group --build "$deb" "$OUT/${NAME}_${VERSION}_all.deb"

# 3. .rpm
top=$WORK/rpm
mkdir -p "$top"/{SPECS,BUILD,RPMS,SOURCES,SRPMS}
cat > "$top/SPECS/$NAME.spec" <<SPEC
Name:       $NAME
Version:    $VERSION
Release:    1
Summary:    $SUMMARY
License:    MIT AND OFL-1.1
URL:        $URL
BuildArch:  noarch
Recommends: python3-pillow
Suggests:   plymouth-plugin-script
# python files are only run by install.sh at install time, no bytecode needed
%global __brp_python_bytecompile %{nil}
%global __requires_exclude ^/usr/bin/python3\$

%description
$(echo "$DESC" | sed 's/^ //')

%install
cp -a $stage/. %{buildroot}/

%post
echo "$HINT"

%files
/usr/share/$NAME
%doc /usr/share/doc/$NAME
SPEC
rpmbuild --quiet --define "_topdir $top" -bb "$top/SPECS/$NAME.spec"
cp "$top"/RPMS/noarch/*.rpm "$OUT/"

ls -1 "$OUT"
