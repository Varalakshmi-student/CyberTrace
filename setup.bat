@echo off
cd /d %~dp0
echo ===== CyberTrace setup (run once, needs internet) =====
where python >nul 2>nul || (echo Python was not found. Install Python 3.12 from python.org and tick Add python.exe to PATH. & pause & exit /b 1)
where node >nul 2>nul || (echo Node.js was not found. Install the LTS version from nodejs.org. & pause & exit /b 1)

echo.
echo [1/4] Backend packages
cd backend
if not exist .venv (
  py -3.12 --version >nul 2>nul && (py -3.12 -m venv .venv) || (python -m venv .venv)
)
call .venv\Scripts\activate
python --version
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (echo Backend install failed. Read the error above. & pause & exit /b 1)
if not exist .env copy .env.example .env >nul
echo.
echo Optional packages, the app still works if these fail
pip install web3
if errorlevel 1 echo web3 not installed: the app will use a database hash chain instead of the Hardhat blockchain.
pip install "psycopg[binary]"
if errorlevel 1 echo psycopg not installed: the app will use SQLite instead of PostgreSQL.
pip install cryptography
if errorlevel 1 echo cryptography not installed: Telegram login encryption (SESSION_PASSPHRASE) will not be available.

echo.
set /p AI=[2/4] Install Hugging Face AI models for sentiment, emotion and sarcasm? About 2 GB. [y/N]: 
if /i "%AI%"=="y" pip install -r requirements-ai.txt
cd ..

echo.
echo [3/4] Frontend packages
cd frontend
call npm install
cd ..

echo.
echo [4/4] Blockchain (Hardhat) packages
cd contracts
call npm install
cd ..

echo.
echo Setup finished. Now double-click start.bat
pause
