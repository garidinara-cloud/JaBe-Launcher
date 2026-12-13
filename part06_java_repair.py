import os
import shutil
import minecraft_launcher_lib as mclib

class JavaRepairManager:
    _cached_all_versions = None
    _cached_release_versions = None

    @staticmethod
    def find_java_installations() -> list[str]:
        found = []
        sys_java = shutil.which("java")
        if sys_java:
            found.append(sys_java)

        if os.name == "nt":
            search_roots = [
                r"C:\Program Files\Java",
                r"C:\Program Files\Eclipse Adoptium",
                r"C:\Program Files\Microsoft",
                r"C:\Program Files (x86)\Java"
            ]
            for root in search_roots:
                if os.path.exists(root):
                    for folder in os.listdir(root):
                        exe_path = os.path.join(root, folder, "bin", "javaw.exe")
                        if os.path.exists(exe_path) and exe_path not in found:
                            found.append(exe_path)

        return found if found else ["java"]

    @classmethod
    def get_all_versions(cls, include_snapshots: bool = False) -> list[str]:
        if include_snapshots:
            if cls._cached_all_versions is None:
                version_list = mclib.utils.get_version_list()
                cls._cached_all_versions = [v["id"] for v in version_list]
            return cls._cached_all_versions
        else:
            if cls._cached_release_versions is None:
                version_list = mclib.utils.get_version_list()
                cls._cached_release_versions = [v["id"] for v in version_list if v["type"] == "release"]
            return cls._cached_release_versions

    @staticmethod
    def verify_and_repair_files(mc_version: str, mc_dir: str, log_callback=None):
        cb = {
            "setStatus": lambda text: log_callback(f"[Проверка файлов] {text}") if log_callback else None,
            "setProgress": lambda val: None,
            "setMax": lambda val: None
        }
        if log_callback:
            log_callback(f"[JaBe] Запуск глубокой проверки и починки файлов для версии {mc_version}...")

        mclib.install.install_minecraft_version(mc_version, mc_dir, callback=cb)

        if log_callback:
            log_callback(f"[JaBe] Проверка завершена. Все файлы версии {mc_version} исправны!")
