@echo off
echo Building standalone Windows desktop executable (SpaceFractionsCodeAgent.exe)...
python -m PyInstaller --noconfirm --onefile --windowed ^
  --name "SpaceFractionsCodeAgent" ^
  --hidden-import sqlite3 ^
  --add-data "sample_inputs;sample_inputs" ^
  main.py
echo.
if exist "dist\SpaceFractionsCodeAgent.exe" (
  echo SUCCESS! Executable created at: dist\SpaceFractionsCodeAgent.exe
) else (
  echo Build failed. Check output above.
)
pause
