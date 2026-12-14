import os
import base64
import zipfile
import requests
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QHBoxLayout, QMessageBox, QInputDialog
)
from PyQt6.QtCore import Qt
from part05_instances import InstanceManager
from part17_universal_deps import UniversalDependencyResolver

def _u(s: str) -> str:
    return base64.b64decode(s).decode("utf-8")

MODRINTH_API = _u("aHR0cHM6Ly9hcGkubW9kcmludGguY29tL3Yy")
HANGAR_API = _u("aHR0cHM6Ly9oYW5nYXIucGFwZXJtYy5pby9hcGkvdjE=")
SPIGET_API = _u("aHR0cHM6Ly9hcGkuc3BpZ2V0Lm9yZy92Mg==")
GITHUB_API = _u("aHR0cHM6Ly9hcGkuZ2l0aHViLmNvbQ==")

class VersionSelectDialog(QDialog):
    def __init__(self, title: str, versions_list: list[dict], parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Выбор версии — {title}")
        self.resize(650, 440)
        self.selected_version = None

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Доступные версии для «{title}» (выберите нужную и нажмите «Скачать»):"))

        self.list_widget = QListWidget()
        for v in versions_list:
            g_vers = ", ".join(v.get("game_versions", [])) or "Любая версия"
            loaders = ", ".join(v.get("loaders", [])) or "Любое ядро"
            v_name = v.get("version_number") or v.get("name") or "Релиз"
            deps_count = v.get("deps_count", 0)
            dep_tag = f" | + Библиотеки ({deps_count} шт.)" if deps_count > 0 else ""
            item = QListWidgetItem(f"[{g_vers}] ({loaders}) — {v_name}{dep_tag}")
            item.setData(Qt.ItemDataRole.UserRole, v)
            self.list_widget.addItem(item)

        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)

        self.list_widget.itemDoubleClicked.connect(self.accept_selection)
        layout.addWidget(self.list_widget)

        btn_row = QHBoxLayout()
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btn_download = QPushButton("Скачать")
        btn_download.setObjectName("LaunchBtn")
        btn_download.clicked.connect(self.accept_selection)

        btn_row.addStretch()
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_download)
        layout.addLayout(btn_row)

    def accept_selection(self):
        curr = self.list_widget.currentItem()
        if not curr:
            QMessageBox.warning(self, "Выбор", "Сначала выберите версию из списка.")
            return
        self.selected_version = curr.data(Qt.ItemDataRole.UserRole)
        self.accept()
