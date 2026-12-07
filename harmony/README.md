# AliceHub for VintagePomelo

The Harmony build uses the VintagePomelo SDL2 and the existing `xsystem4` Feature HAP module. The module loads `libalicehub_plugin.so` through the engine registry. The plugin dispatches System 3.x and System 1–3 to their sibling libraries. Existing AIN game library entries keep their engine family and save directory layout.

## Build and package

Use a Linux build host with the Harmony native SDK, CMake, Ninja, a C/C++ build toolchain, curl, Flex and Bison. Provide the VintagePomelo dependency prefix for each ABI. The prefix contains `include/SDL2`, FreeType, FFI, zlib, PNG and TurboJPEG headers, and the corresponding Harmony shared libraries under `lib`. The build also uses the cglm headers and the WebP headers from the host's dependency sources.

```sh
harmony/build-plugin.sh "$OHOS_NATIVE" arm64-v8a "$VP_ARM64" "$CGLM_INCLUDE" "$WEBP_INCLUDE" "$OUT"
harmony/build-plugin.sh "$OHOS_NATIVE" x86_64 "$VP_X64" "$CGLM_INCLUDE" "$WEBP_INCLUDE" "$OUT"

python3 harmony/stage-plugin.py "$OUT" "$VP/app/xsystem4" "$VP/patch_elf_soname.py" \
  --abi "arm64-v8a=$VP_ARM64" --abi "x86_64=$VP_X64" \
  --version "$PLUGIN_VERSION" --version-code "$PLUGIN_VERSION_CODE"
python3 harmony/integrate-host.py "$VP/app/xsystem4/src/main/resources/rawfile/plugin_manifest.json" \
  "$VP/app/entry" "$VP/app/products/padpc"
```

Stage into the host release checkout. Run the host's normal product sync if its product modules are generated from entry. Include the matching plugin manifest in each product's index, then build and sign the `xsystem4` module with the same application identity and signing profile as its host. For a one-ABI HAP, stage into a feature module whose ABI filters and `libs` directory already target that ABI. The host provides the matching SDL2, SDL2_mixer, FreeType, WebP, FFI, zlib, PNG and C++ runtime. The staging step carries TurboJPEG with the feature. Preserve the host dependency notices when building the package.

Install the Feature HAP on the matching host and open a test game through its library entry. Check the host log for the loaded `libalicehub_plugin.so` and the selected System engine. The upstream System 3.x scenario fixture lives in `xsystem35/test`. Test a game with its existing save directory beside the game files before upgrading a deployed plugin.
