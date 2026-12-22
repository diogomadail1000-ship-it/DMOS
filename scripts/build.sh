#!/bin/bash
# Builds the DMOS ISO. Runs as root inside the "dmos-builder" WSL instance.
#   build.sh chroot   only install the system (useful for theme development)
#   build.sh iso      full build; the ISO and the source archive are copied to <project>/dist
#                     (then scripts/release.sh <version> gathers them for publishing)
#   build.sh clean    drops the chroot and binary trees but keeps the package cache
set -euo pipefail

SRC="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${DMOS_WORK:-/root/dmos-build}"
CACHE="${DMOS_CACHE:-/root/dmos-cache}"
ACTION="${1:-iso}"

# The program that runs DMOS IA's model on the computer. Debian has no package of it.
LLAMA_REPO=https://github.com/ggml-org/llama.cpp
LLAMA_TAG=v1.2.0
LLAMA_COMMIT=7b923e60af99239b876f33c192b736623ab573cf
# For any 64-bit PC: the fastest code that the processor it runs on can use is chosen when it
# starts. Only the server, with no web page and no HTTPS. Its downloader is still compiled in
# (plain HTTP): the app always starts the server with --offline, in which it asks the network
# for nothing.
LLAMA_OPTIONS=(-DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_RPATH='$ORIGIN' -DCMAKE_BUILD_WITH_INSTALL_RPATH=ON
    -DBUILD_SHARED_LIBS=ON -DGGML_BACKEND_DL=ON -DGGML_CPU_ALL_VARIANTS=ON -DGGML_NATIVE=OFF
    -DGGML_CCACHE=OFF -DGGML_OPENMP=ON -DGGML_RPC=OFF -DGGML_VULKAN=OFF
    -DLLAMA_BUILD_IS_DEV=OFF -DLLAMA_BUILD_TESTS=OFF
    -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_TOOLS=ON -DLLAMA_BUILD_SERVER=ON -DLLAMA_BUILD_APP=OFF
    -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_CONNECT=OFF -DLLAMA_OPENSSL=OFF
    -DLLAMA_SUBPROCESS=OFF)

