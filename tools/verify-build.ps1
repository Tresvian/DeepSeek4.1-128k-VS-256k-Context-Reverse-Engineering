#requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$SourceDir,
    [Parameter(Mandatory)][string]$Output
)

$ErrorActionPreference = 'Stop'
$sourceRoot = (Resolve-Path -LiteralPath $SourceDir).Path
$sources = @(Get-ChildItem -LiteralPath $sourceRoot -Filter '*.cpp' -File -Recurse | Sort-Object FullName)
if (-not $sources.Count) { throw "No C++ sources found under $sourceRoot" }
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
if (-not (Test-Path -LiteralPath $vswhere)) { throw "vswhere not found: $vswhere" }
$cl = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -find '**\Hostx64\x64\cl.exe'
if (-not $cl) { throw 'MSVC x64 compiler not found.' }
$cl = @($cl)[0].Trim()
$vcIndex = $cl.IndexOf('\VC\', [StringComparison]::OrdinalIgnoreCase)
if ($vcIndex -lt 0) { throw "Cannot derive Visual Studio root from $cl" }
$vcvars = Join-Path $cl.Substring(0, $vcIndex + 3) 'Auxiliary\Build\vcvars64.bat'
$outputPath = [IO.Path]::GetFullPath($Output)
$objects = Join-Path (Split-Path -Parent $outputPath) 'obj'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outputPath),$objects | Out-Null
$quoted = $sources | ForEach-Object { '"' + $_.FullName + '"' }
$compile = 'cl /nologo /O2 /GL /std:c++20 /EHsc /MT /W4 /permissive- /DWIN32_LEAN_AND_MEAN /DNOMINMAX /DNDEBUG ' +
           '/I"' + $sourceRoot + '" ' + ($quoted -join ' ') + ' /Fe:"' + $outputPath + '" /Fo:"' + $objects + '\\" ' +
           '/link /LTCG /OPT:REF /OPT:ICF /INCREMENTAL:NO /DEBUG:NONE ws2_32.lib'
& $env:ComSpec /d /s /c ('call "' + $vcvars + '" >nul && ' + $compile)
if ($LASTEXITCODE -ne 0) { throw "MSVC build failed with exit code $LASTEXITCODE" }
Get-Item -LiteralPath $outputPath | Select-Object FullName,Length
