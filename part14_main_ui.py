import os
import shutil
import zipfile
import webbrowser
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QToolBar, QListWidget,
    QListWidgetItem, QPushButton, QLabel, QMessageBox, QInputDialog,
    QCheckBox, QTabWidget, QLineEdit, QTextEdit, QFrame, QComboBox, QFileDialog
)
from PyQt6.QtGui import QAction, QIcon, QPixmap
from PyQt6.QtCore import Qt, QSize

from part01_config import APP_TITLE, JAVA_CATALOGS, BEDROCK_CATALOGS, load_settings
from part03_icon import get_jabe_icon
from part04_auth import AuthManager
from part05_instances import InstanceManager
from part06_java_repair import JavaRepairManager
from part07_loaders import ModLoaderManager
from part09_runner import JavaGameRunner
from part10_bedrock import BedrockManager
from part11_modrinth import ModrinthAPI
from part12_external_sites import ExternalCatalogWatcher
from part13_settings_ui import PrismSettingsDialog
from part16_bg_watcher import BackgroundDownloadsWatcher

class JaBeMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(QIcon(get_jabe_icon()))
        self.resize(1120, 700)

        self.settings = load_settings()
        self.auth = AuthManager()
        self.instances_cache = []
        self.modrinth_hits = []

        self.init_toolbar()
        self.init_central_layout()
        self.refresh_instances()
        self.update_account_ui()
        self.bg_watcher = BackgroundDownloadsWatcher(self)

    def init_toolbar(self):
        tb = QToolBar("Инструменты")
        tb.setMovable(False)
        self.addToolBar(tb)

        act_add = QAction("+ Добавить сборку", self)
        act_add.triggered.connect(self.create_instance_dialog)
        tb.addAction(act_add)

        act_settings = QAction("⚙ Настройки", self)
        act_settings.triggered.connect(self.open_settings)
        tb.addAction(act_settings)

        act_bedrock = QAction("▶ Bedrock Edition", self)
        act_bedrock.triggered.connect(self.launch_bedrock_mode)
        tb.addAction(act_bedrock)

        act_bd_upd = QAction("↻ Обновить Bedrock", self)
        act_bd_upd.triggered.connect(BedrockManager.check_updates)
        tb.addAction(act_bd_upd)

        tb.addSeparator()

        self.lbl_avatar = QLabel()
        self.lbl_avatar.setFixedSize(28, 28)
        tb.addWidget(self.lbl_avatar)

        self.lbl_account = QLabel("Аккаунт: Не выполнен вход (Требуется лицензия)")
        tb.addWidget(self.lbl_account)

        act_login = QAction("Войти Microsoft", self)
        act_login.triggered.connect(self.handle_login)
        tb.addAction(act_login)

    def init_central_layout(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs, 4)

        self.list_instances = QListWidget()
        self.list_instances.setViewMode(QListWidget.ViewMode.IconMode)
        self.list_instances.setIconSize(QSize(64, 64))
        self.list_instances.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list_instances.setSpacing(10)
        self.list_instances.itemDoubleClicked.connect(self.play_selected_instance)
        self.tabs.addTab(self.list_instances, "Сборки / Инстансы")

        self.tabs.addTab(self.build_catalogs_tab(), "Моды / Сборки / Карты")

        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.tabs.addTab(self.console, "Консоль игры")

        side_frame = QFrame()
        side_frame.setObjectName("SidePanel")
        side_layout = QVBoxLayout(side_frame)

        self.chk_speedrun = QCheckBox("Режим Спидрана\n(Запись + проверка модов)")
        self.chk_speedrun.setVisible(self.settings.get("show_speedrun_ui", True))
        side_layout.addWidget(self.chk_speedrun)

        btn_play = QPushButton("Играть")
        btn_play.setObjectName("LaunchBtn")
        btn_play.clicked.connect(self.play_selected_instance)
        side_layout.addWidget(btn_play)

        btn_repair = QPushButton("Починить битые файлы")
        btn_repair.clicked.connect(self.repair_selected_instance)
        side_layout.addWidget(btn_repair)

        btn_del_broken = QPushButton("Удалить повреждённые файлы")
        btn_del_broken.clicked.connect(self.delete_broken_files_ui)
        side_layout.addWidget(btn_del_broken)

        btn_folder = QPushButton("Открыть папку сборки")
        btn_folder.clicked.connect(self.open_selected_folder)
        side_layout.addWidget(btn_folder)

        btn_dup = QPushButton("Копировать сборку")
        btn_dup.clicked.connect(self.duplicate_selected_instance)
        side_layout.addWidget(btn_dup)

        btn_del = QPushButton("Удалить сборку")
        btn_del.clicked.connect(self.delete_selected_instance)
        side_layout.addWidget(btn_del)

        side_layout.addStretch()
        main_layout.addWidget(side_frame, 1)

    def build_catalogs_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        search_row = QHBoxLayout()
        self.combo_source = QComboBox()
        self.combo_source.addItems(["Modrinth", "Hangar", "Spiget (Spigot)", "GitHub"])

        self.combo_type = QComboBox()
        self.combo_type.addItems(["mod", "modpack", "datapack", "resourcepack", "shader"])

        self.edit_search = QLineEdit()
        self.edit_search.setPlaceholderText("Прямой поиск и установка прямо в лаунчере (без браузера)...")
        self.edit_search.returnPressed.connect(self.search_modrinth)

        btn_search = QPushButton("Найти")
        btn_search.clicked.connect(self.search_modrinth)

        btn_add_lib = QPushButton("+ Добавить библиотеку / файл")
        btn_add_lib.clicked.connect(self.manual_add_library)

        search_row.addWidget(self.combo_source)
        search_row.addWidget(self.combo_type)
        search_row.addWidget(self.edit_search)
        search_row.addWidget(btn_search)
        search_row.addWidget(btn_add_lib)
        layout.addLayout(search_row)

        self.list_modrinth = QListWidget()
        self.list_modrinth.itemDoubleClicked.connect(self.install_modrinth_project)
        layout.addWidget(self.list_modrinth)

        layout.addWidget(QLabel("Сложные Java каталоги (открываются в браузере + автоперенос из Загрузок):"))
        hard_java = {k: v for k, v in JAVA_CATALOGS.items() if k not in ("Hangar", "SpigotMC", "GitHub")}
        java_row1 = QHBoxLayout()
        for name, url in list(hard_java.items())[:4]:
            b = QPushButton(name)
            b.clicked.connect(lambda _, n=name, u=url: self.open_external_site(n, u))
            java_row1.addWidget(b)
        layout.addLayout(java_row1)

        java_row2 = QHBoxLayout()
        for name, url in list(hard_java.items())[4:]:
            b = QPushButton(name)
            b.clicked.connect(lambda _, n=name, u=url: self.open_external_site(n, u))
            java_row2.addWidget(b)
        layout.addLayout(java_row2)

        layout.addWidget(QLabel("Bedrock каталоги (автоимпорт .mcpack / .mcworld):"))
        bd_row = QHBoxLayout()
        for name, url in BEDROCK_CATALOGS.items():
            b = QPushButton(name)
            b.clicked.connect(lambda _, n=name, u=url: self.open_external_site(n, u))
            bd_row.addWidget(b)
        layout.addLayout(bd_row)

        return tab
    def handle_login(self):
        acc = self.auth.login(self)
        if acc:
            self.update_account_ui()

    def update_account_ui(self):
        if self.auth.account:
            name = self.auth.account["name"]
            uuid = self.auth.account["id"]
            self.lbl_account.setText(f"Лицензия: {name}")
            avatar = self.auth.fetch_avatar(uuid)
            if avatar:
                self.lbl_avatar.setPixmap(QPixmap(avatar).scaled(28, 28, Qt.AspectRatioMode.KeepAspectRatio))

    def refresh_instances(self):
        self.list_instances.clear()
        self.instances_cache = InstanceManager.list_instances()
        for inst in self.instances_cache:
            item = QListWidgetItem(QIcon(inst["icon"]), f"{inst['name']}\n{inst['mc_version']} ({inst['loader']})")
            self.list_instances.addItem(item)

    def get_selected_instance(self) -> dict | None:
        row = self.list_instances.currentRow()
        if row < 0 or row >= len(self.instances_cache):
            return None
        return self.instances_cache[row]

    def create_instance_dialog(self):
        name, ok = QInputDialog.getText(self, "Новая сборка", "Введите название сборки:")
        if not ok or not name.strip():
            return

        show_snaps = self.settings.get("show_snapshots", True)
        versions = JavaRepairManager.get_all_versions(include_snapshots=show_snaps)
        ver, ok = QInputDialog.getItem(self, "Версия Minecraft", "Выберите версию:", versions, 0, False)
        if not ok:
            return

        loader, ok = QInputDialog.getItem(
            self, "Загрузчик модов", "Выберите ядро:", ModLoaderManager.SUPPORTED_LOADERS, 0, False
        )
        if ok:
            InstanceManager.create_instance(name, ver, loader)
            self.refresh_instances()

    def duplicate_selected_instance(self):
        inst = self.get_selected_instance()
        if not inst:
            return
        new_name, ok = QInputDialog.getText(self, "Копия сборки", "Новое название:", text=f"{inst['name']}_copy")
        if ok and new_name.strip():
            InstanceManager.duplicate_instance(inst["name"], new_name.strip())
            self.refresh_instances()

    def delete_selected_instance(self):
        inst = self.get_selected_instance()
        if not inst:
            return
        if QMessageBox.question(self, "Удаление", f"Удалить сборку «{inst['name']}»?") == QMessageBox.StandardButton.Yes:
            InstanceManager.delete_instance(inst["name"])
            self.refresh_instances()

    def open_selected_folder(self):
        inst = self.get_selected_instance()
        if inst and os.name == "nt":
            os.startfile(inst["mc_path"])

    def repair_selected_instance(self):
        inst = self.get_selected_instance()
        if not inst:
            QMessageBox.information(self, "Выбор сборки", "Сначала выберите сборку в списке.")
            return
        self.tabs.setCurrentWidget(self.console)
        JavaRepairManager.verify_and_repair_files(inst["mc_version"], inst["mc_path"], self.console.append)
        QMessageBox.information(self, "Починка завершена", "Все битые файлы проверены и восстановлены!")

    def delete_broken_files_ui(self):
        inst = self.get_selected_instance()
        if not inst:
            QMessageBox.information(self, "Выбор сборки", "Сначала выберите сборку в списке.")
            return
        self.tabs.setCurrentWidget(self.console)
        count = JavaRepairManager.delete_corrupted_files(inst["mc_path"], self.console.append)
        QMessageBox.information(self, "Очистка завершена", f"Удалено повреждённых файлов: {count}.\nНажмите «Играть», чтобы скачать их заново.")
    def manual_add_library(self):
        inst = self.get_selected_instance()
        if not inst:
            QMessageBox.warning(self, "Выбор сборки", "Сначала выберите сборку на первой вкладке!")
            return
        files, _ = QFileDialog.getOpenFileNames(
            self, "Выберите библиотеку (.jar), мод или карту (.zip)", "",
            "Файлы Minecraft (*.jar *.zip *.mcpack *.mcworld);;Все файлы (*.*)"
        )
        if not files:
            return

        ver_suffix = f"_{inst['mc_version'].replace(' ', '_')}"
        for fpath in files:
            fname = os.path.basename(fpath)
            low = fname.lower()
            if low.endswith(".zip") and ExternalCatalogWatcher._is_world_zip(fpath):
                saves_dir = os.path.join(inst["mc_path"], f"saves{ver_suffix}", os.path.splitext(fname)[0])
                os.makedirs(saves_dir, exist_ok=True)
                with zipfile.ZipFile(fpath, "r") as zf:
                    zf.extractall(saves_dir)
                self.console.append(f"[Карта добавлена] {fname} -> saves{ver_suffix}")
            elif low.endswith(".zip") and ExternalCatalogWatcher._is_resourcepack_zip(fpath):
                rp_dir = os.path.join(inst["mc_path"], f"resourcepacks{ver_suffix}")
                os.makedirs(rp_dir, exist_ok=True)
                shutil.copy2(fpath, os.path.join(rp_dir, fname))
                self.console.append(f"[Ресурспак добавлен] {fname} -> resourcepacks{ver_suffix}")
            else:
                mods_dir = os.path.join(inst["mc_path"], f"mods{ver_suffix}")
                os.makedirs(mods_dir, exist_ok=True)
                shutil.copy2(fpath, os.path.join(mods_dir, fname))
                self.console.append(f"[Библиотека / Мод добавлен] {fname} -> mods{ver_suffix}")

        QMessageBox.information(self, "Готово", f"Успешно добавлено файлов в сборку ({inst['mc_version']}): {len(files)}")

    def play_selected_instance(self):
        if not self.auth.account:
            QMessageBox.warning(self, "Только лицензия", "JaBe работает только с лицензией Microsoft. Нажмите «Войти Microsoft».")
            return

        inst = self.get_selected_instance()
        if not inst:
            QMessageBox.information(self, "Нет сборки", "Нажмите «+ Добавить сборку» в верхнем меню.")
            return

        is_sr = self.chk_speedrun.isVisible() and self.chk_speedrun.isChecked()

        if is_sr:
            show_snaps = self.settings.get("show_snapshots", True)
            versions = JavaRepairManager.get_all_versions(include_snapshots=show_snaps)[:50]
            chosen_ver, ok = QInputDialog.getItem(
                self, "Спидран: Подтверждение версии",
                "Выберите версию Minecraft для забега:", versions, 0, False
            )
            if not ok:
                return
            inst = inst.copy()
            inst["mc_version"] = chosen_ver

            mods = JavaGameRunner.get_installed_mods(inst["mc_path"], inst["mc_version"])
            mods_text = "\n".join(mods) if mods else "Моды отсутствуют (чистая Ванилла)"
            confirm = QMessageBox.question(
                self, "Спидран: Проверка модов перед запуском",
                f"Обнаруженные моды для версии {inst['mc_version']}:\n\n{mods_text}\n\nНачать забег и запись экрана?"
            )
            if confirm != QMessageBox.StandardButton.Yes:
                return

        self.tabs.setCurrentWidget(self.console)
        self.runner = JavaGameRunner(inst, self.auth.account, self.settings, is_sr)
        self.runner.log_signal.connect(self.console.append)
        self.runner.finished_signal.connect(self.on_java_finished)
        self.runner.start()

    def on_java_finished(self, was_speedrun: bool, video_path: str, duration: float, mods: list):
        if was_speedrun and video_path:
            reply = QMessageBox.question(
                self, "Спидран завершён!",
                f"Время забега: {duration} сек.\n"
                f"Запись сохранена:\n{video_path}\n\n"
                "Открыть сайт Speedrun.com для публикации рекорда?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                webbrowser.open("https://speedrun.com")

    def launch_bedrock_mode(self):
        is_sr = self.chk_speedrun.isVisible() and self.chk_speedrun.isChecked()
        BedrockManager.launch_bedrock(self, self.settings, is_sr)

    def search_modrinth(self):
        query = self.edit_search.text().strip()
        if not query:
            return
        self.list_modrinth.clear()
        source = self.combo_source.currentText()
        ptype = self.combo_type.currentText()
        self.modrinth_hits = ModrinthAPI.search_multi(source, query, ptype)
        for hit in self.modrinth_hits:
            self.list_modrinth.addItem(f"[{hit['source']}] {hit['title']} — {hit['desc']}")

    def install_modrinth_project(self, item):
        inst = self.get_selected_instance()
        mc_ver = inst["mc_version"] if inst else ""
        loader = inst["loader"] if inst else "fabric"
        mc_dir = inst["mc_path"] if inst else ""

        hit = self.modrinth_hits[self.list_modrinth.row(item)]
        self.tabs.setCurrentWidget(self.console)
        ok = ModrinthAPI.install_item(hit, mc_ver, loader, mc_dir, self.console.append, self)
        if ok:
            QMessageBox.information(self, "Установлено", f"«{hit['title']}» ({hit['source']}) и все библиотеки установлены!")

    def open_external_site(self, site_name: str, url: str):
        inst = self.get_selected_instance()
        mc_dir = inst["mc_path"] if inst else os.path.expanduser("~")
        mc_ver = inst["mc_version"] if inst else ""
        auto_mode = not self.settings.get("import_only_from_buttons", True)
        count = ExternalCatalogWatcher.open_catalog_and_import(
            self, site_name, url, mc_dir, mc_ver, self.console.append, auto_mode
        )
        self.bg_watcher.sync_now()
        if count:
            QMessageBox.information(self, "Автоимпорт", f"Тихо перенесено, распаковано и очищено из Загрузок: {count}")

    def open_settings(self):
        dlg = PrismSettingsDialog(self)
        if dlg.exec():
            self.settings = dlg.settings
            show_sr = self.settings.get("show_speedrun_ui", True)
            self.chk_speedrun.setVisible(show_sr)
            if not show_sr:
                self.chk_speedrun.setChecked(False)
            self.bg_watcher.sync_now()
