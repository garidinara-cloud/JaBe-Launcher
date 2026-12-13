import os
import shutil
import zipfile
import subprocess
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
    def delete_corrupted_files(mc_dir: str, log_callback=None) -> int:
        removed_count = 0
        # 1. Проверка и удаление битых .jar / .json файлов в libraries и versions
        for sub in ("libraries", "versions"):
            target_dir = os.path.join(mc_dir, sub)
            if not os.path.exists(target_dir):
                continue
            for root, _, files in os.walk(target_dir):
                for fname in files:
                    fpath = os.path.join(root, fname)
                    is_broken = False
                    if os.path.getsize(fpath) == 0:
                        is_broken = True
                    elif fname.endswith(".jar"):
                        try:
                            with zipfile.ZipFile(fpath, "r") as zf:
                                if zf.testzip() is not None:
                                    is_broken = True
                        except Exception:
                            is_broken = True
                    if is_broken:
                        try:
                            os.remove(fpath)
                            removed_count += 1
                            if log_callback:
                                log_callback(f"[Удаление битых] Удалён повреждённый файл: {fname}")
                        except Exception:
                            pass

        # 2. Проверка встроенной Java
        runtime_dir = os.path.join(mc_dir, "runtime")
        if os.path.exists(runtime_dir):
            for root, _, files in os.walk(runtime_dir):
                if "java.exe" in files or "javaw.exe" in files:
                    exe_name = "java.exe" if "java.exe" in files else "javaw.exe"
                    exe_path = os.path.join(root, exe_name)
                    try:
                        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                        res = subprocess.run([exe_path, "-version"], capture_output=True, timeout=10, creationflags=flags)
                        if res.returncode != 0:
                            raise RuntimeError("Java error")
                    except Exception:
                        shutil.rmtree(runtime_dir, ignore_errors=True)
                        removed_count += 1
                        if log_callback:
                            log_callback("[Удаление битых] Удалена сломанная папка runtime (Java).")
                        break

        if log_callback:
            log_callback(f"[JaBe] Очистка завершена. Удалено битых объектов: {removed_count}")
        return removed_count

    @classmethod
    def verify_and_repair_files(cls, mc_version: str, mc_dir: str, log_callback=None):
        cb = {
            "setStatus": lambda text: log_callback(f"[Проверка файлов] {text}") if log_callback else None,
            "setProgress": lambda val: None,
            "setMax": lambda val: None
        }
        if log_callback:
            log_callback(f"[JaBe] Запуск проверки и докачки файлов для версии {mc_version}...")

        cls.delete_corrupted_files(mc_dir, log_callback)
        mclib.install.install_minecraft_version(mc_version, mc_dir, callback=cb)

        if log_callback:
            log_callback(f"[JaBe] Проверка завершена. Все файлы для {mc_version} исправны!")
