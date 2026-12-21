import shutil
import zipfile
from pathlib import Path
from typing import Collection, Optional
from . import bpl

############## Manifest files actions ##############

def move_manifest_files_outside(path: Path, suffix: str = "_MANIFEST", print_logs: bool = True) -> None:
    """
    This function moves manifest files outside the build folder
    """
    # Add folder at the end of path
    destination_folder: Path = path.with_name(path.name + suffix)
    for file_path in path.iterdir():
        if file_path.is_file() and file_path.name.startswith("Manifest_"):
            relative_path = file_path.relative_to(path)
            new_file_path = destination_folder / relative_path
            new_file_dir = new_file_path.parent
            new_file_dir.mkdir(parents=True, exist_ok=True)
            try:
                file_path.rename(new_file_path)
                if print_logs:
                    print(f"File moved : {file_path} to {new_file_path}")
            except Exception as e:
                print(bpl.color_set.red(f"Failed to move {file_path} to {new_file_path}: {e}"))

def copy_manifest_files_outside(path: Path, suffix: str = "_MANIFEST", print_logs: bool = True) -> None:
    """
    This function copies manifest files outside the build folder
    """
    # Add folder at the end of path
    destination_folder: Path = path.with_name(path.name + suffix)
    for file_path in path.iterdir():
        if file_path.is_file() and file_path.name.startswith("Manifest_"):
            relative_path = file_path.relative_to(path)
            new_file_path = destination_folder / relative_path
            new_file_dir = new_file_path.parent
            new_file_dir.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(file_path, new_file_path)
                if print_logs:
                    print(f"File copied : {file_path} to {new_file_path}")
            except Exception as e:
                print(bpl.color_set.red(f"Failed to copy {file_path} to {new_file_path}: {e}"))

def remove_manifest_files(path: Path, suffix: str = "_MANIFEST", print_logs: bool = True) -> None:
    """
    This function removes manifest files from the build folder
    """
    for file_path in path.iterdir():
        if file_path.is_file() and file_path.name.startswith("Manifest_"):
            try:
                file_path.unlink()
                if print_logs:
                    print(f"File removed : {file_path}")
            except Exception as e:
                print(bpl.color_set.red(f"Failed to remove {file_path}: {e}"))
    
############### Debug files actions ##############

def _is_mod_file(file_path: Path, build_path: Path) -> bool:
    parts = tuple(part.casefold() for part in file_path.relative_to(build_path).parent.parts)
    return any(first == "paks" and second == "mods" for first, second in zip(parts, parts[1:]))

def move_debug_files_outside(path: Path, suffix: str = "_DEBUG", print_logs: bool = True) -> None:
    """
    This function moves debug files (.pdb, .debug and .sym) outside the build folder
    """
    file_search_patterns = ['*.pdb', '*.debug', '*.sym']

    # Add folder at the end of path
    destination_folder: Path = path.with_name(path.name + suffix)
    source_directories = set()
    for pattern in file_search_patterns:
        for file_path in path.rglob(pattern):
            if file_path.is_file() and not _is_mod_file(file_path, path):
                relative_path = file_path.relative_to(path)
                new_file_path = destination_folder / relative_path
                new_file_dir = new_file_path.parent
                new_file_dir.mkdir(parents=True, exist_ok=True)
                try:
                    file_path.rename(new_file_path)
                    for directory in file_path.parents:
                        if directory == path:
                            break
                        source_directories.add(directory)
                    if print_logs:
                        print(f"File moved : {file_path} to {new_file_path}")
                except Exception as e:
                    print(bpl.color_set.red(f"Failed to move {file_path} to {new_file_path}: {e}"))

    for directory in sorted(source_directories, key=lambda item: len(item.parts), reverse=True):
        if not any(directory.iterdir()):
            directory.rmdir()
            if print_logs:
                print(f"Empty directory removed : {directory}")

