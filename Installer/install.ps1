# VoixLocale - installateur Windows (sans droits administrateur)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$root   = Join-Path $env:LOCALAPPDATA "VoixLocale"
$pyDir  = Join-Path $root "python"
$py     = Join-Path $pyDir "python.exe"
$pyw    = Join-Path $pyDir "pythonw.exe"
$appDir = Join-Path $root "app"
$src    = Join-Path $PSScriptRoot "..\voixlocale"
$req    = Join-Path $PSScriptRoot "..\requirements.txt"

Write-Host ""
Write-Host "  VoixLocale - installation" -ForegroundColor Cyan
Write-Host "  Dossier : $root"
Write-Host ""

New-Item -ItemType Directory -Force -Path $root | Out-Null

if (-not (Test-Path $py)) {
  Write-Host "[1/4] Telechargement de Python 3.11 (environ 25 Mo)..."
  $exe = Join-Path $env:TEMP "python-3.11.9-amd64.exe"
  Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe" -OutFile $exe
  Write-Host "[1/4] Installation de Python dans l'application..."
  $a = "/quiet InstallAllUsers=0 Include_pip=1 Include_test=0 Include_launcher=0 Shortcuts=0 AssociateFiles=0 PrependPath=0 TargetDir=`"$pyDir`""
  Start-Process -FilePath $exe -ArgumentList $a -Wait
  if (-not (Test-Path $py)) { throw "L'installation de Python a echoue." }
} else {
  Write-Host "[1/4] Python deja installe."
}

Write-Host "[2/4] Copie de l'application..."
New-Item -ItemType Directory -Force -Path $appDir | Out-Null
Copy-Item -Recurse -Force "$src\*" $appDir
Copy-Item -Force "$PSScriptRoot\..\voixlocale.ico" $appDir

Write-Host "[3/4] Installation des composants (environ 400 Mo, une seule fois)..."
& $py -m pip install --upgrade pip --quiet
& $py -m pip install --quiet --no-warn-script-location -r $req
if ($LASTEXITCODE -ne 0) { throw "L'installation des composants a echoue." }

Write-Host "[4/4] Creation de l'icone..."
$sh = New-Object -ComObject WScript.Shell
foreach ($dir in @([Environment]::GetFolderPath("Desktop"),
                   (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"))) {
  $lnk = $sh.CreateShortcut((Join-Path $dir "VoixLocale.lnk"))
  $lnk.TargetPath       = $pyw
  $lnk.Arguments        = "`"$appDir\__main__.py`""
  $lnk.WorkingDirectory = $appDir
  $lnk.Description      = "VoixLocale - synthese vocale et transcription hors ligne"
  $lnk.IconLocation     = "$appDir\voixlocale.ico"
  $lnk.Save()
}

Write-Host ""
Write-Host "  Installation terminee." -ForegroundColor Green
Write-Host "  Double-clique sur l'icone VoixLocale de ton Bureau."
Write-Host "  Les modeles (environ 400 Mo) se telechargent au premier lancement."
Write-Host ""
