@echo off
chcp 65001 >nul
echo ========================================================
echo [1/4] Закрытие запущенного JaBeLauncher и очистка старых сборок...
echo ========================================================
taskkill /f /im JaBeLauncher.exe >nul 2>&1
rmdir /s /q build dist "JaBe_Source_For_Devs" 2>nul
del /q JaBeLauncher.spec 2>nul

echo ========================================================
echo [2/4] Подготовка пакета для разработчиков (JaBe_Source_For_Devs)...
echo ========================================================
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

echo ========================================================
echo [3/4] Проверка иконки JaBe...
echo ========================================================
python -c "from PIL import Image; from part03_icon import get_jabe_icon; img = Image.open(get_jabe_icon()); img.save('jabe.ico', format='ICO', sizes=[(256, 256)])"

echo ========================================================
echo [4/4] Сборка JaBeLauncher.exe для игроков...
echo ========================================================
python -m PyInstaller --noconfirm --clean --onefile --windowed --paths "." ^
  --hidden-import=part01_config ^
  --hidden-import=part02_theme ^
  --hidden-import=part03_icon ^
  --hidden-import=part04_auth ^
  --hidden-import=part05_instances ^
  --hidden-import=part06_java_repair ^
  --hidden-import=part07_loaders ^
  --hidden-import=part08_recorder ^
  --hidden-import=part09_runner ^
  --hidden-import=part10_bedrock ^
  --hidden-import=part11_modrinth ^
  --hidden-import=part12_external_sites ^
  --hidden-import=part13_settings_ui ^
  --hidden-import=part14_main_ui ^
  --add-data "part*.py;." ^
  --name "JaBeLauncher" --icon "jabe.ico" part15_main.py

echo.
echo ========================================================
echo ГОТОВО!
echo 1. Для игроков: dist\JaBeLauncher.exe
echo 2. Для разработчиков: папка JaBe_Source_For_Devs
echo ========================================================
pause
