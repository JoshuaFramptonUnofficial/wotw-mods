#!/bin/sh
# Redline installer for Linux.   Run it with:
#   curl -fsSL https://wotwmods.download/install.sh | sh
#
# What it does, in order:
#   1. Reads /etc/os-release and picks the package for your distro.
#   2. Downloads Redline from its GitHub release and checks the file against the
#      SHA-256 published on wotwmods.download (a second source, so a swapped file is caught).
#   3. Installs it. Only the package routes need administrator rights, and it asks first.
# It never edits Steam, never starts the game and never runs anything it downloaded.
# Source: https://github.com/JoshuaFramptonUnofficial/redline (this file is on the site, wotwmods.download/install.sh)

set -eu

SITE="https://wotwmods.download"
APPIMAGE_DIR="${HOME}/.local/bin"
APPIMAGE_NAME="Redline.AppImage"

say() { printf '%s\n' "$*"; }
die() { printf 'Redline installer: %s\n' "$*" >&2; exit 1; }

have() { command -v "$1" >/dev/null 2>&1; }

fetch() { # fetch <url> [output file]; prints to stdout without a file
    if have curl; then
        if [ "$#" -ge 2 ]; then curl -fsSL "$1" -o "$2"; else curl -fsSL "$1"; fi
    elif have wget; then
        if [ "$#" -ge 2 ]; then wget -q "$1" -O "$2"; else wget -qO- "$1"; fi
    else
        die "I need curl or wget to download Redline. Install one and run this again."
    fi
}

sha256_of() {
    if have sha256sum; then sha256sum "$1" | cut -d ' ' -f 1
    elif have shasum; then shasum -a 256 "$1" | cut -d ' ' -f 1
    else die "I need sha256sum to check the download. Install coreutils and run this again."
    fi
}

# Ask a yes/no question on the terminal even when the script itself comes down a pipe.
confirm() {
    if [ -r /dev/tty ]; then
        printf '%s [y/N] ' "$1" > /dev/tty
        read -r answer < /dev/tty || answer=""
        case "$answer" in y|Y|yes|YES) return 0 ;; esac
        return 1
    fi
    die "I can't ask for permission without a terminal. Download the file from ${SITE}/download/ and install it by hand."
}

[ "$(uname -s)" = "Linux" ] || die "This installer is for Linux. Get Redline for your system at ${SITE}/download/."
[ "$(uname -m)" = "x86_64" ] || die "Redline is only built for 64-bit x86 Linux so far (this machine is $(uname -m))."

ID=""
ID_LIKE=""
if [ -r /etc/os-release ]; then
    # shellcheck disable=SC1091
    . /etc/os-release
fi
family=" ${ID:-} ${ID_LIKE:-} "

say "Looking up the latest Redline..."
manifest="$(fetch "${SITE}/install/latest.txt")" || die "Couldn't reach ${SITE}. Check your connection and try again."
version="$(printf '%s\n' "$manifest" | awk '$1 == "version" { print $2; exit }')"
[ -n "$version" ] || die "The download list on ${SITE} is empty. Try again later."

# lookup <kind> <field>: field 1 is the SHA-256, field 2 the address.
lookup() { printf '%s\n' "$manifest" | awk -v k="$1" -v f="$2" '$1 == k { print $(f + 1); exit }'; }

# Pick the route. Arch and CachyOS use the AUR package, Debian and Ubuntu the deb, Fedora the rpm,
# everything else (openSUSE included) the AppImage, which runs anywhere.
kind="appimage"
case "$family" in
    *" arch "*|*" cachyos "*|*" manjaro "*|*" endeavouros "*)
        if have paru || have yay; then kind="aur"; fi ;;
    *" debian "*|*" ubuntu "*)
        if have apt-get; then kind="deb"; fi ;;
    *" fedora "*|*" rhel "*)
        if have dnf; then kind="rpm"; fi ;;
esac

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT INT TERM

if [ "$kind" = "aur" ]; then
    helper="paru"
    have paru || helper="yay"
    say "This is an Arch-style system. I'll install the AUR package with ${helper}."
    say "Read what it builds first if you like: https://aur.archlinux.org/packages/redline-launcher-bin"
    confirm "Run '${helper} -S --needed redline-launcher-bin' now?" || die "Cancelled. Nothing was installed."
    "$helper" -S --needed redline-launcher-bin
    say "Redline is installed. Open it from your applications menu."
    exit 0
fi

url="$(lookup "$kind" 2)"
want="$(lookup "$kind" 1)"
[ -n "$url" ] && [ -n "$want" ] || die "There's no ${kind} download listed yet. Pick a file at ${SITE}/download/."
case "$url" in
    https://github.com/JoshuaFramptonUnofficial/redline/releases/download/*) ;;
    *) die "The download address isn't Redline's GitHub release, so I stopped." ;;
esac

file="${tmp}/$(basename "$url")"
say "Downloading Redline ${version} (${kind})..."
fetch "$url" "$file" || die "The download failed."
got="$(sha256_of "$file")"
[ "$got" = "$want" ] || die "The file doesn't match the SHA-256 on ${SITE}, so it was not installed."
say "Checked the file: SHA-256 matches."

case "$kind" in
    deb)
        say "Installing needs administrator rights (sudo apt-get install)."
        confirm "Install Redline ${version} now?" || die "Cancelled. Nothing was installed."
        sudo apt-get install "$file"
        ;;
    rpm)
        say "Installing needs administrator rights (sudo dnf install)."
        confirm "Install Redline ${version} now?" || die "Cancelled. Nothing was installed."
        sudo dnf install "$file"
        ;;
    appimage)
        mkdir -p "$APPIMAGE_DIR" "${HOME}/.local/share/applications"
        mv "$file" "${APPIMAGE_DIR}/${APPIMAGE_NAME}"
        chmod +x "${APPIMAGE_DIR}/${APPIMAGE_NAME}"
        cat > "${HOME}/.local/share/applications/redline.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Redline
Comment=Mod launcher for The War of the Worlds: Red Horizon
Exec=${APPIMAGE_DIR}/${APPIMAGE_NAME} %U
Terminal=false
Categories=Game;
MimeType=x-scheme-handler/wotwmods;
DESKTOP
        if have update-desktop-database; then
            update-desktop-database "${HOME}/.local/share/applications" >/dev/null 2>&1 || true
        fi
        say "Put Redline in ${APPIMAGE_DIR}/${APPIMAGE_NAME} and added it to your applications menu."
        say "If it won't start, your system may need the libfuse2 package for AppImages."
        ;;
esac

say "Redline ${version} is installed. Open it from your applications menu."
