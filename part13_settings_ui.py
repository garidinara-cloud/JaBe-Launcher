from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QFormLayout, QSpinBox, QLineEdit, QCheckBox, QPushButton, QComboBox
)
from part01_config import load_settings, save_settings
from part06_java_repair import JavaRepairManager

class PrismSettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Настройки JaBe Launcher (Prism Style)")
        self.resize(560, 420)
        self.settings = load_settings()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        tabs = QTabWidget()

        tab_java = QWidget()
        form_java = QFormLayout(tab_java)

        self.spin_min_ram = QSpinBox()
        self.spin_min_ram.setRange(512, 32768)
        self.spin_min_ram.setSingleStep(512)
        self.spin_min_ram.setSuffix(" МБ")
        self.spin_min_ram.setValue(self.settings["min_ram_mb"])

        self.spin_max_ram = QSpinBox()
        self.spin_max_ram.setRange(1024, 65536)
        self.spin_max_ram.setSingleStep(512)
        self.spin_max_ram.setSuffix(" МБ")
        self.spin_max_ram.setValue(self.settings["max_ram_mb"])

        self.combo_java = QComboBox()
        self.combo_java.setEditable(True)
        self.combo_java.addItems(JavaRepairManager.find_java_installations())
        self.combo_java.setCurrentText(self.settings["java_path"])

        self.edit_jvm = QLineEdit(self.settings["jvm_args"])

        form_java.addRow("Минимальная память (Xms):", self.spin_min_ram)
        form_java.addRow("Максимальная память (Xmx):", self.spin_max_ram)
        form_java.addRow("Исполняемый файл Java:", self.combo_java)
        form_java.addRow("Аргументы JVM:", self.edit_jvm)
        tabs.addTab(tab_java, "Java и Память")

        tab_win = QWidget()
        form_win = QFormLayout(tab_win)

        self.spin_w = QSpinBox()
        self.spin_w.setRange(640, 7680)
        self.spin_w.setValue(self.settings["window_width"])

        self.spin_h = QSpinBox()
        self.spin_h.setRange(480, 4320)
        self.spin_h.setValue(self.settings["window_height"])

        self.chk_full = QCheckBox("Запускать в полноэкранном режиме")
        self.chk_full.setChecked(self.settings["fullscreen"])

        form_win.addRow("Ширина окна:", self.spin_w)
        form_win.addRow("Высота окна:", self.spin_h)
        form_win.addRow("", self.chk_full)
        tabs.addTab(tab_win, "Окно Minecraft")

        tab_sr = QWidget()
        form_sr = QFormLayout(tab_sr)

        self.chk_snapshots = QCheckBox("Показывать все версии (снапшоты, бета и альфа)")
        self.chk_snapshots.setChecked(self.settings.get("show_snapshots", True))

        self.spin_fps = QSpinBox()
        self.spin_fps.setRange(15, 60)
        self.spin_fps.setSuffix(" FPS")
        self.spin_fps.setValue(self.settings["speedrun_fps"])

        self.chk_auto_move = QCheckBox("Автоперенос файлов из папки Загрузки в mods")
        self.chk_auto_move.setChecked(self.settings["auto_move_downloads"])

        form_sr.addRow("", self.chk_snapshots)
        form_sr.addRow("Кадров в секунду (запись спидрана):", self.spin_fps)
        form_sr.addRow("", self.chk_auto_move)
        tabs.addTab(tab_sr, "Версии и Спидраны")

        layout.addWidget(tabs)

        btn_row = QHBoxLayout()
        btn_save = QPushButton("Сохранить настройки")
        btn_save.setObjectName("LaunchBtn")
        btn_save.clicked.connect(self.save_and_accept)

        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)

        btn_row.addStretch()
        btn_row.addWidget(btn_save)
        btn_row.addWidget(btn_cancel)
        layout.addLayout(btn_row)

    def save_and_accept(self):
        self.settings.update({
            "min_ram_mb": self.spin_min_ram.value(),
            "max_ram_mb": self.spin_max_ram.value(),
            "java_path": self.combo_java.currentText().strip(),
            "jvm_args": self.edit_jvm.text().strip(),
            "window_width": self.spin_w.value(),
            "window_height": self.spin_h.value(),
            "fullscreen": self.chk_full.isChecked(),
            "show_snapshots": self.chk_snapshots.isChecked(),
            "speedrun_fps": self.spin_fps.value(),
            "auto_move_downloads": self.chk_auto_move.isChecked()
        })
        save_settings(self.settings)
        self.accept()
