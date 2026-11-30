# Build GreylineHub-win64 setup.exe. Run on Windows with the .NET 8 SDK.
# Inno Setup 6 is required only when -Installer is set.
param(
    [string]$PythonVersion = "3.12.10",
    [switch]$Installer
)
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = (Resolve-Path (Join-Path $here "..\..")).Path
$build = Join-Path $here "build"
$publish = Join-Path $build "publish"
$pythonDir = Join-Path $build "python"
$appDir = Join-Path $build "app"

if (Test-Path $build) {
    Remove-Item -LiteralPath $build -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $pythonDir, $appDir, $publish | Out-Null

$zip = Join-Path $build "python-embed.zip"
$zipUrl = "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-embed-amd64.zip"
Write-Host "Downloading $zipUrl"
Invoke-WebRequest -Uri $zipUrl -OutFile $zip
Expand-Archive -LiteralPath $zip -DestinationPath $pythonDir
$pth = Get-ChildItem -LiteralPath $pythonDir -Filter "python*._pth" | Select-Object -First 1
if (-not $pth) {
    throw "The embeddable Python zip has no ._pth file."
}
$lines = @(Get-Content -LiteralPath $pth.FullName)
if ($lines -notcontains "..\app") {
    $lines += "..\app"
}
Set-Content -LiteralPath $pth.FullName -Value $lines -Encoding ascii

Copy-Item -LiteralPath (Join-Path $repo "greyline_hub") -Destination (Join-Path $appDir "greyline_hub") -Recurse
Copy-Item -LiteralPath (Join-Path $repo "config.example.json") -Destination (Join-Path $appDir "config.example.json")

# Windows CPython has no IANA database. zoneinfo imports the tzdata package.
$tzMeta = Invoke-RestMethod "https://pypi.org/pypi/tzdata/json"
$tzWheel = $tzMeta.urls | Where-Object { $_.packagetype -eq "bdist_wheel" } | Select-Object -First 1
if (-not $tzWheel) {
    throw "Could not find a tzdata wheel on PyPI."
}
$tzZip = Join-Path $build "tzdata.zip"
Invoke-WebRequest -Uri $tzWheel.url -OutFile $tzZip
$tzUnpack = Join-Path $build "tzdata-wheel"
Expand-Archive -LiteralPath $tzZip -DestinationPath $tzUnpack
Copy-Item -LiteralPath (Join-Path $tzUnpack "tzdata") -Destination (Join-Path $appDir "tzdata") -Recurse
Get-ChildItem -LiteralPath $appDir -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
Get-ChildItem -LiteralPath $appDir -Recurse -Filter "*.pyc" | Remove-Item -Force

$proj = Join-Path $here "GreylineHub.Win\GreylineHub.Win.csproj"
dotnet publish $proj -c Release -r win-x64 --self-contained true -o $publish `
    -p:PublishSingleFile=true `
    -p:IncludeNativeLibrariesForSelfExtract=true `
    -p:DebugType=none `
    -p:DebugSymbols=false
if ($LASTEXITCODE -ne 0) {
    throw "dotnet publish failed ($LASTEXITCODE)"
}
Copy-Item -LiteralPath (Join-Path $publish "GreylineHub.exe") -Destination (Join-Path $publish "GreylineHub.scr")

$version = (& python -c "import sys; sys.path.insert(0, r'$repo'); from greyline_hub import __version__; print(__version__)").Trim()
if (-not $version) {
    throw "Could not read greyline_hub.__version__"
}
Write-Host "Greyline Hub $version"

if (-not $Installer) {
    Write-Host "Published $publish (pass -Installer to build the setup.exe)"
    return
}

$iscc = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
if (-not $iscc) {
    throw "Inno Setup 6 (ISCC.exe) was not found. Install it, then rerun with -Installer."
}
& $iscc "/DMyAppVersion=$version" (Join-Path $here "greyline-hub.iss")
if ($LASTEXITCODE -ne 0) {
    throw "ISCC failed ($LASTEXITCODE)"
}
Write-Host "Installer is in $(Join-Path $here 'dist')"
