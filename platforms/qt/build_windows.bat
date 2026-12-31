@echo off
pip install -r requirements.txt pyinstaller
pyinstaller --noconsole --onefile --name antigravity-terminal --paths ..\.. antigravity_qt.py
echo Build complete: dist\antigravity-terminal.exe
pause
