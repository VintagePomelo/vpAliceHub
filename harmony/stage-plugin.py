#!/usr/bin/env python3
"""Stage AliceHub libraries, assets and metadata into an existing VP Feature HAP module."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess


SONAME_ALIASES = {
    "libffi.so.8": "libffi.so",
    "libfreetype.so.6": "libfreetype.so",
    "libpng16.so.16": "libpng16.so",
    "libz.so.1": "libz.so",
}
BUILDS = (
    ("xsystem4", "libalicehub_plugin.so"),
    ("xsystem35", "src/libalicehub_system35.so"),
    ("system3", "libalicehub_system3.so"),
)


def needed(path):
    output = subprocess.check_output(["readelf", "-d", path], text=True, stderr=subprocess.DEVNULL)
    return re.findall(r"\(NEEDED\).*?\[(.*?)\]", output)


def stage_library(build, target, patch_elf):
    shutil.copy2(build, target)
    for library in needed(target):
        name = Path(library).name
        resolved = SONAME_ALIASES.get(name, name)
        if resolved != library:
            subprocess.run(["python3", patch_elf, target, target, library, resolved], check=True)
    if any("/" in name or name in SONAME_ALIASES for name in needed(target)):
        raise RuntimeError(f"Unresolved library names in {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="build-plugin.sh output directory")
    parser.add_argument("module", type=Path, help="VintagePomelo app/xsystem4 module")
    parser.add_argument("patch_elf", type=Path, help="VintagePomelo patch_elf_soname.py")
    parser.add_argument("--abi", metavar="ABI=PREFIX", action="append", required=True,
                        help="dependency prefix for an ABI, repeat to include both")
    parser.add_argument("--version", required=True, help="VintagePomelo plugin package version")
    parser.add_argument("--version-code", type=int, required=True)
    args = parser.parse_args()

    abis = dict(pair.split("=", 1) for pair in args.abi)
    if not set(abis) <= {"arm64-v8a", "x86_64"}:
        parser.error("supported ABIs are arm64-v8a and x86_64")
    raw = args.module / "src/main/resources/rawfile"
    manifest_path = raw / "plugin_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["module_name"] != "xsystem4":
        parser.error("the target must be the VintagePomelo xsystem4 feature module")

    repo = Path(__file__).resolve().parents[1]
    system4 = repo / "xsystem4"
    system35 = repo / "xsystem35"
    sources = args.output / "sources"
    for abi, prefix in abis.items():
        libs = args.module / "libs" / abi
        libs.mkdir(parents=True, exist_ok=True)
        for engine, relative in BUILDS:
            source = args.output / f"build-{engine}-{abi}" / relative
            stage_library(source, libs / source.name, args.patch_elf)
        for library in needed(libs / "libalicehub_plugin.so"):
            if library.startswith("libturbojpeg.so"):
                shutil.copy2(Path(prefix) / "lib/libturbojpeg.so", libs / library)
        (libs / "libxsystem4_plugin.so").unlink(missing_ok=True)

    for asset in ("shaders", "fonts"):
        shutil.copytree(system4 / asset, raw / "xsystem4" / asset, dirs_exist_ok=True)
    licenses = raw / "xsystem4/licenses"
    licenses.mkdir(parents=True, exist_ok=True)
    shutil.copy2(system4 / "COPYING", licenses / "xsystem4.txt")
    for dependency in ("ogg", "opus", "vorbis", "libsndfile"):
        for candidate in ("COPYING", "LICENSE"):
            source = sources / dependency / candidate
            if source.is_file():
                shutil.copy2(source, licenses / f"{dependency}-{candidate}.txt")
    for asset in ("mda", "fonts"):
        shutil.copytree(sources / "system3/resources" / asset, raw / "system3" / asset, dirs_exist_ok=True)
    build = args.output / f"build-system3-{next(iter(abis))}"
    shutil.copytree(build / "licenses", raw / "system3/licenses", dirs_exist_ok=True)
    shutil.copytree(system35 / "licenses", raw / "xsystem35/licenses", dirs_exist_ok=True)
    shutil.copy2(system35 / "COPYING", raw / "xsystem35/licenses/xsystem35.txt")

    manifest.update(
        library_name="libalicehub_plugin.so",
        display_name="AliceHub",
        description="AliceSoft System 1–3, System 3.x and System 4.x / AIN",
        version=args.version,
        package_version=args.version,
        package_version_code=args.version_code,
        runtime_version="AliceHub@609556bc",
        source_url="https://github.com/PomeloTechLabs/vpAliceHub",
        upstream_commit="609556bc530531ebc57c86faf22579b1c8da085c",
        game_signatures=["AliceStart.ini", "AliceStart.CHS", "System40.ini",
                         "System39.ini", "System39.ain", "ADISK.ALD"],
    )
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
