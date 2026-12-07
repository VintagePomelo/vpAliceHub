#!/usr/bin/env python3
"""Integrate AliceHub detection into an existing VintagePomelo application tree."""

import argparse
import json
from pathlib import Path
import shutil


def replace_once(text, old, new):
    if new in text:
        return text
    if text.count(old) != 1:
        raise ValueError(f"VintagePomelo source changed near {old.splitlines()[0]}")
    return text.replace(old, new, 1)


def integrate(module, manifest):
    ets = module / "src/main/ets"
    manager = ets / "engine/EnginePluginManager.ets"
    games = ets / "service/GameManager.ts"
    index = module / "src/main/resources/rawfile/engine_plugins_index.json"

    manager_text = manager.read_text(encoding="utf-8")
    for fragment in (
        "import { nativePluginRegister as nativePluginRegisterBinding } from 'libentry.so';\n",
        "    if (typeof nativePluginRegisterBinding === 'function') {\n      return nativePluginRegisterBinding;\n    }\n\n",
    ):
        manager_text = manager_text.replace(fragment, "")
    import_line = "import { isPyMoGame } from '../service/PyMoSupport';"
    manager_text = replace_once(manager_text, import_line,
                                "import { isAliceHubGame } from '../service/AliceHubSupport';\n" + import_line)
    anchor = "      if (EnginePluginManager.getNormalizedEngineFamily(pluginEntry) === 'pymo') {"
    manager_text = replace_once(manager_text, anchor, """      if (EnginePluginManager.getNormalizedEngineFamily(pluginEntry) === 'xsystem4' &&
          pluginEntry.library_name === 'libalicehub_plugin.so') {
        if (isAliceHubGame(gameDirPath)) matchedEntries.push(pluginEntry);
        continue;
      }
""" + anchor)

    games_text = games.read_text(encoding="utf-8")
    import_line = "import { isPyMoGame, readPyMoTitle } from './PyMoSupport';"
    games_text = replace_once(games_text, import_line,
                              "import { isAliceHubGame } from './AliceHubSupport';\n" + import_line)
    anchor = "    // 6. 检查 Web 引擎核心文件 (MV/MZ/Tyrano/Cocos/Flash 等)"
    games_text = replace_once(games_text, anchor, """    if (getAvailablePlugins().some(plugin => getNormalizedPluginFamily(plugin) === 'xsystem4') &&
        isAliceHubGame(dir)) {
      return dir;
    }

""" + anchor)
    data = json.loads(index.read_text(encoding="utf-8"))
    entry = next(plugin for plugin in data["plugins"] if plugin["module_name"] == "xsystem4")
    entry.update(manifest)

    shutil.copyfile(Path(__file__).with_name("AliceHubSupport.ts"), ets / "service/AliceHubSupport.ts")
    manager.write_text(manager_text, encoding="utf-8")
    games.write_text(games_text, encoding="utf-8")
    index.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("host_modules", type=Path, nargs="+")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    for module in args.host_modules:
        integrate(module, manifest)


if __name__ == "__main__":
    main()
