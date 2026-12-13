import os
import time
import subprocess
import webbrowser
from PyQt6.QtWidgets import QMessageBox
from part01_config import RECORDS_DIR
from part08_recorder import SpeedrunScreenRecorder

class BedrockManager:
    MS_STORE_URI = "ms-windows-store://pdp/?ProductId=9NBLGGH2JHXJ"
    SPEEDRUN_BEDROCK_URL = "https://speedrun.com"

    @staticmethod
    def is_supported() -> bool:
        return os.name == "nt"

    @staticmethod
    def check_updates():
        if BedrockManager.is_supported():
            webbrowser.open(BedrockManager.MS_STORE_URI)

    @staticmethod
    def import_addon_file(file_path: str) -> bool:
        if not BedrockManager.is_supported() or not os.path.exists(file_path):
            return False
        if file_path.lower().endswith((".mcpack", ".mcworld", ".mcaddon", ".mctemplate")):
            os.startfile(file_path)
            return True
        return False

    @staticmethod
    def launch_bedrock(parent, settings: dict, is_speedrun: bool = False):
        if not BedrockManager.is_supported():
            QMessageBox.warning(
                parent, "Только Windows 10/11",
                "Официальный Minecraft Bedrock Edition на ПК поддерживается только в Windows 10/11."
            )
            return

        recorder = None
        video_path = ""

        if is_speedrun:
            video_path = os.path.join(RECORDS_DIR, f"bedrock_sr_{int(time.time())}.mp4")
            recorder = SpeedrunScreenRecorder(video_path, settings.get("speedrun_fps", 60))
            recorder.start()

        # Запуск установленной лицензионной версии Minecraft Bedrock без выбора версии
        subprocess.Popen(["explorer.exe", "minecraft://"])

        if recorder:
            QMessageBox.information(
                parent, "Спидран Bedrock запущен",
                "Идёт запись экрана в высоком качестве!\n\n"
                "Нажмите «ОК» сразу после завершения забега и закрытия игры."
            )
            duration = recorder.stop_recording()

            reply = QMessageBox.question(
                parent, "Спидран Bedrock завершён!",
                f"Время забега: {duration} сек.\n"
                f"Видео сохранено:\n{video_path}\n\n"
                "Открыть Speedrun.com (Minecraft Bedrock) для отправки результата?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                webbrowser.open(BedrockManager.SPEEDRUN_BEDROCK_URL)
