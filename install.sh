#!/usr/bin/env bash
# Installs purrr-boot.
#   sudo ./install.sh refind   [--palette cream|night|oled|purrr] [--size WxH] [refind-dir]
#   sudo ./install.sh plymouth [--palette cream|night|oled|purrr] [--size WxH]
#
# If python3 with pillow is around, the theme gets drawn fresh for your screen
# size and hostname. Otherwise the ready made 2560x1440 version from build/ is
# used, which rEFInd and Plymouth scale to fit.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"

PART="${1:-}"; shift || true
PALETTE=cream
SIZE=""
REFIND=""
while [[ $# -gt 0 ]]; do
    case "$1" in
        --palette|--size)
            if [[ $# -lt 2 || "$2" == -* ]]; then echo "$1 needs a value" >&2; exit 1; fi
            if [[ "$1" == --palette ]]; then PALETTE="$2"; else SIZE="$2"; fi
            shift 2 ;;
        -*)        echo "unknown option '$1' (have: --palette, --size)" >&2; exit 1 ;;
        *)         REFIND="$1"; shift ;;
    esac
done
if [[ ! -f "$SRC/palettes/$PALETTE.json" ]]; then
    echo "unknown palette '$PALETTE', have: $(cd "$SRC/palettes" && ls | sed 's/\.json//' | xargs)" >&2
    exit 1
fi

detect_size() {
    # the preferred mode of the first connected screen, e.g. 1920x1080
    local c
    for c in /sys/class/drm/card*-*; do
        if [[ "$(cat "$c/status" 2>/dev/null)" == connected ]]; then
            head -1 "$c/modes" 2>/dev/null && return
        fi
    done
}

# fills $THEME with a folder that has refind/ and plymouth/ in it
pick_theme() {
    local size="${SIZE:-$(detect_size)}"
    local host
    host="$(cat /etc/hostname 2>/dev/null || hostname)"
    if [[ -n "$size" ]] && command -v python3 >/dev/null && python3 -c "import PIL" 2>/dev/null; then
        TMP="$(mktemp -d)"
        trap 'rm -rf "$TMP"' EXIT
        if python3 "$SRC/src/gen.py" "${size%x*}" "${size#*x}" --palette "$PALETTE" \
                --hostname "$host" --out "$TMP" >/dev/null; then
            echo "drew the theme for ${size}, palette $PALETTE, hostname $host"
            THEME="$TMP"
            return
        fi
        echo "drawing failed, using the ready made version instead" >&2
    fi
    THEME="$SRC/build/$PALETTE"
    echo "using the ready made $PALETTE version (2560x1440, gets scaled)"
}

install_refind() {
    if [[ -z "$REFIND" ]]; then
        for c in /boot/EFI/refind /boot/efi/EFI/refind /efi/EFI/refind; do
            if [[ -f "$c/refind.conf" ]]; then REFIND="$c"; break; fi
        done
    fi
    if [[ -z "$REFIND" || ! -f "$REFIND/refind.conf" ]]; then
        echo "could not find rEFInd, pass its directory: sudo ./install.sh refind /boot/EFI/refind" >&2
        exit 1
    fi
    pick_theme
    local DST="$REFIND/themes/purrr-boot"
    rm -rf "$DST"
    mkdir -p "$DST"
    cp -r "$THEME/refind/." "$DST/"
    cp "$SRC/LICENSE" "$SRC/src/fonts/OFL-Nunito.txt" "$DST/"

    # only one theme can be active, comment out other theme includes
    sed -i -E '/themes\/purrr-boot\//! s|^(\s*include\s+themes/)|# \1|' "$REFIND/refind.conf"
    if grep -qE '^\s*include\s+themes/purrr-boot/theme.conf' "$REFIND/refind.conf"; then
        echo "refind.conf already includes purrr-boot"
    elif grep -qE '^\s*#\s*include\s+themes/purrr-boot/theme.conf' "$REFIND/refind.conf"; then
        # commented out by another theme's installer: switch it back on
        sed -i -E 's|^\s*#\s*(include\s+themes/purrr-boot/theme.conf)|\1|' "$REFIND/refind.conf"
        echo "re-enabled 'include themes/purrr-boot/theme.conf' in $REFIND/refind.conf"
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
    pick_theme
    rm -rf "$DST"
    mkdir -p "$DST"
    cp "$THEME"/plymouth/* "$DST/"
    echo "installed to $DST"
    if command -v plymouth-set-default-theme >/dev/null; then
        if plymouth-set-default-theme purrr-boot; then
            echo "set purrr-boot as the default plymouth theme"
        else
            # purrr-boot is a script theme; some distros ship that plugin separately
            echo "could not make purrr-boot the default. it needs plymouth's script plugin," >&2
            echo "on Fedora: dnf install plymouth-plugin-script, then run this again" >&2
            exit 1
        fi
    elif command -v update-alternatives >/dev/null; then
        # Ubuntu and friends have no plymouth-set-default-theme, the default is an alternative there
        update-alternatives --quiet --install /usr/share/plymouth/themes/default.plymouth \
            default.plymouth "$DST/purrr-boot.plymouth" 100
        update-alternatives --quiet --set default.plymouth "$DST/purrr-boot.plymouth"
        echo "set purrr-boot as the default plymouth theme"
    else
        echo "could not set the default theme, set $DST/purrr-boot.plymouth as default with your distro's tool" >&2
    fi
    echo
    echo "plymouth runs from the initramfs, so it only shows the new theme after a rebuild."
    echo "to see it during boot:"
    if command -v mkinitcpio >/dev/null; then
        echo "  - 'plymouth' in the HOOKS of /etc/mkinitcpio.conf, after 'udev' (or 'systemd')"
        echo "  - 'quiet splash' on your kernel command line"
        echo "  - then rebuild the initramfs (again after every install or update): mkinitcpio -P"
    elif command -v update-initramfs >/dev/null; then
        echo "  - 'quiet splash' on your kernel command line"
        echo "  - then rebuild the initramfs (again after every install or update): update-initramfs -u"
    elif command -v dracut >/dev/null; then
        echo "  - 'rhgb quiet' (Fedora) or 'quiet splash' on your kernel command line"
        echo "  - then rebuild the initramfs (again after every install or update): dracut -f"
    else
        echo "  - plymouth in your initramfs and 'quiet splash' on your kernel command line"
        echo "  - then rebuild the initramfs with your distro's tool (again after every install or update)"
    fi
}

case "$PART" in
    refind)   install_refind ;;
    plymouth) install_plymouth ;;
    *) echo "usage: sudo ./install.sh refind|plymouth [--palette cream|night|oled|purrr] [--size WxH] [refind-dir]" >&2; exit 1 ;;
esac
