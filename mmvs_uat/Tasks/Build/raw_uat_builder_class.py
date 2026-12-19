import subprocess
import time
from enum import Enum
from datetime import datetime

from ...build_types import BuildPlatformEnum, BuildModeEnum
from ... import config
from ... import unreal_engine_path
from . import raw_build_utils
from ..Base.build_task_base import BuildTaskBase
from pathlib import Path
from typing import List, Optional
from ... import bpl


class UATBuildStatus(Enum):
    NOT_STARTED = "NotStarted"
    IN_PROGRESS = "InProgress"
    SUCCESS = "Success"
    FAILED = "Failed"
    CANCELED = "Canceled"

    def get_friendly_name(self) -> str:
        if self.value == UATBuildStatus.NOT_STARTED.value:
            return "Not Started"
        elif self.value == UATBuildStatus.IN_PROGRESS.value:
            return "In Progress"
        elif self.value == UATBuildStatus.SUCCESS.value:
            return "Success"
        elif self.value == UATBuildStatus.FAILED.value:
            return "Failed"
        elif self.value == UATBuildStatus.CANCELED.value:
            return "Canceled"
        else:
            return "Unknown Status"
        
    def is_finished(self) -> bool:
        """
        Check if the build status indicates a finished state.
        Returns True if the status is SUCCESS or FAILED, False otherwise.
        """
        return self.value in (UATBuildStatus.SUCCESS.value, UATBuildStatus.FAILED.value, UATBuildStatus.CANCELED.value)


