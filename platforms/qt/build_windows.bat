@echo off
pip install -r requirements.txt pyinstaller
pyinstaller --noconsole --onefile --name velvet-bento-windows-x86_64 --paths ..\.. velvet_bento_qt.py
pyinstaller --noconsole --onefile --name antigravity-terminal-windows-x86_64 --paths ..\.. antigravity_qt.py
pyinstaller --noconsole --onefile --name claude-terminal-windows-x86_64 --paths ..\.. claude_qt.py
pyinstaller --noconsole --onefile --name pomo-desk-windows-x86_64 --paths ..\.. pomo_desk_qt.py
pyinstaller --noconsole --onefile --name sholat-hud-windows-x86_64 --paths ..\.. sholat_hud_qt.py
echo Build complete in dist\:
dir /b dist\*-windows-x86_64.exe
pause
