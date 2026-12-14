import os
import json
import base64

APP_NAME = "JaBe"
APP_TITLE = "JaBe Launcher — Java & Bedrock"

BASE_DIR = os.path.join(os.path.expanduser("~"), ".jabe_launcher")
INSTANCES_DIR = os.path.join(BASE_DIR, "instances")
RECORDS_DIR = os.path.join(BASE_DIR, "speedrun_records")
CACHE_DIR = os.path.join(BASE_DIR, "cache")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
SESSION_FILE = os.path.join(BASE_DIR, "account_session.enc")
ICON_PATH = os.path.join(ASSETS_DIR, "jabe_icon.png")

for _d in (BASE_DIR, INSTANCES_DIR, RECORDS_DIR, CACHE_DIR, ASSETS_DIR):
    os.makedirs(_d, exist_ok=True)

def _dec(s: str) -> str:
    return base64.b64decode(s).decode("utf-8")

JAVA_CATALOGS = {
    "CurseForge": _dec("aHR0cHM6Ly93d3cuY3Vyc2Vmb3JnZS5jb20vbWluZWNyYWZ0"),
    "Modrinth": _dec("aHR0cHM6Ly9tb2RyaW50aC5jb20vbW9kcw=="),
    "Planet Minecraft": _dec("aHR0cHM6Ly93d3cucGxhbmV0bWluZWNyYWZ0LmNvbS8="),
    "Minecraft Inside": _dec("aHR0cHM6Ly9taW5lY3JhZnQtaW5zaWRlLnJ1Lw=="),
    "Vanilla Tweaks": _dec("aHR0cHM6Ly92YW5pbGxhdHdlYWtzLm5ldC8="),
    "FTB": _dec("aHR0cHM6Ly93d3cuZmVlZC10aGUtYmVhc3QuY29tL21vZHBhY2tz"),
    "Technic": _dec("aHR0cHM6Ly93d3cudGVjaG5pY3BhY2submV0L21vZHBhY2tz"),
    "ATLauncher": _dec("aHR0cHM6Ly9hdGxhdW5jaGVyLmNvbS9wYWNrcy9hbGw="),
    "Hangar": _dec("aHR0cHM6Ly9oYW5nYXIucGFwZXJtYy5pby8="),
    "SpigotMC": _dec("aHR0cHM6Ly93d3cuc3BpZ290bWMub3JnL3Jlc291cmNlcy8="),
    "GitHub": _dec("aHR0cHM6Ly9naXRodWIuY29tL3NlYXJjaD9xPW1pbmVjcmFmdCttb2Q=")
}

BEDROCK_CATALOGS = {
    "MCPEDL": _dec("aHR0cHM6Ly9tY3BlZGwuY29tLw=="),
    "ModBay": _dec("aHR0cHM6Ly9tb2RiYXkub3JnLw=="),
    "CurseForge Bedrock": _dec("aHR0cHM6Ly93d3cuY3Vyc2Vmb3JnZS5jb20vbWluZWNyYWZ0LWJlZHJvY2s="),
    "Bedrock Tweaks": _dec("aHR0cHM6Ly9iZWRyb2NrdHdlYWtzLm5ldC8="),
    "MCPEHub": _dec("aHR0cHM6Ly9tY3BlaHViLmNvbS8="),
    "Planet MC Bedrock": _dec("aHR0cHM6Ly93d3cucGxhbmV0bWluZWNyYWZ0LmNvbS9tb2RzL2JlZHJvY2sv")
}

DEFAULT_SETTINGS = {
    "min_ram_mb": 1024,
    "max_ram_mb": 4096,
    "jvm_args": "-XX:+UseG1GC -XX:+UnlockExperimentalVMOptions",
    "java_path": "java",
    "window_width": 1280,
    "window_height": 720,
    "show_snapshots": True,
    "show_speedrun_ui": True,
    "import_only_from_buttons": True,
    "speedrun_fps": 60,
    "bedrock_auto_update": True
}

def load_settings() -> dict:
    if not os.path.exists(SETTINGS_FILE):
        save_settings(DEFAULT_SETTINGS.copy())
        return DEFAULT_SETTINGS.copy()
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        merged = DEFAULT_SETTINGS.copy()
        merged.update(data)
        return merged
    except Exception:
        return DEFAULT_SETTINGS.copy()

def save_settings(settings: dict):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=4, ensure_ascii=False)
