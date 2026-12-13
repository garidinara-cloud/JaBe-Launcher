import os
import json
import shutil
from part01_config import INSTANCES_DIR, ICON_PATH

class InstanceManager:
    @staticmethod
    def list_instances() -> list:
        items = []
        if not os.path.exists(INSTANCES_DIR):
            return items
        for folder in sorted(os.listdir(INSTANCES_DIR)):
            meta_file = os.path.join(INSTANCES_DIR, folder, "instance.json")
            if os.path.exists(meta_file):
                with open(meta_file, "r", encoding="utf-8") as f:
                    items.append(json.load(f))
        return items

    @staticmethod
    def create_instance(name: str, mc_version: str, loader: str = "vanilla") -> dict:
        clean_name = "".join(c for c in name if c.isalnum() or c in " _-").strip() or "New_Instance"
        inst_dir = os.path.join(INSTANCES_DIR, clean_name)
        mc_dir = os.path.join(inst_dir, ".minecraft")

        for sub in ["mods", "resourcepacks", "shaderpacks", "saves", "screenshots", "config"]:
            os.makedirs(os.path.join(mc_dir, sub), exist_ok=True)

        meta = {
            "name": clean_name,
            "mc_version": mc_version,
            "loader": loader,
            "icon": ICON_PATH,
            "path": inst_dir,
            "mc_path": mc_dir
        }
        with open(os.path.join(inst_dir, "instance.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=4, ensure_ascii=False)
        return meta

    @staticmethod
    def delete_instance(name: str):
        inst_dir = os.path.join(INSTANCES_DIR, name)
        if os.path.exists(inst_dir):
            shutil.rmtree(inst_dir)

    @staticmethod
    def duplicate_instance(src_name: str, new_name: str):
        src_dir = os.path.join(INSTANCES_DIR, src_name)
        dst_dir = os.path.join(INSTANCES_DIR, new_name)
        if os.path.exists(src_dir) and not os.path.exists(dst_dir):
            shutil.copytree(src_dir, dst_dir)
            meta_file = os.path.join(dst_dir, "instance.json")
            with open(meta_file, "r", encoding="utf-8") as f:
                meta = json.load(f)
            meta["name"] = new_name
            meta["path"] = dst_dir
            meta["mc_path"] = os.path.join(dst_dir, ".minecraft")
            with open(meta_file, "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=4, ensure_ascii=False)
