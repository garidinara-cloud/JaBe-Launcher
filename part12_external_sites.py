import os
import shutil
import zipfile
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QProgressBar, QLabel, QHBoxLayout, QPushButton
from PyQt6.QtCore import QUrl
from PyQt6.QtWebEngineWidgets import QWebEngineView
from part17_universal_deps import UniversalDependencyResolver

class InternalBrowserDialog(QDialog):
    """Встроенный браузер прямо внутри JaBe Launcher для ВСЕХ каталогов Java и Bedrock."""
    def __init__(self, site_name: str, url: str, target_mc_dir: str, mc_version: str = "", loader: str = "fabric", log_cb=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"JaBe Встроенный Каталог — {site_name}")
        self.resize(1140, 740)
        self.target_mc_dir = target_mc_dir
        self.mc_version = mc_version
        self.loader = loader
        self.log_cb = log_cb
        self.imported_count = 0

        layout = QVBoxLayout(self)

        top_bar = QHBoxLayout()
        btn_back = QPushButton("◀ Назад")
        btn_forward = QPushButton("Вперёд ▶")
        btn_reload = QPushButton("↻ Обновить")
        self.status_lbl = QLabel(f"Сайт {site_name} открыт внутри JaBe. Нажмите «Скачать» на нужном моде, карте или аддоне.")

        top_bar.addWidget(btn_back)
        top_bar.addWidget(btn_forward)
        top_bar.addWidget(btn_reload)
        top_bar.addWidget(self.status_lbl, 1)
        layout.addLayout(top_bar)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        self.web = QWebEngineView()
        btn_back.clicked.connect(self.web.back)
        btn_forward.clicked.connect(self.web.forward)
        btn_reload.clicked.connect(self.web.reload)

        self.web.page().profile().downloadRequested.connect(self._on_download_requested)
        self.web.load(QUrl(url))
        layout.addWidget(self.web)

    def _on_download_requested(self, download):
        fname = download.downloadFileName()
        temp_dir = os.path.join(self.target_mc_dir, "_jabe_temp_dl")
        os.makedirs(temp_dir, exist_ok=True)
        temp_path = os.path.join(temp_dir, fname)

        download.setDownloadDirectory(temp_dir)
        download.setDownloadFileName(fname)
        self.progress.setVisible(True)
        self.status_lbl.setText(f"Скачивание внутри лаунчера: {fname}...")

        download.receivedBytesChanged.connect(
            lambda: self.progress.setValue(
                int(download.receivedBytes() * 100 / max(download.totalBytes(), 1))
            )
        )
        download.isFinishedChanged.connect(lambda: self._on_download_finished(temp_path, fname))
        download.accept()

    def _on_download_finished(self, temp_path: str, fname: str):
        self.progress.setVisible(False)
        if not os.path.exists(temp_path):
            return

        ver_suffix = f"_{self.mc_version.replace(' ', '_')}" if self.mc_version else ""
        low = fname.lower()

        if low.endswith((".mcpack", ".mcworld", ".mcaddon", ".mctemplate")):
            if os.name == "nt":
                os.startfile(temp_path)
            if self.log_cb:
                self.log_cb(f"[Bedrock Встроенный Импорт] Аддон/карта импортированы в игру: {fname}")

        elif low.endswith(".jar"):
            dest_dir = os.path.join(self.target_mc_dir, f"mods{ver_suffix}")
            os.makedirs(dest_dir, exist_ok=True)
            final_jar = os.path.join(dest_dir, fname)
            shutil.move(temp_path, final_jar)
            if self.log_cb:
                self.log_cb(f"[Java Встроенный Импорт] Мод установлен в mods{ver_suffix}: {fname}")
            # Универсальная проверка и автозагрузка библиотек для скачанного мода!
            UniversalDependencyResolver.resolve_and_download_for_jar(
                final_jar, dest_dir, self.mc_version, self.loader, self.log_cb
            )

        elif low.endswith(".zip"):
            if ExternalCatalogWatcher._is_world_zip(temp_path):
                saves_dir = os.path.join(self.target_mc_dir, f"saves{ver_suffix}", os.path.splitext(fname)[0])
                os.makedirs(saves_dir, exist_ok=True)
                with zipfile.ZipFile(temp_path, "r") as zf:
                    zf.extractall(saves_dir)
                os.remove(temp_path)
                if self.log_cb:
                    self.log_cb(f"[Встроенный Импорт Карты] Карта распакована в saves{ver_suffix}: {fname}")
            elif ExternalCatalogWatcher._is_resourcepack_zip(temp_path):
                rp_dir = os.path.join(self.target_mc_dir, f"resourcepacks{ver_suffix}")
                os.makedirs(rp_dir, exist_ok=True)
                shutil.move(temp_path, os.path.join(rp_dir, fname))
                if self.log_cb:
                    self.log_cb(f"[Встроенный Импорт Ресурспака] Установлен: {fname}")
            else:
                packs_dir = os.path.join(self.target_mc_dir, "modpacks")
                os.makedirs(packs_dir, exist_ok=True)
                shutil.move(temp_path, os.path.join(packs_dir, fname))
                if self.log_cb:
                    self.log_cb(f"[Встроенный Импорт Архива] Перенесён в modpacks: {fname}")

        self.imported_count += 1
        self.status_lbl.setText(f"Готово! «{fname}» и все его библиотеки установлены в сборку.")

class ExternalCatalogWatcher:
    @staticmethod
    def _is_world_zip(zip_path: str) -> bool:
        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                return any(name.endswith("level.dat") for name in zf.namelist())
        except Exception:
            return False

    @staticmethod
    def _is_resourcepack_zip(zip_path: str) -> bool:
        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                return any(name.endswith("pack.mcmeta") for name in zf.namelist())
        except Exception:
            return False

    @classmethod
    def process_file_list(cls, downloads_dir: str, filenames: list[str], target_mc_dir: str, mc_version: str = "", log_cb=None) -> int:
        return 0

    @classmethod
    def open_catalog_and_import(cls, parent, site_name: str, url: str, target_mc_dir: str, mc_version: str = "", log_cb=None, auto_mode: bool = False, loader: str = "fabric") -> int:
        dlg = InternalBrowserDialog(site_name, url, target_mc_dir, mc_version, loader, log_cb, parent)
        dlg.exec()
        return dlg.imported_count
