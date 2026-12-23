@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "PORT=%~1"
if "%PORT%"=="" set "PORT=8000"

set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Chua co moi truong .venv, se dung Python he thong neu co.
  echo Khuyen nghi chay cai_dat.bat mot lan de cai du thu vien.
  where python >nul 2>nul
  if errorlevel 1 (
    echo [LOI] Khong tim thay Python. Hay chay cai_dat.bat truoc.
    pause
    exit /b 1
  )
  set "PY=python"
)

if not exist "models\scam_model.joblib" (
  echo Chua co mo hinh, dang huan luyen lan dau ...
  "%PY%" -X utf8 train.py
  if errorlevel 1 (
    echo [LOI] Huan luyen that bai.
    pause
    exit /b 1
  )
)

set "PYTHONUTF8=1"
echo ============================================================
echo   Ung dung minh hoa phat hien dau hieu lua dao
echo   Dia chi: http://127.0.0.1:%PORT%
echo   Giu cua so nay mo trong khi su dung. Nhan Ctrl+C de dung.
echo ============================================================
echo.
if /i not "%NO_BROWSER%"=="1" (
  start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for($i=0;$i -lt 240;$i++){try{$c=New-Object Net.Sockets.TcpClient('127.0.0.1',%PORT%);$c.Close();break}catch{Start-Sleep -Milliseconds 500}}; Start-Process 'http://127.0.0.1:%PORT%'"
)
"%PY%" -X utf8 app.py --host 127.0.0.1 --port %PORT%
if errorlevel 1 (
  echo.
  echo [LOI] Ung dung da dung. Xem thong bao phia tren.
  pause
)
