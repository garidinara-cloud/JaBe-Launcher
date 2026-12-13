@echo off
chcp 65001 >nul
rmdir /s /q "JaBe_Source_For_Devs" 2>nul
mkdir "JaBe_Source_For_Devs"

copy /y part01_config.py "JaBe_Source_For_Devs\" >nul
copy /y part02_theme.py "JaBe_Source_For_Devs\" >nul
copy /y part03_icon.py "JaBe_Source_For_Devs\" >nul
copy /y part04_auth.py "JaBe_Source_For_Devs\" >nul
copy /y part05_instances.py "JaBe_Source_For_Devs\" >nul
copy /y part06_java_repair.py "JaBe_Source_For_Devs\" >nul
copy /y part07_loaders.py "JaBe_Source_For_Devs\" >nul
copy /y part08_recorder.py "JaBe_Source_For_Devs\" >nul
copy /y part09_runner.py "JaBe_Source_For_Devs\" >nul
copy /y part10_bedrock.py "JaBe_Source_For_Devs\" >nul
copy /y part11_modrinth.py "JaBe_Source_For_Devs\" >nul
copy /y part12_external_sites.py "JaBe_Source_For_Devs\" >nul
copy /y part13_settings_ui.py "JaBe_Source_For_Devs\" >nul
copy /y part14_main_ui.py "JaBe_Source_For_Devs\" >nul
copy /y part15_main.py "JaBe_Source_For_Devs\" >nul
copy /y jabe.ico "JaBe_Source_For_Devs\" >nul
copy /y build_jabe.bat "JaBe_Source_For_Devs\" >nul

(
echo PyQt6
echo minecraft-launcher-lib
echo requests
echo Pillow
echo mss
echo opencv-python
echo numpy
echo pyinstaller
) > "JaBe_Source_For_Devs\requirements.txt"

echo Готово! Свежий пакет исходников для программистов лежит в JaBe_Source_For_Devs!
pause

