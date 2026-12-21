#!/bin/sh
# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
#
# Builds the .deb and .rpm of the app from the folder PyInstaller makes with WZ_ONEDIR=1 (the one the AppImage is packed from).
# Run it from the root of the repository, on Ubuntu 22.04 (an old glibc, so that the packages run on many distributions),
# with fpm and rpm installed:
#
#   sh tools/packaging/linux-packages.sh VERSION [FOLDER] [OUTPUT]
#
# VERSION   the version of the release, such as 0.2.0 (a "-" becomes "~", so that a pre-release sorts before the release)
# FOLDER    what PyInstaller built (default: build/dist/wildintel-zooniverse)
# OUTPUT    where the packages are written (default: dist)
set -eu

VERSION="${1:?usage: linux-packages.sh VERSION [FOLDER] [OUTPUT]}"
FOLDER="${2:-build/dist/wildintel-zooniverse}"
OUTPUT="${3:-dist}"
NAME=wildintel-zooniverse
ICON=docs/img/WildINTEL_onlyCircle_25.png

[ -x "$FOLDER/$NAME" ] || { echo "$FOLDER/$NAME is not there: build with WZ_ONEDIR=1 first." >&2; exit 1; }

STAGING="$(mktemp -d)"
trap 'rm -rf "$STAGING"' EXIT
mkdir -p "$STAGING/usr/bin" "$STAGING/usr/share/applications" "$STAGING/usr/share/pixmaps" "$OUTPUT"

# With no arguments the program is the web app; with any, the command line (wildintel-zooniverse import --help).
printf '#!/bin/sh\nexec /opt/%s/%s "$@"\n' "$NAME" "$NAME" > "$STAGING/usr/bin/$NAME"
chmod 755 "$STAGING/usr/bin/$NAME"
printf '[Desktop Entry]\nType=Application\nName=WildINTEL Zooniverse\nComment=Upload images to Zooniverse and bring back its classifications\nExec=%s\nIcon=%s\nTerminal=true\nCategories=Science;\n' "$NAME" "$NAME" \
    > "$STAGING/usr/share/applications/$NAME.desktop"
cp "$ICON" "$STAGING/usr/share/pixmaps/$NAME.png"

V="$(printf '%s' "$VERSION" | tr '-' '~')"
for FORMAT in rpm deb; do
    if [ "$FORMAT" = rpm ]; then ARCH=x86_64; else ARCH=amd64; fi
    # --directories: the package owns the folders of the app, so that removing it takes them away too
    # (an rpm leaves the empty ones otherwise).
    fpm -s dir -t "$FORMAT" \
        -n "$NAME" -v "$V" \
        --description "WildINTEL Zooniverse: uploads images to Zooniverse and brings back its classifications" \
        --url "https://wildintel.eu/" --vendor WildINTEL \
        --license GPL-3.0-or-later --architecture "$ARCH" \
        --directories "/opt/$NAME" \
        --package "$OUTPUT/" \
        "$FOLDER/=/opt/$NAME/" \
        "$STAGING/usr/bin/$NAME=/usr/bin/$NAME" \
        "$STAGING/usr/share/applications/$NAME.desktop=/usr/share/applications/$NAME.desktop" \
        "$STAGING/usr/share/pixmaps/$NAME.png=/usr/share/pixmaps/$NAME.png"
done
ls -lh "$OUTPUT"
