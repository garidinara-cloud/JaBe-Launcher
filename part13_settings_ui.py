from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QSpinBox, QLineEdit,
    QCheckBox, QPushButton, QHBoxLayout, QFileDialog, QLabel
)
from part01_config import load_settings, save_settings
from part06_java_repair import JavaRepairManager

class PrismSettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Настройки JaBe Launcher")
        self.resize(540, 440)
        self.settings = load_settings()

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.spin_min_ram = QSpinBox()
        self.spin_min_ram.setRange(512, 32768)
        self.spin_min_ram.setSingleStep(512)
        self.spin_min_ram.setSuffix(" МБ")
        self.spin_min_ram.setValue(self.settings.get("min_ram_mb", 1024))
        form.addRow("Минимальная память (Xms):", self.spin_min_ram)

        self.spin_max_ram = QSpinBox()
        self.spin_max_ram.setRange(1024, 65536)
        self.spin_max_ram.setSingleStep(512)
        self.spin_max_ram.setSuffix(" МБ")
        self.spin_max_ram.setValue(self.settings.get("max_ram_mb", 4096))
        form.addRow("Максимальная память (Xmx):", self.spin_max_ram)

        java_row = QHBoxLayout()
        self.edit_java = QLineEdit(self.settings.get("java_path", "java"))
        btn_java = QPushButton("Автопоиск / Обзор")
        btn_java.clicked.connect(self.browse_java)
        java_row.addWidget(self.edit_java)
        java_row.addWidget(btn_java)
        form.addRow("Путь к Java:", java_row)

        self.edit_jvm = QLineEdit(self.settings.get("jvm_args", ""))
        form.addRow("Аргументы JVM:", self.edit_jvm)

        res_row = QHBoxLayout()
        self.spin_w = QSpinBox()
        self.spin_w.setRange(640, 7680)
        self.spin_w.setValue(self.settings.get("window_width", 1280))
        self.spin_h = QSpinBox()
        self.spin_h.setRange(480, 4320)
        self.spin_h.setValue(self.settings.get("window_height", 720))
        res_row.addWidget(self.spin_w)
        res_row.addWidget(QLabel("x"))
        res_row.addWidget(self.spin_h)
        form.addRow("Разрешение окна игры:", res_row)

        self.spin_fps = QSpinBox()
        self.spin_fps.setRange(24, 120)
        self.spin_fps.setSuffix(" FPS")
        self.spin_fps.setValue(self.settings.get("speedrun_fps", 60))
        form.addRow("Частота записи спидрана:", self.spin_fps)

        layout.addLayout(form)

        self.chk_snaps = QCheckBox("Показывать снапшоты и экспериментальные версии")
        self.chk_snaps.setChecked(self.settings.get("show_snapshots", True))
        layout.addWidget(self.chk_snaps)

        self.chk_sr_ui = QCheckBox("Показывать кнопку «Режим Спидрана» на главном экране")
        self.chk_sr_ui.setChecked(self.settings.get("show_speedrun_ui", True))
        layout.addWidget(self.chk_sr_ui)

        self.chk_btn_only = QCheckBox("Перехватывать файлы из Загрузок ТОЛЬКО при нажатии кнопок в лаунчере")
        self.chk_btn_only.setChecked(self.settings.get("import_only_from_buttons", True))
        layout.addWidget(self.chk_btn_only)

        self.chk_bd_upd = QCheckBox("Автопроверка обновлений Bedrock Edition")
        self.chk_bd_upd.setChecked(self.settings.get("bedrock_auto_update", True))
        layout.addWidget(self.chk_bd_upd)

        btn_row = QHBoxLayout()
        btn_save = QPushButton("Сохранить")
        btn_save.setObjectName("LaunchBtn")
        btn_save.clicked.connect(self.save_and_close)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btn_row.addStretch()
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_save)
        layout.addLayout(btn_row)

    def browse_java(self):
        found = JavaRepairManager.find_java_installations()
        start_dir = found[0] if found and found[0] != "java" else ""
        path, _ = QFileDialog.getOpenFileName(self, "Выберите javaw.exe", start_dir, "Java (*.exe);;Все файлы (*.*)")
        if path:
            self.edit_java.setText(path)

    def save_and_close(self):
        self.settings["min_ram_mb"] = self.spin_min_ram.value()
        self.settings["max_ram_mb"] = self.spin_max_ram.value()
        self.settings["java_path"] = self.edit_java.text().strip() or "java"
        self.settings["jvm_args"] = self.edit_jvm.text().strip()
        self.settings["window_width"] = self.spin_w.value()
        self.settings["window_height"] = self.spin_h.value()
        self.settings["speedrun_fps"] = self.spin_fps.value()
        self.settings["show_snapshots"] = self.chk_snaps.isChecked()
        self.settings["show_speedrun_ui"] = self.chk_sr_ui.isChecked()
        self.settings["import_only_from_buttons"] = self.chk_btn_only.isChecked()
        self.settings["bedrock_auto_update"] = self.chk_bd_upd.isChecked()
        save_settings(self.settings)
        self.accept()
