$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (!(Test-Path upstream/src/domain/models.py)) { throw 'Run git submodule update --init first' }
python -m unittest -q
if ($LASTEXITCODE) { throw 'Tests failed' }
python -m PyInstaller --clean --noconfirm --windowed --name Sequence --icon icon.ico --add-data "upstream/assets/AwooNcmCefBridge.dll;assets" --add-data "Main.qml;." --add-data "coast.png;." --add-data "icon.ico;." --collect-submodules winrt --collect-submodules pycaw --hidden-import PySide6.QtQuickControls2 app.py
if ($LASTEXITCODE) { throw 'Build failed' }
$dir = "dist/Sequence"
Copy-Item README.md,THIRD_PARTY.md -Destination $dir
$licenses = New-Item -ItemType Directory -Force "$dir/licenses"
$site = python -c "import sysconfig;print(sysconfig.get_path('purelib'))"
Get-ChildItem $site -Directory -Filter '*.dist-info' | ForEach-Object {
    $dest = New-Item -ItemType Directory -Force (Join-Path $licenses $_.Name)
    Get-ChildItem $_.FullName | Where-Object Name -Match '^(LICENSE|NOTICE|COPYING|METADATA)' | Copy-Item -Recurse -Destination $dest
}
$pythonLicense = python -c "import sys,pathlib;print(pathlib.Path(sys.base_prefix)/'LICENSE.txt')"
if(Test-Path $pythonLicense){Copy-Item $pythonLicense "$licenses/Python-LICENSE.txt"}
if ((Get-FileHash "$dir/_internal/assets/AwooNcmCefBridge.dll").Hash -ne 'B98A1014D2050F46AA7B87A7B060AC1D342E3CA82BBF483F6D377E0A427A92E2') { throw 'Unexpected bridge version' }
if (Get-ChildItem $dir -Recurse -File -Include '*.db','*.sqlite*','wall.png','settings.json','*.log') { throw 'Unexpected release contents' }
$zip = 'Sequence-Windows-x64.zip'
tar.exe -a -cf $zip -C dist Sequence
if ($LASTEXITCODE) { throw 'Archive failed' }
"$( (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower() )  $zip" | Set-Content -Encoding ascii SHA256SUMS.txt
