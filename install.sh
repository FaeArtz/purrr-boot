#!/usr/bin/env bash
# Installs purrr-boot.
#   sudo ./install.sh refind [path-to-refind-dir]
#   sudo ./install.sh plymouth
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"

install_refind() {
    local REFIND="${1:-}"
    if [[ -z "$REFIND" ]]; then
        for c in /boot/EFI/refind /boot/efi/EFI/refind /efi/EFI/refind; do
            if [[ -f "$c/refind.conf" ]]; then REFIND="$c"; break; fi
        done
    fi
    if [[ -z "$REFIND" || ! -f "$REFIND/refind.conf" ]]; then
        echo "could not find rEFInd, pass its directory: sudo ./install.sh refind /boot/EFI/refind" >&2
        exit 1
    fi
    local DST="$REFIND/themes/purrr-boot"
    rm -rf "$DST"
    mkdir -p "$DST"
    cp -r "$SRC/refind/." "$DST/"
    cp "$SRC/LICENSE" "$SRC/src/fonts/OFL-Nunito.txt" "$DST/"

    # only one theme can be active, comment out other theme includes
    if grep -qE '^\s*include\s+themes/' "$REFIND/refind.conf"; then
        sed -i -E '/themes\/purrr-boot\//! s|^(\s*include\s+themes/)|# \1|' "$REFIND/refind.conf"
    fi
    if grep -qE '^\s*include\s+themes/purrr-boot/theme.conf' "$REFIND/refind.conf"; then
        echo "refind.conf already includes purrr-boot"
    else
        printf '\ninclude themes/purrr-boot/theme.conf\n' >> "$REFIND/refind.conf"
        echo "added 'include themes/purrr-boot/theme.conf' to $REFIND/refind.conf"
    fi
    echo "installed to $DST"
}

install_plymouth() {
    local DST=/usr/share/plymouth/themes/purrr-boot
    if [[ ! -d /usr/share/plymouth/themes ]]; then
        echo "plymouth doesn't seem to be installed (no /usr/share/plymouth/themes)" >&2
        exit 1
    fi
    rm -rf "$DST"
    mkdir -p "$DST"
    cp "$SRC"/plymouth/* "$DST/"
    echo "installed to $DST"
    if command -v plymouth-set-default-theme >/dev/null; then
        plymouth-set-default-theme purrr-boot
        echo "set purrr-boot as the default plymouth theme"
    fi
    cat <<'NOTE'

to actually see it during boot you still need (once):
  - 'plymouth' in the HOOKS of /etc/mkinitcpio.conf, after 'udev' (or 'systemd')
  - 'quiet splash' on your kernel command line
  - then rebuild the initramfs: mkinitcpio -P
NOTE
}

case "${1:-}" in
    refind)   shift; install_refind "$@" ;;
    plymouth) install_plymouth ;;
    *) echo "usage: sudo ./install.sh refind [refind-dir] | plymouth" >&2; exit 1 ;;
esac
