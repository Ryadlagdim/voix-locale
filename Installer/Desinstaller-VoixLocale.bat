@echo off
REM Supprime l'application et ses modeles (rien d'autre n'est touche).
set "TARGET=%LOCALAPPDATA%\VoixLocale"
echo Suppression de %TARGET% ...
if exist "%TARGET%" rmdir /s /q "%TARGET%"
del "%USERPROFILE%\Desktop\VoixLocale.lnk" 2>nul
echo Termine.
pause
