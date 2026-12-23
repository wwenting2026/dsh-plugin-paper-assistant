@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv || python -m venv .venv || goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
if not exist ".env" copy ".env.example" ".env"
".venv\Scripts\python.exe" -m streamlit run app.py --server.address 127.0.0.1
exit /b
:fail
echo Check Python 3.12 and the package download connection.
pause
exit /b 1
