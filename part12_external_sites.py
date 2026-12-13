import os
import json
import shutil
import zipfile
import webbrowser
import requests
from PyQt6.QtWidgets import QMessageBox, QInputDialog
from part05_instances import InstanceManager
from part10_bedrock import BedrockManager

class ExternalCatalogWatcher:
    @staticmethod
    def get_downloads_dir() -> str:
        return os.path.join(os.path.expanduser("~"), "Downloads")

    @classmethod
    def open_catalog_and_import(cls, parent, site_name: str, url: str, mc_dir: str, log_cb=None) -> int:
        downloads_dir = cls.get_downloads_dir()
        before_files = set(os.listdir(downloads_dir)) if os.path.exists(downloads_dir) else set()

        webbrowser.open(url)
        if log_cb:
            log_cb(f"[Каталог] Открыт сайт {site_name}: {url}")

        QMessageBox.information(
            parent, f"Загрузка из {site_name}",
            f"Сайт «{site_name}» открыт в браузере.\n\n"
            "1. Скачайте нужный мод, сборку (например, RLCraft), карту или аддон.\n"
            "2. Дождитесь окончания загрузки в браузере.\n"
            "3. Нажмите «ОК» — JaBe автоматически установит файлы!"
        )

        if not os.path.exists(downloads_dir):
            return 0

        after_files = set(os.listdir(downloads_dir))
        new_files = sorted(list(after_files - before_files))
        imported_count = 0

        for fname in new_files:
            if fname.endswith((".crdownload", ".part", ".tmp")):
                continue

            src_path = os.path.join(downloads_dir, fname)
            if not os.path.isfile(src_path):
                continue

            lower_name = fname.lower()

            # 1. Одиночные Java-моды (.jar)
            if lower_name.endswith(".jar"):
                mods_dir = os.path.join(mc_dir, "mods")
                os.makedirs(mods_dir, exist_ok=True)
                shutil.move(src_path, os.path.join(mods_dir, fname))
                imported_count += 1
                if log_cb:
                    log_cb(f"[Автоперенос] Мод {fname} перемещён в папку mods.")

            # 2. Bedrock аддоны и карты
            elif lower_name.endswith((".mcpack", ".mcworld", ".mcaddon", ".mctemplate")):
                if BedrockManager.import_addon_file(src_path):
                    imported_count += 1
                    if log_cb:
                        log_cb(f"[Bedrock] Файл {fname} импортирован в Minecraft Bedrock.")

            # 3. Модпаки Modrinth (.mrpack)
            elif lower_name.endswith(".mrpack"):
                if cls._install_mrpack(src_path, fname, log_cb):
                    imported_count += 1

            # 4. Архивы (.zip) — Сборка (RLCraft и др.), Ресурспак или Карта
            elif lower_name.endswith(".zip"):
                choice, ok = QInputDialog.getItem(
                    parent, "Определение типа архива",
                    f"Что представляет собой скачанный архив «{fname}»?",
                    [
                        "Сборка / Модпак (RLCraft, CurseForge, FTB, Technic)",
                        "Ресурспак / Шейдеры (resourcepacks)",
                        "Карта / Мир (распаковать в saves)"
                    ],
                    0, False
                )
                if ok:
                    if "Сборка" in choice:
                        if cls._install_zip_modpack(src_path, fname, log_cb):
                            imported_count += 1
                    elif "resourcepacks" in choice:
                        rp_dir = os.path.join(mc_dir, "resourcepacks")
                        os.makedirs(rp_dir, exist_ok=True)
                        shutil.move(src_path, os.path.join(rp_dir, fname))
                        imported_count += 1
                        if log_cb:
                            log_cb(f"[Автоперенос] Архив {fname} перемещён в resourcepacks.")
                    else:
                        saves_dir = os.path.join(mc_dir, "saves")
                        os.makedirs(saves_dir, exist_ok=True)
                        with zipfile.ZipFile(src_path, "r") as zf:
                            zf.extractall(saves_dir)
                        os.remove(src_path)
                        imported_count += 1
                        if log_cb:
                            log_cb(f"[Автоперенос] Карта {fname} распакована в saves.")

        if imported_count and hasattr(parent, "refresh_instances"):
            parent.refresh_instances()

        return imported_count

    @staticmethod
    def _install_zip_modpack(zip_path: str, fname: str, log_cb=None) -> bool:
        pack_name = os.path.splitext(fname)[0]
        mc_version = "1.20.1"
        loader = "forge"

        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()
            # Читаем manifest.json (стандарт CurseForge / RLCraft)
            if "manifest.json" in names:
                manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                pack_name = manifest.get("name", pack_name)
                mc_info = manifest.get("minecraft", {})
                mc_version = mc_info.get("version", mc_version)
                loaders = mc_info.get("modLoaders", [])
                if loaders:
                    lid = loaders[0].get("id", "").lower()
                    for cand in ("neoforge", "forge", "fabric", "quilt"):
                        if cand in lid:
                            loader = cand
                            break

            if log_cb:
                log_cb(f"[Модпак] Создание сборки «{pack_name}» ({mc_version} | {loader})...")

            inst = InstanceManager.create_instance(pack_name, mc_version, loader)
            target_mc = inst["mc_path"]

            # Распаковка папки overrides (моды, конфиги, скрипты) или корня архива
            has_overrides = any(n.startswith("overrides/") for n in names)
            for member in zf.infolist():
                if member.is_dir():
                    continue
                if has_overrides:
                    if member.filename.startswith("overrides/"):
                        rel = member.filename[len("overrides/"):]
                        if not rel:
                            continue
                        dest = os.path.join(target_mc, rel)
                        os.makedirs(os.path.dirname(dest), exist_ok=True)
                        with zf.open(member) as src, open(dest, "wb") as dst:
                            shutil.copyfileobj(src, dst)
                elif member.filename not in ("manifest.json", "modlist.html"):
                    dest = os.path.join(target_mc, member.filename)
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with zf.open(member) as src, open(dest, "wb") as dst:
                        shutil.copyfileobj(src, dst)

        os.remove(zip_path)
        if log_cb:
            log_cb(f"[Модпак] Сборка «{pack_name}» готова! Выберите её в списке и нажмите «Играть».")
        return True

    @staticmethod
    def _install_mrpack(mrpack_path: str, fname: str, log_cb=None) -> bool:
        pack_name = os.path.splitext(fname)[0]
        mc_version = "1.20.1"
        loader = "fabric"

        with zipfile.ZipFile(mrpack_path, "r") as zf:
            index = json.loads(zf.read("modrinth.index.json").decode("utf-8"))
            pack_name = index.get("name", pack_name)
            deps = index.get("dependencies", {})
            mc_version = deps.get("minecraft", mc_version)
            if "fabric-loader" in deps:
                loader = "fabric"
            elif "quilt-loader" in deps:
                loader = "quilt"
            elif "neoforge" in deps:
                loader = "neoforge"
            elif "forge" in deps:
                loader = "forge"

            inst = InstanceManager.create_instance(pack_name, mc_version, loader)
            target_mc = inst["mc_path"]

            # Скачивание всех модов, указанных в .mrpack
            for f_entry in index.get("files", []):
                rel_path = f_entry["path"]
                dl_urls = f_entry.get("downloads", [])
                if dl_urls:
                    dest = os.path.join(target_mc, rel_path)
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    if log_cb:
                        log_cb(f"[Modpack] Загрузка {os.path.basename(rel_path)}...")
                    data = requests.get(dl_urls[0], timeout=25).content
                    with open(dest, "wb") as out_f:
                        out_f.write(data)

            # Распаковка overrides
            for member in zf.infolist():
                if not member.is_dir() and member.filename.startswith("overrides/"):
                    rel = member.filename[len("overrides/"):]
                    if rel:
                        dest = os.path.join(target_mc, rel)
                        os.makedirs(os.path.dirname(dest), exist_ok=True)
                        with zf.open(member) as src, open(dest, "wb") as dst:
                            shutil.copyfileobj(src, dst)

        os.remove(mrpack_path)
        if log_cb:
            log_cb(f"[Modpack] Сборка «{pack_name}» полностью установлена!")
        return True
