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
$update = @()   # bản plugin mới cần cài thêm
$prevErr = @()
if (-not (Test-Path $marker)) { $miss += "chưa chạy cài đặt" }
else {
    $m = Get-Content -Raw -Encoding UTF8 $marker | ConvertFrom-Json
    $need = Get-Content -Raw -Encoding UTF8 (Join-Path $plugin "scripts\setup-rev.json") | ConvertFrom-Json
    $have = 1
    if ($m.setup_rev) { $have = [int]$m.setup_rev } elseif ($m.PSObject.Properties.Name -contains 'deepfilternet') { $have = 2 }
    if ($need -and $have -lt [int]$need.rev) {
        foreach ($r in ($have + 1)..([int]$need.rev)) { $update += $need.lich_su."$r" }
    }
    # đã cài lọc ồn nhưng file bị mất
    if ($m.deepfilternet -and -not (Test-Path (Join-Path $env:LOCALAPPDATA "spa-video\bin\deep-filter.exe"))) { $miss += "DeepFilterNet (lọc ồn)" }
    if ($m.giong_doc -and -not (Test-Path (Join-Path $m.giong_doc "moi-truong\Scripts\python.exe"))) { $miss += "giọng đọc Trúc Ly (lồng tiếng)" }
    if ($m.loi) { $prevErr = @($m.loi) }
}

if (-not $proj -and -not $miss.Count -and -not $update.Count) { exit 0 }   # không phải thư mục video và máy đã đủ -> im lặng

Write-Output "[spa-video] Plugin: $plugin"
Write-Output "[spa-video] Scripts: $plugin\scripts  (chạy: python `"$plugin\scripts\<ten>.py`")"
if ($proj) { Write-Output "[spa-video] Thư mục dự án video: $proj" }
if ($update.Count) {
    Write-Output "[spa-video] Plugin vừa được cập nhật và cần cài thêm công cụ: $($update -join '; '). Hãy nhắc người dùng gõ /cai-dat-video (chỉ cài phần còn thiếu, vài phút). Video vẫn dựng được nhưng thiếu tính năng mới cho tới khi cài."
}
if ($miss.Count) {
    Write-Output "[spa-video] Máy này còn thiếu: $($miss -join ', '). Hãy nhắc người dùng gõ /cai-dat-video trước khi dựng video."
} elseif ($prevErr.Count -and $proj) {
    Write-Output "[spa-video] Lần cài đặt trước còn lỗi: $($prevErr -join '; '). Có thể chạy lại /cai-dat-video."
} elseif ($proj -and -not $update.Count) {
    Write-Output "[spa-video] Môi trường đã sẵn sàng. Lệnh: /edit-video, /phong-cach-video, /xu-huong-video, /brand-video, /huong-dan-video, /cai-dat-video."
}
exit 0
