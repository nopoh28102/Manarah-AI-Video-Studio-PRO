$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Assert-Exit { if ($LASTEXITCODE -ne 0) { throw "Command failed: $LASTEXITCODE" } }
py -3.12 -m pip install pyinstaller==6.11.1
Assert-Exit
py -3.12 -m unittest -v
Assert-Exit
py -3.12 -m PyInstaller --noconfirm --onedir --windowed --name ManarahStudio --exclude-module faster_whisper production_studio.py
Assert-Exit
$iscc = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
if (!(Test-Path $iscc)) { throw 'Install Inno Setup 6 first.' }
& $iscc installer.iss
Assert-Exit
