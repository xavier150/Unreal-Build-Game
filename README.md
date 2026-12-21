# Unreal-Build-Game

An automated build tool for Unreal Engine projects. It lets you configure and run client and server builds for different platforms and build modes, then organizes the output and creates ZIP packages.

After the builds finish, choose **Restart All**, **Restart Failed Tasks**, or **Exit**. Restarting all builds applies the configured output cleanup again. Restarting failed tasks preserves successful outputs, retries failed client/server builds as complete UAT and post-build units, and runs any remaining ZIP tasks.

When a post-build mod action is configured, it operates on all files under `Paks\Mods`, regardless of their names or extensions. Copied or moved files retain their paths under the corresponding `_MODS` build folder. Moving mods also moves their folders, including empty subfolders, and merges them with existing destination folders. Mod folder names listed in `excluded_mods` in `mmvs_uat/config.py` remain in the build when mods are moved; this list does not affect copy or remove actions. Debug-file actions leave mod files untouched, and mod ZIPs include all extracted files.

Moving debug files removes source directories that become empty, while leaving other directories and files intact.

> **Note:** The build settings and project paths are currently hardcoded and configured for development of the [MMVS video game](https://github.com/xavier150/MMVS). A command-line interface using a JSON configuration file is planned for a future update.

## UAT Commands

The build commands pass `-ScriptsForProject="<project path>"` before `BuildCookRun`. AutomationTool needs this argument to associate the build with the project and discover its project-specific packaging extensions.

When the project has a `Plugins` directory, the commands also pass `-ScriptDir="<project directory>\Plugins"` before `BuildCookRun` to discover plugin automation projects. This can include scripts from disabled plugins; plugins outside the project's `Plugins` directory are not included by this option.

The commands intentionally omit `-nocompileeditor`. This allows UAT to compile editor targets when needed; skipping that compilation can leave outdated editor DLLs in place and cause problems for assets that depend on the editor build.

Executable renaming is handled by the project's Unreal Build/Automation scripts. The builder's legacy post-build renaming is deprecated and disabled by default, even when a build task requests it. It can temporarily be restored with `enable_legacy_executable_rename` in `mmvs_uat/config.py`. The launch step still expects the configured `renamed_game_executable_name`, so Unreal automation must produce that name for launching to work.

![MMVS UAT build configuration menu](https://github.com/xavier150/Unreal-Build-Game/wiki/images/mmvs-uat-menu.png)


Example Windows folder:

```text
F:\MMVS_GameBuilds\
├── DebugGame\
│   ├── Windows\
│   │   ├── MacroMicroVrService.exe
│   │   └── ...
│   ├── WindowsServer\
│   │   ├── MMVS_Server.exe
│   │   └── ...
│   └── MMVS - <version> - Win64.zip
├── Development\
│   ├── Windows\
│   │   └── ...
│   ├── WindowsServer\
│   │   └── ...
│   └── MMVS - <version> - Win64.zip
├── Shipping\
│   ├── Windows\
│   │   └── ...
│   ├── WindowsServer\
│   │   └── ...
│   └── MMVS - <version> - Win64.zip
└── UAT_LOGS\
    └── ...
```

![Exported build files](https://github.com/xavier150/Unreal-Build-Game/wiki/images/exported-build-files.png)

## Additional Notes

You can join my Discord server for more information or if you need help.  

Discord [<img src="https://github.com/xavier150/Unreal-Build-Game/wiki/images/socials/discord_symbol_blurple.png" alt="Discord Icon" width="auto" height="12">](https://discord.gg/XuYeGCFtxa) ->
[BleuRaven side projects](https://discord.gg/XuYeGCFtxa)  