def copy_debug_files_outside(path: Path, suffix: str = "_DEBUG", print_logs: bool = True) -> None:
    """
    This function copies debug files (.pdb, .debug and .sym) outside the build folder
    """
    file_search_patterns = ['*.pdb', '*.debug', '*.sym']

    # Add folder at the end of path
    destination_folder: Path = path.with_name(path.name + suffix)
    for pattern in file_search_patterns:
        for file_path in path.rglob(pattern):
            if file_path.is_file() and not _is_mod_file(file_path, path):
                relative_path = file_path.relative_to(path)
                new_file_path = destination_folder / relative_path
                new_file_dir = new_file_path.parent
                new_file_dir.mkdir(parents=True, exist_ok=True)
                try:
                    shutil.copy2(file_path, new_file_path)
                    if print_logs:
                        print(f"File copied : {file_path} to {new_file_path}")
                except Exception as e:
                    print(bpl.color_set.red(f"Failed to copy {file_path} to {new_file_path}: {e}"))

def remove_debug_files(path: Path, suffix: str = "_DEBUG", print_logs: bool = True) -> None:
    """
    This function removes debug files (.pdb, .debug and .sym) from the build folder
    """
    file_search_patterns = ['*.pdb', '*.debug', '*.sym']

    for pattern in file_search_patterns:
        for file_path in path.rglob(pattern):
            if file_path.is_file() and not _is_mod_file(file_path, path):
                try:
                    file_path.unlink()
                    if print_logs:
                        print(f"File removed : {file_path}")
                except Exception as e:
                    print(bpl.color_set.red(f"Failed to remove {file_path}: {e}"))

################ Mod files actions ##############

def _move_mod_path(source: Path, destination: Path, print_logs: bool) -> None:
    if source.is_dir() and not source.is_symlink() and destination.is_dir() and not destination.is_symlink():
        for child in source.iterdir():
            _move_mod_path(child, destination / child.name, print_logs)
        source.rmdir()
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        source.rename(destination)
        if print_logs:
            print(f"Mod moved : {source} to {destination}")

def move_mods_files_outside(
    path: Path,
    suffix: str = "_MODS",
    print_logs: bool = True,
    excluded_mods: Optional[Collection[str]] = None,
) -> None:
    """Move entries under Paks/Mods, except excluded mod folders."""
    destination_folder: Path = path.with_name(path.name + suffix)
    excluded_names = {name.casefold() for name in excluded_mods or ()}
    mod_directories = [
        directory for directory in path.rglob('*')
        if directory.is_dir() and directory.name.casefold() == "mods"
        and directory.parent.name.casefold() == "paks"
        and not _is_mod_file(directory, path)
    ]
    for mod_directory in mod_directories:
        if not mod_directory.is_dir():
            continue
        for entry in mod_directory.iterdir():
            if entry.is_dir() and entry.name.casefold() in excluded_names:
                continue
            _move_mod_path(entry, destination_folder / entry.relative_to(path), print_logs)

def copy_mods_files_outside(path: Path, suffix: str = "_MODS", print_logs: bool = True) -> None:
    """Copy all files under Paks/Mods outside the build, preserving their paths."""
    destination_folder: Path = path.with_name(path.name + suffix)
    for file_path in path.rglob('*'):
        if file_path.is_file() and _is_mod_file(file_path, path):
            new_file_path = destination_folder / file_path.relative_to(path)
            new_file_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file_path, new_file_path)
            if print_logs:
                print(f"Mod file copied : {file_path} to {new_file_path}")

def remove_mods_files(path: Path, suffix: str = "_MODS", print_logs: bool = True) -> None:
    """Remove all files under Paks/Mods from the build."""
    for file_path in path.rglob('*'):
        if file_path.is_file() and _is_mod_file(file_path, path):
            file_path.unlink()
            if print_logs:
                print(f"Mod file removed : {file_path}")

################ Zip files actions ##############

def create_zip_archive(source_path: Path, destination_filepath: Path) -> None:
    """Creates a ZIP archive from the source path to the destination filepath."""
    with zipfile.ZipFile(destination_filepath, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_path in source_path.rglob('*'):
            if file_path.is_file():
                zipf.write(file_path, file_path.relative_to(source_path))