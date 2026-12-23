@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ============================================================
echo   Cai dat ung dung phat hien dau hieu lua dao - ban minh hoa
echo ============================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo [LOI] Khong tim thay Python tren may.
  echo Hay cai Python 3.11 tu https://www.python.org/downloads/
  echo Khi cai nho tick o "Add python.exe to PATH", sau do chay lai file nay.
  pause
  exit /b 1
)
for /f "delims=" %%V in ('python --version 2^>^&1') do echo Phien ban: %%V

if not exist ".venv\Scripts\python.exe" (
  echo Dang tao moi truong ao .venv ...
  python -m venv .venv
  if errorlevel 1 (
    echo [LOI] Khong tao duoc moi truong .venv.
    pause
    exit /b 1
  )
)

echo Dang cai thu vien tu requirements.txt, lan dau co the mat vai phut ...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo [LOI] Cai thu vien that bai. Kiem tra ket noi mang roi thu lai.
  pause
  exit /b 1
)

if not exist ".env" (
  if exist ".env.example" (
    copy /Y ".env.example" ".env" >nul
    echo.
    echo Da tao file .env tu .env.example.
    echo Neu muon bat nhan xet Google Gemini, mo file .env va dien GEMINI_API_KEY.
    echo Khong dien cung khong sao: ung dung van chay binh thuong.
  )
)

echo.
echo ============================================================
echo   Cai dat xong. Nhay dup chay_ung_dung.bat de mo ung dung.
echo ============================================================
pause
