@echo off
cd /d %~dp0
if not exist backend\.venv (echo Run setup.bat first. & pause & exit /b 1)
if not exist frontend\node_modules (echo Run setup.bat first. & pause & exit /b 1)

if exist contracts\node_modules (
  echo Starting local blockchain and deploying the EvidenceRegistry contract...
  start "CyberTrace Blockchain" /min cmd /k "cd /d %~dp0contracts && npx hardhat node"
  timeout /t 10 >nul
  pushd contracts
  call npx hardhat run scripts/deploy.js --network localhost
  popd
)

start "CyberTrace Backend" cmd /k "cd /d %~dp0backend && call .venv\Scripts\activate && uvicorn app.main:app --host 127.0.0.1 --port 8765"
start "CyberTrace Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"
timeout /t 8 >nul
start http://localhost:5173
echo CyberTrace is starting at http://localhost:5173  (close the three black windows to stop)