class RawUATBuilder(BuildTaskBase):
    def __init__(self):
        super().__init__()
        self.project_path = config.project_path
        self.multiprocess = config.multiprocess

        self.priority: int = 0
        self.build_status: UATBuildStatus = UATBuildStatus.NOT_STARTED
        self.package = False
        self.should_archive = False
        self.archive_directory: Path = Path()
        self.client_config = "Development"  # Valid configurations are 'Debug', 'DebugGame', 'Development', 'Test', 'Shipping'.
        self.server_config = "Development"
        self.noclient = False
        self.server = False
        self.target_platform = "Win64"
        self.platform = "Win64"
        self.server_platform = "Win64"
        self.build_batch = unreal_engine_path.get_uat_path()

        self.use_popen_subprocess: bool = True
        self.popen_subprocess: Optional[subprocess.Popen[str]] = None
        self.subprocess_result: Optional[subprocess.CompletedProcess[str]] = None
        self.save_build_logs: bool = True
        self.log_directory: Path = config.output_directory_path / config.uat_logs_folder_name
        self.last_log_file_path: Optional[Path] = None
        self.use_fake_directory_build: bool = False # If True, skip UAT and generate a dummy build folder instead

    def _create_new_log_file_path(self) -> Optional[Path]:
        if not self.save_build_logs:
            return None

        self.log_directory.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        target_kind = "Server" if self.server else "Client"
        file_name = f"UAT_{timestamp}_{self.target_platform}_{self.client_config}_{target_kind}.log"
        return self.log_directory / file_name

    def get_last_log_file_path(self) -> Optional[Path]:
        return self.last_log_file_path

    def reset_for_retry(self) -> None:
        super().reset_for_retry()
        self.build_status = UATBuildStatus.NOT_STARTED
        self.popen_subprocess = None
        self.subprocess_result = None
        self.last_log_file_path = None

    def _create_fake_directory_build_output(self) -> None:
        """Creates the base build folder with dummy files instead of running a real UAT build."""
        build_platform = self.get_build_platform()
        build_folder = self.archive_directory / build_platform.get_default_platforms_folder(self.server)
        raw_build_utils.create_fake_directory_build_output(build_folder, build_platform, self.server)

    def get_build_platform(self) -> BuildPlatformEnum:
        return BuildPlatformEnum(self.target_platform)

    def get_build_mode(self) -> BuildModeEnum:
        if self.server:
            return BuildModeEnum(self.server_config)
        else:
            return BuildModeEnum(self.client_config)

    def send_stop_request(self):
        self.cancel_requested = True
        if self.build_status.is_finished():
            return
        self.build_status = UATBuildStatus.CANCELED
        
        # Stop the subprocess if it's running
        if self.use_popen_subprocess:
            if self.popen_subprocess and self.popen_subprocess.poll() is None:
                self.popen_subprocess.terminate()
                time.sleep(5)
                # If still running, kill it
                if self.popen_subprocess.poll() is None:
                    self.popen_subprocess.kill()

            

    def current_progress_factor(self) -> float:
        """Returns the current progress of the build."""
        if self.start_time < 0.0:
            return 0.0
        elif self.end_time >= 0.0:
            return 1.0
        else:
            return 0.1 # Placeholder for actual progress calculation, as UAT does not provide progress updates

    def get_current_progress_text(self, colored: bool = True) -> str:
        if self.build_status.value == UATBuildStatus.NOT_STARTED.value:
            return "Not started."
        elif self.build_status.value == UATBuildStatus.IN_PROGRESS.value:
            current_progress = self.current_progress_factor()
            if colored:
                text = bpl.color_set.yellow("In progress...")
            else:
                text = "In progress..."
            text += f" {current_progress:.0%}"
            return text
        elif self.build_status.value == UATBuildStatus.SUCCESS.value:
            if colored:
                text = bpl.color_set.green("Successfully!")
            else:
                text = f"Successfully!"
            text += f" Done in {bpl.utils.get_formatted_time(self.end_time - self.start_time)}"
            return text
        elif self.build_status.value == UATBuildStatus.FAILED.value:
            if colored:
                return bpl.color_set.red("Failed!")
            return "Failed!"
        elif self.build_status.value == UATBuildStatus.CANCELED.value:
            if colored:
                return bpl.color_set.red("Canceled!")
            return "Canceled!"

        return "Unknown build status."
    
    def get_build_finished(self) -> bool:
        """
        Check if the build has finished.
        Returns True if the build is finished (either success or failure), False otherwise.
        """
        return self.build_status.value in (
            UATBuildStatus.SUCCESS.value,
            UATBuildStatus.FAILED.value,
            UATBuildStatus.CANCELED.value,
        )


    def start_build(self) -> Optional[subprocess.CompletedProcess[str]]:
        if self.cancel_requested:
            return None
        


        command_list: List[str] = []

        command_list.append(f'-ScriptsForProject="{self.project_path}"')
        plugins_dir = Path(self.project_path).parent / "Plugins"
        if plugins_dir.is_dir():
            command_list.append(f'-ScriptDir="{plugins_dir}"')
        command_list.append('BuildCookRun -WaitMutex -FromMSBuild')
        command_list.append(f'-project="{self.project_path}"')
        command_list.append(f'-targetplatform={self.target_platform}')
        if self.package:
            command_list.append('-noP4 -cook -build -stage -pak -prereqs -package')
        else:
            command_list.append('-noP4 -cook -build -stage -pak -prereqs')
            
        if self.should_archive:
            command_list.append(f'-archive -archivedirectory={self.archive_directory}')
        command_list.append(f'-multiprocess={str(self.multiprocess)}')
        command_list.append(f'-distribution -clientconfig={self.client_config} -serverconfig={self.server_config}')
        if self.noclient:
            command_list.append('-noclient')
        if self.server:
            command_list.append('-server')
        command_list.append(f'-platform={self.platform}')
        if self.server:
            command_list.append(f'-serverplatform={self.server_platform}')

        # Join the command list into a single text string
        command = f'{self.build_batch} ' + ' '.join(command_list)


        return self.start_build_with_command(command)

    def start_build_with_command(self, command: str) -> Optional[subprocess.CompletedProcess[str]]:
        if self.cancel_requested:
            return None

        self.build_status = UATBuildStatus.IN_PROGRESS
        self.start_time = time.time()
        self.last_log_file_path = self._create_new_log_file_path()
        self.write_pipeline_log(f"UAT COMMAND: {command}")
        self.write_pipeline_log(f"UAT OUTPUT: {self.last_log_file_path}")

        if config.fake_build_and_zip:
            if self.print_logs:
                print("FAKE BUILD: ", command)
            if self.last_log_file_path:
                with self.last_log_file_path.open("w", encoding="utf-8") as log_file:
                    log_file.write(f"FAKE BUILD COMMAND:\n{command}\n")
                    log_file.write(f"Simulated duration: {config.fake_build_time_seconds}s\n")
            time.sleep(config.fake_build_time_seconds)
            self.subprocess_result = subprocess.CompletedProcess(args=command, returncode=0)

        elif self.use_fake_directory_build:
            if self.print_logs:
                print("FAKE DIRECTORY BUILD: ", command)
            if self.last_log_file_path:
                with self.last_log_file_path.open("w", encoding="utf-8") as log_file:
                    log_file.write(f"FAKE DIRECTORY BUILD COMMAND:\n{command}\n")
                    log_file.write(f"Simulated duration: {config.fake_build_time_seconds}s\n")
            self._create_fake_directory_build_output()
            time.sleep(config.fake_build_time_seconds)
            self.subprocess_result = subprocess.CompletedProcess(args=command, returncode=0)

        else:

            if self.use_popen_subprocess:
                if self.print_logs:
                    print("START BUILD WITH COMMAND (Popen): ", command)

                with (self.last_log_file_path.open("w", encoding="utf-8") if self.last_log_file_path else open("NUL", "w", encoding="utf-8")) as log_file:
                    log_file.write(f"COMMAND:\n{command}\n\n")
                    self.popen_subprocess = subprocess.Popen(
                        command, 
                        shell=True, 
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        bufsize=1
                    )

                    if self.popen_subprocess.stdout:
                        with self.popen_subprocess.stdout as stdout:
                            for line in stdout:
                                log_file.write(line)
                                self._log_uat_summary_line(line)
                                if self.print_logs:
                                    print(line, end="")

                returncode = self.popen_subprocess.wait()
                self.subprocess_result = subprocess.CompletedProcess(args=command, returncode=returncode)

            else:
                if self.print_logs:
                    print("START BUILD WITH COMMAND (Run): ", command)

                self.subprocess_result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True
                )

                stdout_text = self.subprocess_result.stdout or ""
                stderr_text = self.subprocess_result.stderr or ""
                for line in stdout_text.splitlines():
                    self._log_uat_summary_line(line)
                for line in stderr_text.splitlines():
                    self._log_uat_summary_line(line)

                if self.print_logs and stdout_text:
                    print(stdout_text, end="")
                if self.print_logs and stderr_text:
                    print(stderr_text, end="")

                if self.last_log_file_path:
                    with self.last_log_file_path.open("w", encoding="utf-8") as log_file:
                        log_file.write(f"COMMAND:\n{command}\n\n")
                        if stdout_text:
                            log_file.write("STDOUT:\n")
                            log_file.write(stdout_text)
                            log_file.write("\n")
                        if stderr_text:
                            log_file.write("STDERR:\n")
                            log_file.write(stderr_text)
                            log_file.write("\n")



        # Check the return code
        if self.subprocess_result and self.subprocess_result.returncode == 0:
            self.build_status = UATBuildStatus.SUCCESS
        else:
            if not config.fake_build_and_zip:
                self.build_status = UATBuildStatus.FAILED
            else:
                self.build_status = UATBuildStatus.SUCCESS
        self.end_time = time.time()

        if self.last_log_file_path and self.print_logs:
            print(f"UAT log file saved at: {self.last_log_file_path}")


        return self.subprocess_result

    def _log_uat_summary_line(self, line: str) -> None:
        markers = (
            "COMMAND STARTED", "COMMAND COMPLETED", "command time:",
            "BuildCookRun time:", "AutomationTool executed for",
            "UnrealPak executed in", "Total execution time:",
            "IsIterativeCook=", "Error:",
        )
        if any(marker in line for marker in markers):
            target = "Server" if self.server else "Client"
            self.write_pipeline_log(
                f"UAT {self.target_platform} {self.get_build_mode().value} "
                f"{target}: {line.rstrip()}"
            )
