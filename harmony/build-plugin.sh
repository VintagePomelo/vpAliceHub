#!/usr/bin/env bash
set -euo pipefail

if (( $# != 6 )); then
    echo "Usage: $0 <OHOS native SDK> <arm64-v8a|x86_64> <VP dependency prefix> <cglm include dir> <WebP include dir> <output dir>" >&2
    exit 2
fi

repo=$(cd "$(dirname "$0")/.." && pwd)
sdk=$(realpath "$1")
abi=$2
sysroot=$(realpath "$3")
cglm=$(realpath "$4")
webp=$(realpath "$5")
mkdir -p "$6"
output=$(realpath "$6")
case "$abi" in
    arm64-v8a|x86_64) ;;
    *) echo "Unsupported plugin ABI $abi" >&2; exit 2 ;;
esac
for required in "$sdk/build/cmake/ohos.toolchain.cmake" "$sysroot/include/SDL2/SDL.h" "$webp/webp/decode.h" "$cglm/cglm/cglm.h"; do
    test -f "$required" || { echo "Missing $required" >&2; exit 1; }
done

sources=$output/sources
prefix=$output/deps-$abi
mkdir -p "$sources" "$prefix"
fetch() {
    local name=$1 url=$2 sha=$3
    local tarball=$sources/$name.tar.gz
    if [[ ! -f "$tarball" ]]; then
        curl --retry 3 --fail --silent --show-error --location "$url" -o "$tarball.download"
        mv "$tarball.download" "$tarball"
    fi
    printf '%s  %s\n' "$sha" "$tarball" | sha256sum --check --status
    if [[ ! -f "$sources/$name/.alicehub-source" ]]; then
        mkdir -p "$sources/$name"
        tar -xzf "$tarball" -C "$sources/$name" --strip-components=1
        touch "$sources/$name/.alicehub-source"
    fi
}
fetch ogg https://codeload.github.com/xiph/ogg/tar.gz/refs/tags/v1.3.5 \
    f6f1b04cfa4e98b70ffe775d5e302d9c6b98541f05159af6de2d6617817ed7d6
fetch opus https://codeload.github.com/xiph/opus/tar.gz/refs/tags/v1.5.2 \
    9480e329e989f70d69886ded470c7f8cfe6c0667cc4196d4837ac9e668fb7404
fetch vorbis https://codeload.github.com/xiph/vorbis/tar.gz/refs/tags/v1.3.7 \
    270c76933d0934e42c5ee0a54a36280e2d87af1de3cc3e584806357e237afd13
fetch libsndfile https://codeload.github.com/kichikuou/libsndfile/tar.gz/be82f4be73c77f1e759bda9dfe1625204441465a \
    926d146673bb6a9a9c1b600289e911e0f08cdc90bb9c6e54aef3a33c9e9bccb5
cmake -DSOURCE_DIR="$sources/libsndfile" -P "$repo/cmake/patch-libsndfile-opus.cmake"

toolchain=(-G Ninja -DCMAKE_TOOLCHAIN_FILE="$sdk/build/cmake/ohos.toolchain.cmake"
    -DOHOS_SDK_NATIVE="$sdk" -DOHOS_ARCH="$abi" -DCMAKE_BUILD_TYPE=Release
    -DCMAKE_POSITION_INDEPENDENT_CODE=ON -DCMAKE_PREFIX_PATH="$prefix"
    -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=BOTH -DCMAKE_FIND_ROOT_PATH_MODE_LIBRARY=BOTH
    -DCMAKE_FIND_ROOT_PATH_MODE_INCLUDE=BOTH -DCMAKE_FIND_ROOT_PATH_MODE_PROGRAM=NEVER)
for dep in ogg opus vorbis libsndfile; do
    options=()
    case "$dep" in
        opus) options=(-DOPUS_BUILD_PROGRAMS=OFF -DOPUS_BUILD_TESTING=OFF) ;;
        libsndfile) options=(-DENABLE_EXTERNAL_LIBS=ON -DENABLE_MPEG=OFF -DBUILD_PROGRAMS=OFF
            -DBUILD_EXAMPLES=OFF -DENABLE_CPACK=OFF) ;;
    esac
    build="$output/build-$dep-$abi"
    cmake -S "$sources/$dep" -B "$build" "${toolchain[@]}" \
        -DCMAKE_FIND_ROOT_PATH="$prefix" -DCMAKE_INSTALL_PREFIX="$prefix" \
        -DBUILD_SHARED_LIBS=OFF -DBUILD_TESTING=OFF "${options[@]}"
    cmake --build "$build"
    cmake --install "$build"
done

build="$output/build-xsystem4-$abi"
cmake -S "$repo/xsystem4" -B "$build" "${toolchain[@]}" \
    -DCMAKE_FIND_ROOT_PATH="$prefix;$sysroot" \
    -DVINTAGE_POMELO=ON -DVINTAGE_POMELO_SYSROOT="$sysroot" -DVINTAGE_POMELO_CGLM="$cglm" \
    -DVINTAGE_POMELO_WEBP="$webp"
cmake --build "$build" --target xsystem4

build="$output/build-xsystem35-$abi"
cmake -S "$repo/xsystem35" -B "$build" "${toolchain[@]}" \
    -DVINTAGE_POMELO=ON -DVINTAGE_POMELO_SYSROOT="$sysroot" \
    -DVINTAGE_POMELO_WEBP="$webp" -DXSYSTEM35_SDL_VERSION=2
cmake --build "$build" --target xsystem35

fetch system3 https://codeload.github.com/kichikuou/system3-sdl2/tar.gz/ca0f09a19e149f1906e0dd423cf6e3eb4ff06efe \
    bd1944c7703ca7fe9086b0492186961e8449b97f4f1eb021cab42b3fbaf81626
fetch ymfm https://codeload.github.com/aaronsgiles/ymfm/tar.gz/10c72f79bea3e0ab66af32d4295519aa17e6ea0f \
    f361fe98f7d420e9f5cde8f78687f97215729bd53776e020013c2808ebc4e955
fetch sdl2_ttf https://github.com/libsdl-org/SDL_ttf/releases/download/release-2.24.0/SDL2_ttf-2.24.0.tar.gz \
    0b2bf1e7b6568adbdbc9bb924643f79d9dedafe061fa1ed687d1d9ac4e453bfd

build="$output/build-system3-$abi"
cmake -S "$repo/cmake/system3" -B "$build" "${toolchain[@]}" \
    -DVINTAGE_POMELO=ON -DVINTAGE_POMELO_SYSROOT="$sysroot" \
    -DFETCHCONTENT_SOURCE_DIR_SYSTEM3_SOURCE="$sources/system3" \
    -DFETCHCONTENT_SOURCE_DIR_YMFM="$sources/ymfm" \
    -DFETCHCONTENT_SOURCE_DIR_SDL2_TTF="$sources/sdl2_ttf"
cmake --build "$build" --target system3
