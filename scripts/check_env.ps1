# Kiểm tra nhanh (hook SessionStart). Chỉ in thông tin khi đang mở thư mục dự án video. Không cài gì.
$ErrorActionPreference = "SilentlyContinue"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$cwd = (Get-Location).Path
$proj = $null
$d = Get-Item $cwd
while ($d) { if (Test-Path (Join-Path $d.FullName "video-goc")) { $proj = $d.FullName; break }; $d = $d.Parent }

$plugin = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$marker = Join-Path $env:LOCALAPPDATA "spa-video\setup.json"
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')

$miss = @()
if (-not (Get-Command ffmpeg)) { $miss += "ffmpeg" }
$py = $null
foreach ($c in 'python','py') { $cmd = Get-Command $c; if ($cmd -and $cmd.Source -notlike '*WindowsApps*') { $py = $c; break } }
if (-not $py) { $miss += "Python" }
if (-not (Get-Command node)) { $miss += "Node.js" }
if (-not (Test-Path $marker)) { $miss += "chưa chạy cài đặt" }

if (-not $proj -and -not $miss.Count) { exit 0 }   # không phải thư mục video và máy đã đủ -> im lặng

Write-Output "[spa-video] Plugin: $plugin"
Write-Output "[spa-video] Scripts: $plugin\scripts  (chạy: python `"$plugin\scripts\<ten>.py`")"
if ($proj) { Write-Output "[spa-video] Thư mục dự án video: $proj" }
if ($miss.Count) {
    Write-Output "[spa-video] Máy này còn thiếu: $($miss -join ', '). Hãy nhắc người dùng gõ /cai-dat-video trước khi dựng video."
} elseif ($proj) {
    Write-Output "[spa-video] Môi trường đã sẵn sàng. Lệnh: /edit-video, /phong-cach-video, /brand-video, /huong-dan-video, /cai-dat-video."
}
exit 0
