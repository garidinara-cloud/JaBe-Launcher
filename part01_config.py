import os
import json

APP_NAME = "JaBe"
APP_TITLE = "JaBe Launcher — Java & Bedrock"

BASE_DIR = os.path.join(os.path.expanduser("~"), ".jabe_launcher")
INSTANCES_DIR = os.path.join(BASE_DIR, "instances")
RECORDS_DIR = os.path.join(BASE_DIR, "speedrun_records")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
CONFIG_FILE = os.path.join(BASE_DIR, "settings.json")
ICON_PATH = os.path.join(ASSETS_DIR, "jabe_icon.png")

for path in [BASE_DIR, INSTANCES_DIR, RECORDS_DIR, ASSETS_DIR]:
    os.makedirs(path, exist_ok=True)

JAVA_CATALOGS = {
    "CurseForge": "https://curseforge.com",
    "FTB": "https://feed-the-beast.com",
    "Technic": "https://technicpack.net",
    "ATLauncher": "https://atlauncher.com",
    "Minecraft Inside": "https://minecraft-inside.ru",
    "Hangar": "https://papermc.io",
    "SpigotMC": "https://spigotmc.org",
    "GitHub": "https://github.com",
    "Vanilla Tweaks": "https://vanillatweaks.net",
    "Planet Minecraft": "https://planetminecraft.com"
}

BEDROCK_CATALOGS = {
    "CurseForge Bedrock": "https://curseforge.com",
    "ModBay": "https://modbay.org",
    "Bedrock Tweaks": "https://bedrocktweaks.net",
    "MCPEHub": "https://mcpehub.org",
    "MCPEDL": "https://mcpedl.com",
    "Planet MC Bedrock": "https://planetminecraft.com"
}

DEFAULT_SETTINGS = {
    "min_ram_mb": 1024,
    "max_ram_mb": 4096,
    "jvm_args": "-XX:+UseG1GC -XX:+ParallelRefProcEnabled -XX:MaxGCPauseMillis=200",
    "java_path": "java",
    "window_width": 1280,
    "window_height": 720,
    "fullscreen": False,
    "speedrun_fps": 60,
    "auto_move_downloads": True,
    "show_snapshots": True
}

def load_settings() -> dict:
    if not os.path.exists(CONFIG_FILE):
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS.copy()
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    for k, v in DEFAULT_SETTINGS.items():
        data.setdefault(k, v)
    return data

def save_settings(data: dict):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
