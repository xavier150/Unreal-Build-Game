import time
from typing import List
from ... import bpl
from ... import config
from ... import project_version_utils
from ..Base.build_task_base import BuildTaskBase, GroupedBuildTaskBase
from .raw_uat_builder_class import RawUATBuilder
from .raw_post_build import RawPostBuildAction


class SequentialBuild(GroupedBuildTaskBase):
    """Runs a UAT build followed by its post-build action, tracked together as a single grouped task."""

    def __init__(self):
        super().__init__()
        self.uat_builder: RawUATBuilder = RawUATBuilder()
        self.post_build_action: RawPostBuildAction = RawPostBuildAction()
        self.post_build_action.target_builder = self.uat_builder

    def get_sub_tasks(self) -> List[BuildTaskBase]:
        return [self.uat_builder, self.post_build_action]

    def reset_for_retry(self) -> None:
        super().reset_for_retry()
        self.uat_builder.reset_for_retry()
        self.post_build_action.reset_for_retry()

    def get_task_kind_text(self) -> str:
        return "SERVER" if self.uat_builder.server else "CLIENT"

    def get_task_text(self, colored: bool = False) -> str:
        return f"{self.get_task_kind_text()} - {self.get_current_progress_text(colored=colored)}"

    def get_sub_task_texts(self, colored: bool = False) -> List[str]:
        target_kind = self.get_task_kind_text()
        return [
            f"UAT BUILD ({target_kind}) - {self.uat_builder.get_current_progress_text(colored=colored)}",
            f"POST BUILD ({target_kind}) - {self.post_build_action.get_current_progress_text(colored=colored)}",
        ]

    def run(self, print_logs: bool) -> bool:
        self.start_time = time.time()
        self.post_build_action.is_server = self.uat_builder.server

        build_platform = self.uat_builder.get_build_platform()
        build_mode = self.uat_builder.get_build_mode()
        version_type = build_mode.get_build_version_type()
        build_name = build_platform.get_build_name(self.uat_builder.server)

        if print_logs:
            print(f"Building {config.project_name} - {project_version_utils.get_project_version()} - {version_type} {build_name}")

        label = f"{build_platform.name} {build_mode.name} {self.get_task_kind_text()}"
        with self.uat_builder.log_step(f"UAT {label}"):
            result = self.uat_builder.start_build()
            self.uat_builder.write_pipeline_log(
                f"UAT LOG: {self.uat_builder.get_last_log_file_path()} | "
                f"returncode={result.returncode if result is not None else None}"
            )
        if result:
            uat_success = result.returncode == 0
        else:
            uat_success = bool(config.fake_build_and_zip)

        if uat_success:
            with self.post_build_action.log_step(f"POST BUILD {label}"):
                self.post_build_action.apply_post_build_actions(self.uat_builder, self.uat_builder.server)
                self.post_build_action.write_pipeline_log(
                    f"POST BUILD RESULT: success={self.post_build_action.success}"
                )
            success = self.post_build_action.success
        else:
            success = False

        if print_logs:
            bpl.advprint.print_separator()
            if success:
                print(bpl.color_set.green("Build completed successfully."))
            else:
                print(bpl.color_set.red("Build failed."))

            seconds = self.uat_builder.end_time - self.uat_builder.start_time
            print("Build of: MMVS - " + version_type + " " + build_name + " completed in " + bpl.utils.get_formatted_time(seconds))
            print("")
            bpl.advprint.print_separator()
            print("")

        self.success = success
        self.end_time = time.time()
        return success
