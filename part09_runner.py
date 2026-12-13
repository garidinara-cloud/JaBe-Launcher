import os
import time
import shutil
import subprocess
import minecraft_launcher_lib as mclib
from PyQt6.QtCore import QThread, pyqtSignal

from part01_config import RECORDS_DIR
from part06_java_repair import JavaRepairManager
from part07_loaders import ModLoaderManager
from part08_recorder import SpeedrunScreenRecorder

class JavaGameRunner(QThread):
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(bool, str, float, list)

    def __init__(self, instance: dict, account: dict, settings: dict, is_speedrun: bool = False):
        super().__init__()
        self.instance = instance
        self.account = account
        self.settings = settings
        self.is_speedrun = is_speedrun

    @staticmethod
    def get_installed_mods(mc_dir: str) -> list[str]:
        mods_dir = os.path.join(mc_dir, "mods")
        if not os.path.exists(mods_dir):
            return []
        return sorted([f for f in os.listdir(mods_dir) if f.endswith(".jar")])

    @staticmethod
    def _find_best_java(mc_dir: str, configured_java: str) -> str:
        # 1. Если пользователь вручную указал конкретный существующий путь к javaw.exe
        if configured_java and configured_java != "java" and os.path.exists(configured_java):
            return configured_java

        # 2. Ищем встроенную Java от Mojang, которую лаунчер только что скачал в папку runtime
        runtime_dir = os.path.join(mc_dir, "runtime")
        if os.path.exists(runtime_dir):
            for root, _, files in os.walk(runtime_dir):
                if "javaw.exe" in files:
                    return os.path.join(root, "javaw.exe")
                if "java.exe" in files:
                    return os.path.join(root, "java.exe")

        # 3. Ищем Java в системе (PATH или Program Files)
        sys_java = shutil.which("javaw") or shutil.which("java")
        if sys_java:
            return sys_java

        found = JavaRepairManager.find_java_installations()
        for path in found:
            if os.path.exists(path):
                return path

        return configured_java

    def run(self):
        mc_dir = self.instance["mc_path"]
        mc_version = self.instance["mc_version"]
        loader = self.instance.get("loader", "vanilla")
        mods_list = self.get_installed_mods(mc_dir)

        recorder = None
        video_path = ""
        duration = 0.0

        try:
            # 1. Проверка и починка битых файлов клиента + автоскачивание нужной Java в runtime
            JavaRepairManager.verify_and_repair_files(mc_version, mc_dir, self.log_signal.emit)

            # 2. Установка/проверка загрузчика модов
            launch_version = ModLoaderManager.install_loader(mc_version, mc_dir, loader, self.log_signal.emit)

            # 3. Определяем точный путь до javaw.exe
            java_exec = self._find_best_java(mc_dir, self.settings.get("java_path", "java"))
            self.log_signal.emit(f"[JaBe] Используется Java: {java_exec}")

            # 4. Запуск записи экрана для спидрана
            if self.is_speedrun:
                safe_inst = self.instance["name"].replace(" ", "_")
                video_path = os.path.join(RECORDS_DIR, f"java_sr_{safe_inst}_{int(time.time())}.mp4")
                recorder = SpeedrunScreenRecorder(video_path, self.settings.get("speedrun_fps", 60))
                recorder.start()
                self.log_signal.emit(f"[JaBe Speedrun] Запись экрана начата -> {video_path}")

            # 5. Сборка параметров запуска
            min_ram = self.settings.get("min_ram_mb", 1024)
            max_ram = self.settings.get("max_ram_mb", 4096)
            extra_jvm = [arg for arg in self.settings.get("jvm_args", "").split() if arg]

            jvm_args = [f"-Xms{min_ram}M", f"-Xmx{max_ram}M"] + extra_jvm

            options = {
                "username": self.account["name"],
                "uuid": self.account["id"],
                "token": self.account["access_token"],
                "executablePath": java_exec,
                "jvmArguments": jvm_args,
                "customResolution": True,
                "resolutionWidth": str(self.settings.get("window_width", 1280)),
                "resolutionHeight": str(self.settings.get("window_height", 720))
            }

            command = mclib.command.get_minecraft_command(launch_version, mc_dir, options)
            self.log_signal.emit(f"[JaBe] Запуск {launch_version} для лицензионного игрока {self.account['name']}...")

            creation_flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            process = subprocess.Popen(
                command,
                cwd=mc_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=creation_flags
            )

            for line in process.stdout:
                self.log_signal.emit(line.rstrip())

            process.wait()

            if recorder:
                duration = recorder.stop_recording()
                self.log_signal.emit(f"[JaBe Speedrun] Запись остановлена. Длительность: {duration} сек.")

            self.finished_signal.emit(self.is_speedrun, video_path, duration, mods_list)

        except Exception as e:
            if recorder:
                recorder.stop_recording()
            self.log_signal.emit(f"[ОШИБКА ЗАПУСКА] {e}")
            self.finished_signal.emit(False, "", 0.0, mods_list)
