@echo off
REM Construit VoixLocale.exe (a executer sur Windows, une seule fois)
REM Prerequis : Python 3.11 installe (python.org). Aucun droit admin necessaire.
setlocal
cd /d "%~dp0.."

if not exist venv-build (
  python -m venv venv-build || goto :err
)
call venv-build\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install pyinstaller -r requirements.txt || goto :err

pyinstaller --noconfirm --clean --windowed --name VoixLocale ^
  --icon "voixlocale.ico" ^
  --collect-all kokoro_onnx --collect-all piper --collect-all faster_whisper ^
  --collect-all onnxruntime --collect-all espeakng_loader --collect-all av ^
  voixlocale\__main__.py || goto :err

echo.
echo Build termine : dist\VoixLocale\VoixLocale.exe
echo Pour un installateur unique, installe Inno Setup puis compile Installer\voixlocale.iss
pause
exit /b 0

:err
echo.
echo Echec du build. Copie le message d'erreur ci-dessus.
pause
exit /b 1
