from pathlib import Path
from ... import config
from ... import file_naming
from ...build_types import BuildPlatformEnum

# Content written to every dummy file generated for fake directory builds.
FAKE_BUILD_DUMMY_CONTENT: bytes = b"\0" * (10 * 1024)


def create_fake_directory_build_output(build_folder: Path, build_platform: BuildPlatformEnum, is_server: bool) -> None:
    """
    Creates a base build folder tree filled with dummy 10KB files instead of running a real UAT build.
    Mirrors the layout of a real build so the manifest/debug/mod post-build move actions have matching
    files to work with (see build_actions.py for the file patterns they look for).
    """
    build_folder.mkdir(parents=True, exist_ok=True)

    executable_name = file_naming.get_built_executable_name(build_platform, is_server)
    (build_folder / executable_name).write_bytes(FAKE_BUILD_DUMMY_CONTENT)

    # Manifest files live at the build folder root, using the target platform value (e.g. Win64).
    for manifest_name in ("Manifest_UFSFiles", "Manifest_NonUFSFiles", "Manifest_DebugFiles"):
        (build_folder / f"{manifest_name}_{build_platform.value}.txt").write_bytes(FAKE_BUILD_DUMMY_CONTENT)

    # Debug symbols live under <project_folder_name>/Binaries/<platform>/.
    binaries_folder = build_folder / config.project_folder_name / "Binaries" / build_platform.value
    binaries_folder.mkdir(parents=True, exist_ok=True)
    if build_platform.value == BuildPlatformEnum.WIN64.value:
        (binaries_folder / "Debug.pdb").write_bytes(FAKE_BUILD_DUMMY_CONTENT)
    else:
        (binaries_folder / "Debug.debug").write_bytes(FAKE_BUILD_DUMMY_CONTENT)
        (binaries_folder / "Debug.sym").write_bytes(FAKE_BUILD_DUMMY_CONTENT)

    # Mod pakchunks live under <project_folder_name>/Content/Paks/, named after the platform folder (e.g. WindowsServer).
    platform_folder_name = build_platform.get_default_platforms_folder(is_server)
    paks_folder = build_folder / config.project_folder_name / "Content" / "Paks"
    paks_folder.mkdir(parents=True, exist_ok=True)
    for chunk_number in (101, 102, 103):
        pak_base_name = f"pakchunk{chunk_number}-{platform_folder_name}"
        (paks_folder / f"{pak_base_name}.pak").write_bytes(FAKE_BUILD_DUMMY_CONTENT)
        (paks_folder / f"{pak_base_name}.sig").write_bytes(FAKE_BUILD_DUMMY_CONTENT)
