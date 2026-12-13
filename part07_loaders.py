import minecraft_launcher_lib as mclib

class ModLoaderManager:
    SUPPORTED_LOADERS = ["vanilla", "fabric", "forge", "neoforge", "quilt"]

    @staticmethod
    def install_loader(mc_version: str, mc_dir: str, loader: str, log_callback=None) -> str:
        """
        Устанавливает выбранный загрузчик модов (Fabric, Forge, NeoForge, Quilt)
        и возвращает итоговый version_id для запуска игры.
        """
        loader = loader.lower().strip()
        cb = {
            "setStatus": lambda text: log_callback(f"[{loader.upper()}] {text}") if log_callback else None,
            "setProgress": lambda val: None,
            "setMax": lambda val: None
        }

        if loader == "vanilla":
            return mc_version

        if loader == "fabric":
            if log_callback:
                log_callback(f"[JaBe] Установка Fabric для {mc_version}...")
            mclib.fabric.install_fabric(mc_version, mc_dir, callback=cb)

        elif loader == "quilt":
            if log_callback:
                log_callback(f"[JaBe] Установка Quilt для {mc_version}...")
            mclib.quilt.install_quilt(mc_version, mc_dir, callback=cb)

        elif loader == "forge":
            forge_ver = mclib.forge.find_forge_version(mc_version)
            if not forge_ver:
                raise RuntimeError(f"Forge не найден для версии Minecraft {mc_version}")
            if log_callback:
                log_callback(f"[JaBe] Установка Forge ({forge_ver})...")
            mclib.forge.install_forge_version(forge_ver, mc_dir, callback=cb)

        elif loader == "neoforge":
            if hasattr(mclib, "neoforge"):
                nf_ver = mclib.neoforge.find_neoforge_version(mc_version)
                if not nf_ver:
                    raise RuntimeError(f"NeoForge не найден для версии Minecraft {mc_version}")
                if log_callback:
                    log_callback(f"[JaBe] Установка NeoForge ({nf_ver})...")
                mclib.neoforge.install_neoforge_version(nf_ver, mc_dir, callback=cb)
            else:
                raise RuntimeError("Обновите minecraft-launcher-lib для поддержки NeoForge.")

        # Находим установленный профиль загрузчика в папке versions
        return ModLoaderManager.resolve_launch_version(mc_version, mc_dir, loader)

    @staticmethod
    def resolve_launch_version(mc_version: str, mc_dir: str, loader: str) -> str:
        if loader == "vanilla":
            return mc_version
        installed = mclib.utils.get_installed_versions(mc_dir)
        for v in reversed(installed):
            vid = v["id"].lower()
            if mc_version in vid and loader in vid:
                return v["id"]
        return mc_version