# Puts in the image what DMOS IA needs to answer without the internet: llama.cpp, built here
# from that commit, and the model named in model.json, fetched and checked by its hash. Neither
# is in the repository; both are kept in $CACHE, so only the first build pays for them.
#
# The model goes on the ISO as a file of its own (/dmos-ia), not inside the compressed system:
# no file on the ISO passes 4 GB, the demonstration session keeps it in memory once instead of
# twice, and the installer copies it to /usr/share/dmos-ia/model (see the Calamares hook).
local_ai() {
    # What was built is kept under the commit and the options it was built with: change either
    # and it is built again.
    local options built about="$INCLUDES/usr/share/dmos-ia/model/model.json"
    options="$(printf '%s\n' "${LLAMA_OPTIONS[@]}" | sha256sum | cut -c1-12)"
    built="$CACHE/llama-$LLAMA_COMMIT-$options"
    local medium="$WORK/config/includes.binary/dmos-ia"
    if [ ! -x "$built/bin/llama-server" ]; then
        rm -rf "$CACHE/llama-src" "$CACHE/llama-build" "$built" "$built.part"
        mkdir -p "$CACHE"
        git clone --quiet --depth 1 --branch "$LLAMA_TAG" "$LLAMA_REPO" "$CACHE/llama-src"
        if [ "$(git -C "$CACHE/llama-src" rev-parse HEAD)" != "$LLAMA_COMMIT" ]; then
            echo "llama.cpp $LLAMA_TAG is no longer commit $LLAMA_COMMIT: not building it." >&2
            exit 1
        fi
        cmake -S "$CACHE/llama-src" -B "$CACHE/llama-build" -G Ninja "${LLAMA_OPTIONS[@]}" > "$CACHE/llama-build.log"
        cmake --build "$CACHE/llama-build" --target llama-server -j "$(nproc)" >> "$CACHE/llama-build.log"
        mkdir -p "$built.part/bin" "$built.part/licences"
        cp -a "$CACHE/llama-build/bin/llama-server" "$CACHE/llama-build/bin/"*.so* "$built.part/bin/"
        cp "$CACHE/llama-src/LICENSE" "$CACHE/llama-src/AUTHORS" "$CACHE/llama-src/licenses/"* "$built.part/licences/"
        cp "$CACHE/llama-src/vendor/cpp-httplib/LICENSE" "$built.part/licences/LICENSE-cpp-httplib"
        cp "$CACHE/llama-src/vendor/wuffs/LICENSE" "$built.part/licences/LICENSE-wuffs"
        mv "$built.part" "$built"
        rm -rf "$CACHE/llama-build"
    fi
    mkdir -p "$INCLUDES/usr/lib/dmos-ia/llama" "$INCLUDES/usr/share/doc/dmos-ia/llama.cpp"
    cp -a "$built/bin/." "$INCLUDES/usr/lib/dmos-ia/llama/"
    cp "$built/licences/"* "$INCLUDES/usr/share/doc/dmos-ia/llama.cpp/"
    chmod 644 "$INCLUDES"/usr/share/doc/dmos-ia/llama.cpp/*

    local file hash url
    read -r file hash url < <(python3 -I -c 'import json, sys; about = json.load(open(sys.argv[1])); print(about["file"], about["sha256"], about["source"])' "$about")
    python3 -I "$SRC/scripts/fetch.py" "$url" "$hash" "$CACHE/models/$hash/$file"
    chmod 644 "$CACHE/models/$hash/$file"
    # The program that was built and the model that was fetched, together, asked one thing: a
    # build whose local AI does not answer stops here.
    python3 -I "$SRC/scripts/check_local_ai.py" "$built/bin/llama-server" "$CACHE/models/$hash/$file" "$about"
    rm -rf "$medium"
    mkdir -p "$medium"
    # A second name for the same file, where the two folders are on one disk: nothing is copied.
    ln "$CACHE/models/$hash/$file" "$medium/$file" 2>/dev/null || cp "$CACHE/models/$hash/$file" "$medium/$file"
    chmod 755 "$medium"
}

sync_tree() {
    mkdir -p "$WORK/config"
    touch "$WORK/.synced"  # what is saved in the project after this moment is not in this build
    rsync -a --delete "$SRC/live/auto/" "$WORK/auto/"
    chmod +x "$WORK"/auto/*
    for dir in package-lists hooks bootloaders includes.chroot_after_packages includes.binary; do
        if [ -d "$SRC/live/config/$dir" ]; then
            # Python's compiled files, left in the project by a test, are not part of the system.
            rsync -a --delete --exclude=__pycache__ --delete-excluded "$SRC/live/config/$dir/" "$WORK/config/$dir/"
        fi
    done
    # Files coming from a Windows folder have meaningless modes: set them explicitly.
    find "$WORK/config/hooks" -type f -exec chmod 755 {} + 2>/dev/null || true
    INCLUDES="$WORK/config/includes.chroot_after_packages"
    find "$INCLUDES" -type d -exec chmod 755 {} +
    find "$INCLUDES" -type f -exec chmod 644 {} +
    chmod 755 "$INCLUDES"/usr/bin/* "$INCLUDES"/usr/lib/live/config/* "$INCLUDES"/usr/lib/dmos-ia/llama-run
    local_ai
    if [ -x "$SRC/art/gen_assets.sh" ] || [ -f "$SRC/art/gen_assets.sh" ]; then
        bash "$SRC/art/gen_assets.sh" "$WORK"
    fi
    (cd "$WORK" && lb config)
}

case "$ACTION" in
    chroot)
        sync_tree
        cd "$WORK"
        lb bootstrap
        lb chroot
        ;;
    iso)
        # live-build skips every stage it has done before. On a tree that was already built,
        # nothing changed since would reach the image, and the old ISO would be copied again.
        # The same goes for a build that stopped half way through the system: its hooks would
        # run a second time over what they already changed.
        if ls "$WORK"/.build/chroot_* > /dev/null 2>&1 || [ -e "$WORK/.build/binary_iso" ]; then
            (cd "$WORK" && lb clean)
        fi
        sync_tree
        cd "$WORK"
        lb build
        # A file saved while the build ran may or may not be in the ISO: such an ISO is not
        # copied anywhere, so that what is published is always what the project says.
        changed="$(find "$SRC/live" "$SRC/art" -type f -newer "$WORK/.synced" ! -path '*/__pycache__/*' -print -quit)"
        if [ -n "$changed" ]; then
            echo "O projeto mudou durante a construção (por exemplo $changed): esta ISO não o tem. Construa de novo." >&2
            exit 1
        fi
        mkdir -p "$SRC/dist"
        cp -v "$WORK"/dmos-*.iso "$SRC/dist/"
        # Code-source of every package in the ISO (lb config --source true). Keep it with the ISO, to
        # publish next to it or hand to whoever asks: the GPL asks that whoever distributes the
        # binaries also offers the matching sources.
        shopt -s nullglob
        sources=("$WORK"/dmos-*source*)
        if [ ${#sources[@]} -gt 0 ]; then
            cp -v "${sources[@]}" "$SRC/dist/"
        else
            echo "Aviso: não encontrei o arquivo de código-fonte em $WORK." >&2
        fi
        (cd "$SRC/dist" && sha256sum dmos-* > SHA256SUMS)
        ;;
    clean)
        cd "$WORK"
        lb clean
        ;;
    *)
        echo "usage: $0 {chroot|iso|clean}" >&2
        exit 2
        ;;
esac
