import shutil
import time
from pathlib import Path
from typing import List, Optional
from ... import bpl
from ...build_config_type import PostBuildFileAction
from ...build_types import BuildPlatformEnum, BuildModeEnum
from .raw_uat_builder_class import RawUATBuilder
from ... import additional_build_files
from ... import config
from ... import unreal_engine_path
from ... import build_actions
from ... import file_naming
from ..Base.build_task_base import BuildTaskBase

class RawPostBuildAction(BuildTaskBase):
    def __init__(self):
        super().__init__()
        self.rename_executable: bool = False
        self.manifest_file: PostBuildFileAction = PostBuildFileAction.DO_NOTHING
        self.debug_files: PostBuildFileAction = PostBuildFileAction.DO_NOTHING
        self.mod_files: PostBuildFileAction = PostBuildFileAction.DO_NOTHING
        self.target_builder: Optional[RawUATBuilder] = None # Set once the matching build is created
        self.is_server: bool = False


    def apply_rename_executable(self, target_builder: RawUATBuilder, is_server: bool) -> None:
        # Rename game executable.
        build_platform = target_builder.get_build_platform()
        build_path = Path(target_builder.archive_directory) / build_platform.get_default_platforms_folder(is_server)
        old_executable = build_path / file_naming.get_built_executable_name(build_platform, is_server)
        new_executable = build_path / file_naming.get_renamed_executable_name(build_platform, is_server)
        shutil.move(old_executable, new_executable)

    def apply_move_file_actions(self, target_builder: RawUATBuilder, is_server: bool) -> None:
            # Remove manifest files when Shipping.
            build_platform = target_builder.get_build_platform()
            build_path = Path(target_builder.archive_directory) / build_platform.get_default_platforms_folder(is_server)

            # Apply manifest file actions (merged into the debug folder).
            if self.manifest_file == PostBuildFileAction.MOVE_OUTSIDE:
                build_actions.move_manifest_files_outside(build_path, suffix=config.debug_folder_suffix, print_logs=self.print_logs)
            elif self.manifest_file == PostBuildFileAction.COPY_OUTSIDE:
                build_actions.copy_manifest_files_outside(build_path, suffix=config.debug_folder_suffix, print_logs=self.print_logs)
            elif self.manifest_file == PostBuildFileAction.REMOVE:
                build_actions.remove_manifest_files(build_path, suffix=config.debug_folder_suffix, print_logs=self.print_logs)


            # Apply debug files actions.
            if self.debug_files == PostBuildFileAction.MOVE_OUTSIDE:
                build_actions.move_debug_files_outside(build_path, suffix=config.debug_folder_suffix, print_logs=self.print_logs)
            elif self.debug_files == PostBuildFileAction.COPY_OUTSIDE:
                build_actions.copy_debug_files_outside(build_path, suffix=config.debug_folder_suffix, print_logs=self.print_logs)
            elif self.debug_files == PostBuildFileAction.REMOVE:
                build_actions.remove_debug_files(build_path, suffix=config.debug_folder_suffix, print_logs=self.print_logs)
            
            # Apply mod files actions.
            if self.mod_files == PostBuildFileAction.MOVE_OUTSIDE:
                build_actions.move_mods_files_outside(
                    build_path, suffix=config.mod_folder_suffix, print_logs=self.print_logs,
                    excluded_mods=config.excluded_mods,
                )
            elif self.mod_files == PostBuildFileAction.COPY_OUTSIDE:
                build_actions.copy_mods_files_outside(build_path, suffix=config.mod_folder_suffix, print_logs=self.print_logs)
            elif self.mod_files == PostBuildFileAction.REMOVE:
                build_actions.remove_mods_files(build_path, suffix=config.mod_folder_suffix, print_logs=self.print_logs)

    def copy_build_additional_files(self, target_builder: RawUATBuilder, is_server: bool) -> bool:

        def copy_files(source: Path, target: Path):
            if not source.exists():
                if self.print_logs:
                    print(f"Source path does not exist: {source}")
                return
            if not target.exists():
                target.mkdir(parents=True)
            
            for file_path in source.rglob('*'):
                if file_path.is_file():
                    relative_path = file_path.relative_to(source)
                    target_file = target / relative_path
                    target_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(file_path, target_file)
                    if self.print_logs:
                        print(f"Copied: {file_path} -> {target_file}")

        success: bool = True
        build_platform: BuildPlatformEnum = target_builder.get_build_platform()
        build_mode: BuildModeEnum = target_builder.get_build_mode()

        build_path: Path = target_builder.archive_directory / build_platform.get_default_platforms_folder(is_server)
        key: str = additional_build_files.utils.get_config_key(is_server, build_platform, build_mode) 
        folders_to_copy: List[str] = additional_build_files.config_file_read.get_folder_at_key(key)
        for folder_name in folders_to_copy:
            source_path: Path = unreal_engine_path.get_additional_build_files_path() / folder_name
            if not source_path.exists():
                text: str = bpl.color_set.red(f"Additional build files folder does not exist: {source_path}")
                print(text)
                continue
                success = False
            copy_files(source_path, build_path)     
        return success    
    
    def apply_post_build_actions(self, target_builder: RawUATBuilder, is_server: bool) -> bool:
        """Applies the post build actions for a single build, tracking this task's own start/end/success state."""
        self.start_time = time.time()
        self.target_builder = target_builder
        self.is_server = is_server

        if config.fake_build_and_zip:
            self.success = True
            self.end_time = time.time()
            return True

        success = True
        try:
            if target_builder.should_archive:
                if config.enable_legacy_executable_rename and self.rename_executable:
                    with self.log_step("POST BUILD: RENAME EXECUTABLE"):
                        self.apply_rename_executable(target_builder, is_server)

                with self.log_step("POST BUILD: MANIFEST / DEBUG / MOD FILES"):
                    self.apply_move_file_actions(target_builder, is_server)

                with self.log_step("POST BUILD: COPY ADDITIONAL FILES"):
                    if not self.copy_build_additional_files(target_builder, is_server):
                        success = False
        except Exception as error:
            self.write_pipeline_log(f"POST BUILD ERROR: {error}")
            print(bpl.color_set.red(f"Post build action failed: {error}"))
            success = False

        self.success = success
        self.end_time = time.time()
        return success