class ModrinthAPI:
    HEADERS = {"User-Agent": "JaBeLauncher/3.0"}

    @classmethod
    def search_multi(cls, source: str, query: str, project_type: str = "mod", limit: int = 25) -> list[dict]:
        results = []
        if source == "Modrinth":
            params = {"query": query, "facets": f'[["project_type:{project_type}"]]', "limit": limit}
            hits = requests.get(f"{MODRINTH_API}/search", params=params, headers=cls.HEADERS, timeout=12).json().get("hits", [])
            for h in hits:
                results.append({"source": "Modrinth", "id": h["project_id"], "title": h["title"], "desc": h.get("description", "")[:75], "type": project_type})
        elif source == "Hangar":
            data = requests.get(f"{HANGAR_API}/projects", params={"q": query, "limit": limit}, headers=cls.HEADERS, timeout=12).json()
            for h in data.get("result", []):
                results.append({"source": "Hangar", "id": h["namespace"]["slug"], "owner": h["namespace"]["owner"], "title": h["name"], "desc": h.get("description", "")[:75], "type": "mod"})
        elif source == "Spiget (Spigot)":
            hits = requests.get(f"{SPIGET_API}/search/resources/{query}", params={"size": limit}, headers=cls.HEADERS, timeout=12).json()
            for h in hits:
                if not h.get("external", False):
                    results.append({"source": "Spiget", "id": str(h["id"]), "title": h["name"], "desc": h.get("tag", "")[:75], "type": "mod"})
        elif source == "GitHub":
            items = requests.get(f"{GITHUB_API}/search/repositories", params={"q": f"{query} minecraft mod", "per_page": limit}, headers=cls.HEADERS, timeout=12).json().get("items", [])
            for h in items:
                results.append({"source": "GitHub", "id": h["full_name"], "title": h["name"], "desc": (h.get("description") or "")[:75], "type": "mod"})
        return results

    @classmethod
    def fetch_available_versions(cls, item_data: dict) -> list[dict]:
        src = item_data["source"]
        formatted = []
        if src == "Modrinth":
            for v in requests.get(f"{MODRINTH_API}/project/{item_data['id']}/version", headers=cls.HEADERS, timeout=12).json():
                req_deps = [d for d in v.get("dependencies", []) if d.get("dependency_type") == "required"]
                formatted.append({
                    "source": "Modrinth",
                    "version_number": v.get("version_number", "unknown"),
                    "name": v.get("name", ""),
                    "game_versions": v.get("game_versions", []),
                    "loaders": v.get("loaders", []),
                    "deps_count": len(req_deps),
                    "raw": v
                })
        elif src == "Hangar":
            for v in requests.get(f"{HANGAR_API}/projects/{item_data['owner']}/{item_data['id']}/versions", params={"limit": 25}, headers=cls.HEADERS, timeout=12).json().get("result", []):
                for _, dl_info in v.get("downloads", {}).items():
                    u = dl_info.get("downloadUrl") or dl_info.get("externalUrl")
                    if u and u.endswith(".jar"):
                        formatted.append({"source": "Hangar", "version_number": v.get("name", "release"), "game_versions": v.get("platformDependencies", {}).get("PAPER", []), "loaders": ["paper", "spigot"], "dl_url": u})
                        break
        elif src == "Spiget":
            formatted.append({"source": "Spiget", "version_number": "Latest Release", "game_versions": ["Spigot / Paper"], "loaders": ["spigot"], "res_id": item_data["id"], "title": item_data["title"]})
        elif src == "GitHub":
            releases = requests.get(f"{GITHUB_API}/repos/{item_data['id']}/releases", headers=cls.HEADERS, timeout=12).json()
            if isinstance(releases, list):
                for rel in releases:
                    for asset in rel.get("assets", []):
                        if asset["name"].endswith(".jar") and not asset["name"].endswith(("-sources.jar", "-dev.jar")):
                            formatted.append({"source": "GitHub", "version_number": rel.get("tag_name", asset["name"]), "name": asset["name"], "game_versions": [rel.get("name") or "GitHub Release"], "loaders": ["fabric", "forge", "neoforge"], "dl_url": asset["browser_download_url"], "filename": asset["name"]})
        return formatted
    @classmethod
    def install_item(cls, item_data: dict, mc_version: str, loader: str, mc_dir: str, log_cb=None, parent=None) -> bool:
        versions = cls.fetch_available_versions(item_data)
        if not versions:
            return False

        dlg = VersionSelectDialog(item_data["title"], versions, parent)
        if not dlg.exec() or not dlg.selected_version:
            return False

        chosen = dlg.selected_version
        target_mc_ver = mc_version if (mc_version and mc_version in chosen.get("game_versions", [])) else (
            chosen["game_versions"][0] if chosen.get("game_versions") else (mc_version or "1.20.1")
        )

        if not mc_dir:
            existing = InstanceManager.list_instances()
            choices = ["+ Создать новую сборку автоматически"] + [f"{i['name']} ({i['mc_version']})" for i in existing]
            pick, ok = QInputDialog.getItem(
                parent, "Куда установить файл?",
                f"Выберите сборку для «{item_data['title']}» ({target_mc_ver}):",
                choices, 0, False
            )
            if not ok:
                return False

            if pick.startswith("+ Создать"):
                mod_loaders = chosen.get("loaders", [])
                auto_loader = next((l for l in ("fabric", "neoforge", "forge", "quilt") if l in mod_loaders), "fabric")
                new_inst = InstanceManager.create_instance(f"{item_data['title']}_{target_mc_ver}", target_mc_ver, auto_loader)
                mc_dir = new_inst["mc_path"]
                loader = auto_loader
                if parent and hasattr(parent, "refresh_instances"):
                    parent.refresh_instances()
            else:
                idx = choices.index(pick) - 1
                mc_dir = existing[idx]["mc_path"]
                loader = existing[idx]["loader"]

        src = chosen["source"]
        if src == "Modrinth":
            return cls._install_modrinth_version(chosen["raw"], target_mc_ver, loader, mc_dir, item_data["type"], log_cb)

        target_folder = cls._resolve_target_folder(mc_dir, "mod", target_mc_ver)
        os.makedirs(target_folder, exist_ok=True)
        dest_jar = ""
        if src == "Hangar":
            dest_jar = os.path.join(target_folder, chosen["dl_url"].split("/")[-1])
            cls._download_file(chosen["dl_url"], dest_jar, log_cb)
        elif src == "Spiget":
            safe_name = "".join(c for c in chosen["title"] if c.isalnum() or c in " _-").strip() or f"spigot_{chosen['res_id']}"
            dest_jar = os.path.join(target_folder, f"{safe_name}.jar")
            cls._download_file(f"{SPIGET_API}/resources/{chosen['res_id']}/download", dest_jar, log_cb)
        elif src == "GitHub":
            dest_jar = os.path.join(target_folder, chosen["filename"])
            cls._download_file(chosen["dl_url"], dest_jar, log_cb)

        if dest_jar and os.path.exists(dest_jar):
            UniversalDependencyResolver.resolve_and_download_for_jar(
                dest_jar, target_folder, target_mc_ver, loader, log_cb
            )
        return True

    @classmethod
    def _install_modrinth_version(cls, ver_obj: dict, mc_version: str, loader: str, mc_dir: str, project_type: str, log_cb=None, visited=None) -> bool:
        target_folder = cls._resolve_target_folder(mc_dir, project_type, mc_version)
        os.makedirs(target_folder, exist_ok=True)
        primary_file = next((f for f in ver_obj["files"] if f.get("primary")), ver_obj["files"][0])
        dest_path = os.path.join(target_folder, primary_file["filename"])
        cls._download_file(primary_file["url"], dest_path, log_cb)

        if project_type == "world" and dest_path.endswith(".zip"):
            with zipfile.ZipFile(dest_path, "r") as zf:
                zf.extractall(target_folder)
            os.remove(dest_path)

        visited = visited or set()
        req_deps = [d for d in ver_obj.get("dependencies", []) if d.get("dependency_type") == "required" and d.get("project_id")]
        if req_deps and log_cb:
            log_cb(f"[Библиотеки] Обнаружено обязательных библиотек для мода: {len(req_deps)} шт.")

        for dep in req_deps:
            dep_id = dep.get("project_id")
            if dep_id not in visited:
                visited.add(dep_id)
                if log_cb:
                    log_cb(f"[Библиотека] Скачивание библиотеки (ID: {dep_id})...")
                for dv in requests.get(f"{MODRINTH_API}/project/{dep_id}/version", headers=cls.HEADERS, timeout=12).json():
                    if mc_version in dv.get("game_versions", []) and (loader == "vanilla" or loader in dv.get("loaders", [])):
                        cls._install_modrinth_version(dv, mc_version, loader, mc_dir, "mod", log_cb, visited)
                        break
        return True

    @staticmethod
    def _resolve_target_folder(mc_dir: str, project_type: str, mc_version: str = "") -> str:
        mapping = {"mod": "mods", "modpack": "modpacks", "datapack": "datapacks", "resourcepack": "resourcepacks", "shader": "shaderpacks", "world": "saves"}
        base_cat = mapping.get(project_type, "mods")
        if mc_version and base_cat in ("mods", "resourcepacks", "shaderpacks", "saves", "datapacks"):
            return os.path.join(mc_dir, f"{base_cat}_{mc_version.replace(' ', '_')}")
        return os.path.join(mc_dir, base_cat)

    @staticmethod
    def _download_file(url: str, dest_path: str, log_cb=None):
        if os.path.exists(dest_path):
            return
        if log_cb:
            log_cb(f"[Загрузка] {os.path.basename(dest_path)}")
        with requests.get(url, stream=True, headers=ModrinthAPI.HEADERS, timeout=30) as r:
            r.raise_for_status()
            with open(dest_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
