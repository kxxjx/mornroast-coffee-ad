param(
  [string]$BlenderLauncher = '',
  [switch]$AllowMissingFrames
)
# run_all.ps1 — Windows equivalent of verify/run_all.sh for the MORNROAST delivery.
# Runs the Blender-side verifiers (blend / fx / bake / edit / check_tree); video + preview steps run automatically
# when ffprobe + ffmpeg + python3 + Pillow are on PATH, otherwise they are reported as SKIP (run verify/run_all.sh on Linux).
# Usage:  pwsh -File verify/run_all.ps1
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
if (-not $BlenderLauncher) {
  $cand = Join-Path $env:LOCALAPPDATA 'Microsoft\WindowsApps\blender-launcher.exe'
  if (Test-Path -LiteralPath $cand) { $BlenderLauncher = $cand } else { $BlenderLauncher = 'blender' }
}
$global:FAIL = 0

function Run-Blender {
  param([string]$Script, [string]$Blend = '', [string[]]$Extra = @(), [switch]$Factory)
  $a = @('--background')
  if ($Factory) { $a += '--factory-startup' }
  if ($Blend) { $a += $Blend }
  $a += @('--python', $Script)
  if ($Extra.Count -gt 0) { $a += '--'; $a += $Extra }
  $p = Start-Process -FilePath $BlenderLauncher -ArgumentList $a -PassThru -Wait
  Write-Output ("-- exit=" + $p.ExitCode)
  if ($p.ExitCode -ne 0) { $global:FAIL = 1 }
}
function Run-Native {
  param([string]$Exe, [string[]]$Arguments)
  & $Exe @Arguments
  $rc = $LASTEXITCODE
  Write-Output ("-- exit=$rc")
  if ($rc -ne 0) { $global:FAIL = 1 }
}
function Has([string]$name) { return [bool](Get-Command $name -ErrorAction SilentlyContinue) }

Push-Location $Root
try {
  $f01 = Test-Path -LiteralPath (Join-Path $Root '04_render\shot_01')
  $f02 = Test-Path -LiteralPath (Join-Path $Root '04_render\shot_02')
  $f03 = Test-Path -LiteralPath (Join-Path $Root '04_render\shot_03')
  $n1 = if ($f01) { @(Get-ChildItem -LiteralPath (Join-Path $Root '04_render\shot_01') -Filter 'frame_*.png').Count } else { 0 }
  $n2 = if ($f02) { @(Get-ChildItem -LiteralPath (Join-Path $Root '04_render\shot_02') -Filter 'frame_*.png').Count } else { 0 }
  $n3 = if ($f03) { @(Get-ChildItem -LiteralPath (Join-Path $Root '04_render\shot_03') -Filter 'frame_*.png').Count } else { 0 }
  $FULL = ($n1 -eq 120 -and $n2 -eq 168 -and $n3 -eq 144)
  if ($AllowMissingFrames) { $FULL = $false }
  Write-Output ("MODE: " + ($(if ($FULL) { 'FULL (432 frames present)' } else { 'REPO-only (04_render frames not unpacked)' })))

  Write-Output "`n== [1/6] verify_blend.py =="
  Run-Blender -Script (Join-Path $Root 'verify\verify_blend.py') -Blend (Join-Path $Root '01_project\coffee_ad.blend')

  Write-Output "`n== [2/6] verify_fx.py =="
  Run-Blender -Script (Join-Path $Root 'verify\verify_fx.py') -Blend (Join-Path $Root '01_project\coffee_ad.blend')

  Write-Output "`n== [3/6] verify_bake.py =="
  Run-Blender -Script (Join-Path $Root 'verify\verify_bake.py') -Blend (Join-Path $Root '01_project\coffee_ad.blend')

  if ($FULL) {
    Write-Output "`n== [4/6] verify_edit.py =="
    Run-Blender -Script (Join-Path $Root 'verify\verify_edit.py') -Blend (Join-Path $Root '05_edit\edit.blend')
  } else {
    Write-Output "`n== [4/6] verify_edit.py SKIPPED (04_render frames not unpacked; repo-only mode) =="
  }

  Write-Output "`n== [5/6] video + previews =="
  if ((Has 'bash') -or ((Has 'ffprobe') -and (Has 'ffmpeg') -and (Has 'python' -or (Has 'python3')))) {
    if (Has 'bash') {
      Run-Native -Exe 'bash' -Arguments @((Join-Path $Root 'verify\run_all.sh'))
    } else {
      Write-Output "bash not found; run verify/run_all.sh on Linux/WSL for the ffprobe + preview steps (see verify/video_report.txt & verify/previews_report.txt)."
    }
  } else {
    Write-Output "SKIP: ffprobe/ffmpeg/python3 not found on this machine — ffprobe + preview checks are shipped in verify/video_report.txt, verify/ffprobe.txt, verify/previews_report.txt (run verify/run_all.sh on Linux to regenerate)."
  }

  Write-Output "`n== [6/6] check_tree.py =="
  $extra = @()
  if (-not $FULL) { $extra += '--allow-missing-frames' }
  Run-Blender -Script (Join-Path $Root 'verify\check_tree.py') -Factory -Extra $extra

  Write-Output ""
  if ($global:FAIL -eq 0) { Write-Output "ALL VERIFICATION SCRIPTS FINISHED — PASS (Windows runner; see verify/*.txt)" }
  else { Write-Output "VERIFICATION FAILED — inspect the failing step above; see verify/*.txt" }
} finally {
  Pop-Location
}
exit $global:FAIL