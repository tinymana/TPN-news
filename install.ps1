# TPN News for the streaming PC. In PowerShell:   irm https://raw.githubusercontent.com/tinymana/TPN-news/main/install.ps1 | iex
# Run it again any time to get the newest version. Your settings, key and recordings are kept.
$ErrorActionPreference = "Stop"; $ProgressPreference = "SilentlyContinue"; [Net.ServicePointManager]::SecurityProtocol = "Tls12"
$Dir = Join-Path $HOME "tpn-news"; $Tmp = Join-Path $env:TEMP "tpn-news-new"
Write-Host ""; Write-Host "=== TPN News setup ===" -ForegroundColor Cyan
$Weather = @((Join-Path $HOME "yourweather-voice"), "D:\yourweather-voice") | Where-Object { Test-Path (Join-Path $_ ".venv\Scripts\python.exe") } | Select-Object -First 1
if (-not $Weather) { Write-Host "Your Weather Live's voices aren't on this PC yet, and TPN News shares them. Install those first, then run this again." -ForegroundColor Red; return }
$Py = Join-Path $Weather ".venv\Scripts\python.exe"
Write-Host "Downloading the show..."
Remove-Item $Tmp -Recurse -Force -ErrorAction SilentlyContinue; New-Item -ItemType Directory -Force $Tmp | Out-Null
Invoke-WebRequest "https://github.com/tinymana/TPN-news/archive/refs/heads/main.zip" -OutFile "$Tmp\news.zip" -UseBasicParsing
Expand-Archive "$Tmp\news.zip" $Tmp -Force; $New = Get-ChildItem $Tmp -Directory | Select-Object -First 1
if (-not (Test-Path (Join-Path $New.FullName "newsroom\server.py"))) { throw "The download didn't arrive whole. Run this again." }
# stop the copy that's running, and only that one
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like "*newsroom.server*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
New-Item -ItemType Directory -Force $Dir | Out-Null
$Mine = Join-Path $Dir "settings.json"; $Had = Test-Path $Mine; if ($Had) { Copy-Item $Mine "$Tmp\settings.json" -Force }
Copy-Item (Join-Path $New.FullName "*") $Dir -Recurse -Force
if ($Had) { Copy-Item "$Tmp\settings.json" $Mine -Force }
$Uv = @((Get-Command uv -ErrorAction SilentlyContinue).Source, (Join-Path $HOME ".local\bin\uv.exe")) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if ($Uv) { & $Uv pip install -q --python $Py tzdata } else { & $Py -m pip install -q tzdata }
if ($LASTEXITCODE -ne 0) { throw "One small piece (tzdata) didn't install. Check the internet connection and run this again." }
$Env1 = Join-Path $Dir ".env"
if (-not (Test-Path $Env1)) {
  $Key = $null
  foreach ($p in (Join-Path $HOME "redacted\.env"), "D:\redacted\.env") { if (-not $Key -and (Test-Path $p)) { $m = Select-String -Path $p -Pattern '^ANTHROPIC_API_KEY=(\S+)' | Select-Object -First 1; if ($m) { $Key = $m.Matches[0].Groups[1].Value } } }
  $Use = "n"
  if ($Key) { Write-Host ""; Write-Host "The news is free to run as it is: Hugh reads each story's one-line report."; Write-Host "With your REDACTED Claude key he gets fuller scripts, for at most 2 dollars a day." ; $Use = Read-Host "Use that key for TPN News too? (y/n)" }
  if ($Use -match '^[yY]') { Set-Content $Env1 "ANTHROPIC_API_KEY=$Key" -Encoding ascii } else { Set-Content $Env1 "ANTHROPIC_API_KEY=" -Encoding ascii }
}
# the voice model Weather already downloaded
$Models = Join-Path $Weather "models"; $Hf = if (Test-Path $Models) { "set HF_HOME=$Models`r`n" } else { "" }
$Bat = "@echo off`r`ntitle TPN News`r`n$($Hf)set PYTHONUTF8=1`r`ncd /d `"$Dir`"`r`n:again`r`n`"$Py`" -m newsroom.server`r`necho.`r`necho TPN News stopped. Starting it again in 15 seconds. Close this window to stop it for good.`r`ntimeout /t 15`r`ngoto again`r`n"
Set-Content (Join-Path $Dir "START_NEWS.bat") $Bat -Encoding ascii
$Desk = [Environment]::GetFolderPath("Desktop"); Copy-Item (Join-Path $Dir "START_NEWS.bat") (Join-Path $Desk "Start TPN News.bat") -Force
Remove-Item $Tmp -Recurse -Force -ErrorAction SilentlyContinue
Write-Host ""; Write-Host "Done. Starting TPN News. Next time, use 'Start TPN News' on your desktop." -ForegroundColor Green
Write-Host "In OBS, add a Browser source, 1920 x 1080, with this address:  http://127.0.0.1:8007/studio/?obs"
Start-Process (Join-Path $Desk "Start TPN News.bat")
