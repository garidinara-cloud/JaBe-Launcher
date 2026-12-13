import os
import base64
import zipfile
import requests

def _u(b64_str: str) -> str:
    return base64.b64decode(b64_str).decode("utf-8")

MODRINTH_API = _u("aHR0cHM6Ly9hcGkubW9kcmludGguY29tL3Yy")
HANGAR_API = _u("aHR0cHM6Ly9oYW5nYXIucGFwZXJtYy5pby9hcGkvdjE=")
SPIGET_API = _u("aHR0cHM6Ly9hcGkuc3BpZ2V0Lm9yZy92Mg==")
GITHUB_API = _u("aHR0cHM6Ly9hcGkuZ2l0aHViLmNvbQ==")

class ModrinthAPI:
    HEADERS = {"User-Agent": "JaBeLauncher/2.0 (Java & Bedrock Speedrun Launcher)"}

    @classmethod
    def search_multi(cls, source: str, query: str, project_type: str = "mod", limit: int = 25) -> list[dict]:
        results = []
        if source == "Modrinth":
            params = {"query": query, "facets": f'[["project_type:{project_type}"]]', "limit": limit}
            hits = requests.get(f"{MODRINTH_API}/search", params=params, headers=cls.HEADERS, timeout=12).json().get("hits", [])
            for h in hits:
                results.append({
                    "source": "Modrinth",
                    "id": h["project_id"],
                    "title": h["title"],
                    "desc": h.get("description", "")[:75],
                    "type": project_type
                })

        elif source == "Hangar":
            data = requests.get(f"{HANGAR_API}/projects", params={"q": query, "limit": limit}, headers=cls.HEADERS, timeout=12).json()
            for h in data.get("result", []):
                results.append({
                    "source": "Hangar",
                    "id": h["namespace"]["slug"],
                    "owner": h["namespace"]["owner"],
                    "title": h["name"],
                    "desc": h.get("description", "")[:75],
                    "type": "mod"
                })

        elif source == "Spiget (Spigot)":
            hits = requests.get(f"{SPIGET_API}/search/resources/{query}", params={"size": limit}, headers=cls.HEADERS, timeout=12).json()
            for h in hits:
                if not h.get("external", False):
                    results.append({
                        "source": "Spiget",
                        "id": str(h["id"]),
                        "title": h["name"],
                        "desc": h.get("tag", "")[:75],
                        "type": "mod"
                    })

        elif source == "GitHub":
            items = requests.get(f"{GITHUB_API}/search/repositories", params={"q": f"{query} minecraft mod", "per_page": limit}, headers=cls.HEADERS, timeout=12).json().get("items", [])
            for h in items:
                results.append({
                    "source": "GitHub",
                    "id": h["full_name"],
                    "title": h["name"],
                    "desc": (h.get("description") or "")[:75],
                    "type": "mod"
                })
        return results

    @classmethod
    def install_item(cls, item_data: dict, mc_version: str, loader: str, mc_dir: str, log_cb=None) -> bool:
        src = item_data["source"]
        if src == "Modrinth":
            return cls._install_modrinth(item_data["id"], mc_version, loader, mc_dir, item_data["type"], log_cb)
        elif src == "Hangar":
            return cls._install_hangar(item_data["owner"], item_data["id"], mc_dir, log_cb)
        elif src == "Spiget":
            return cls._install_spiget(item_data["id"], item_data["title"], mc_dir, log_cb)
        elif src == "GitHub":
            return cls._install_github(item_data["id"], mc_dir, log_cb)
        return False

    @classmethod
    def _install_modrinth(cls, project_id: str, mc_version: str, loader: str, mc_dir: str, project_type: str, log_cb=None, visited=None) -> bool:
        if visited is None:
            visited = set()
        if project_id in visited:
            return True
        visited.add(project_id)

        versions = requests.get(f"{MODRINTH_API}/project/{project_id}/version", headers=cls.HEADERS, timeout=12).json()
        require_loader = project_type in ("mod", "modpack")

        for ver in versions:
            if mc_version not in ver.get("game_versions", []):
                continue
            if require_loader and loader != "vanilla" and loader not in ver.get("loaders", []):
                continue

            target_folder = cls._resolve_target_folder(mc_dir, project_type)
            os.makedirs(target_folder, exist_ok=True)

            primary_file = next((f for f in ver["files"] if f.get("primary")), ver["files"][0])
            dest_path = os.path.join(target_folder, primary_file["filename"])
            cls._download_file(primary_file["url"], dest_path, log_cb)

            if project_type == "world" and dest_path.endswith(".zip"):
                with zipfile.ZipFile(dest_path, "r") as zf:
                    zf.extractall(target_folder)
                os.remove(dest_path)

            for dep in ver.get("dependencies", []):
                if dep.get("dependency_type") == "required" and dep.get("project_id"):
                    if log_cb:
                        log_cb(f"[Modrinth] Автозагрузка библиотеки ({dep['project_id']})...")
                    cls._install_modrinth(dep["project_id"], mc_version, loader, mc_dir, "mod", log_cb, visited)
            return True
        return False

    @classmethod
    def _install_hangar(cls, owner: str, slug: str, mc_dir: str, log_cb=None) -> bool:
        vers = requests.get(f"{HANGAR_API}/projects/{owner}/{slug}/versions", params={"limit": 5}, headers=cls.HEADERS, timeout=12).json().get("result", [])
        for v in vers:
            for platform, dl_info in v.get("downloads", {}).items():
                dl_url = dl_info.get("downloadUrl") or dl_info.get("externalUrl")
                if dl_url and dl_url.endswith(".jar"):
                    mods_dir = os.path.join(mc_dir, "mods")
                    os.makedirs(mods_dir, exist_ok=True)
                    fname = dl_url.split("/")[-1]
                    cls._download_file(dl_url, os.path.join(mods_dir, fname), log_cb)
                    return True
        return False

    @classmethod
    def _install_spiget(cls, res_id: str, title: str, mc_dir: str, log_cb=None) -> bool:
        mods_dir = os.path.join(mc_dir, "mods")
        os.makedirs(mods_dir, exist_ok=True)
        safe_name = "".join(c for c in title if c.isalnum() or c in " _-").strip() or f"spigot_{res_id}"
        dest = os.path.join(mods_dir, f"{safe_name}.jar")
        cls._download_file(f"{SPIGET_API}/resources/{res_id}/download", dest, log_cb)
        return True

    @classmethod
    def _install_github(cls, repo_full_name: str, mc_dir: str, log_cb=None) -> bool:
        releases = requests.get(f"{GITHUB_API}/repos/{repo_full_name}/releases", headers=cls.HEADERS, timeout=12).json()
        if not isinstance(releases, list):
            return False
        for rel in releases:
            for asset in rel.get("assets", []):
                if asset["name"].endswith(".jar") and not asset["name"].endswith(("-sources.jar", "-dev.jar")):
                    mods_dir = os.path.join(mc_dir, "mods")
                    os.makedirs(mods_dir, exist_ok=True)
                    cls._download_file(asset["browser_download_url"], os.path.join(mods_dir, asset["name"]), log_cb)
                    return True
        return False

    @staticmethod
    def _resolve_target_folder(mc_dir: str, project_type: str) -> str:
        mapping = {"mod": "mods", "modpack": "modpacks", "resourcepack": "resourcepacks", "shader": "shaderpacks", "world": "saves"}
        return os.path.join(mc_dir, mapping.get(project_type, "mods"))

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
