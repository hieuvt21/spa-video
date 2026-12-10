# Cài đặt mọi thứ plugin spa-video cần trên một máy Windows. Chạy lại nhiều lần cũng an toàn (bỏ qua phần đã có).
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1 -ProjectDir C:\video-claude [-Gpu] [-Model] [-NoDenoise] [-SkipTest]
param(
    [string]$ProjectDir = "C:\video-claude",
    [switch]$Gpu,        # cài thư viện CUDA để phiên âm bằng card NVIDIA
    [switch]$Model,      # tải sẵn model phiên âm large-v3-turbo (~1.6GB)
    [switch]$NoDenoise,  # không cài bộ lọc ồn DeepFilterNet
    [switch]$SkipTest    # bỏ qua bước chạy thử
)
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$HF = "0.10.28"
$DF = "0.5.6"
$DF_SHA = "75E11FA16445F560CB6B021521DDB89E89270D13B83089705D98776F58FD7915"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$fail = @()

function Update-PathEnv { $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') }
function Write-Step($m) { Write-Host "`n== $m" }
function Write-Ok($m) { Write-Host "   [OK] $m" }
function Write-Bad($m) { Write-Host "   [LOI] $m"; $script:fail += $m }
function Install-Winget($id, $extra = @()) {
    Write-Host "   Cài $id qua winget..."
    winget install -e --id $id --accept-source-agreements --accept-package-agreements --silent @extra | Out-Null
    Update-PathEnv
}
function Get-Python {
    foreach ($c in 'python', 'py') {
        $cmd = Get-Command $c -ErrorAction SilentlyContinue
        if (-not $cmd -or $cmd.Source -like '*WindowsApps*') { continue }
        $v = & $c -c "import sys;print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($v -and [version]$v -ge [version]'3.10') { return $c }
    }
    return $null
}

Update-PathEnv
if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Write-Bad "Không có winget (App Installer). Cài từ Microsoft Store rồi chạy lại." }

Write-Step "1/9 ffmpeg"
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { Install-Winget "Gyan.FFmpeg" }
if (Get-Command ffmpeg -ErrorAction SilentlyContinue) { Write-Ok ((ffmpeg -hide_banner -version | Select-Object -First 1)) } else { Write-Bad "ffmpeg chưa cài được" }

Write-Step "2/9 Python 3.10+"
$py = Get-Python
if (-not $py) { Install-Winget "Python.Python.3.12" @('--scope', 'user'); $py = Get-Python }
if ($py) { Write-Ok (& $py --version) } else { Write-Bad "Python chưa cài được"; exit 1 }

Write-Step "3/9 Thư viện Python"
# opencv 5.x bỏ bộ nhận diện mặt Haar -> ghim 4.x
& $py -m pip install --upgrade --quiet faster-whisper pyyaml pillow numpy "opencv-python-headless<5" yt-dlp edge-tts pillow-heif 2>&1 | Select-String -NotMatch 'notice|RemoteException' | ForEach-Object { Write-Host "   $_" }
$chk = & $py -c "import faster_whisper, yaml, PIL, numpy, cv2, yt_dlp, edge_tts, pillow_heif; cv2.CascadeClassifier; print('ok')" 2>&1
if ($chk -match 'ok') { Write-Ok "faster-whisper, pyyaml, pillow, numpy, opencv, yt-dlp, edge-tts (giọng đọc AI), pillow-heif (ảnh iPhone)" } else { Write-Bad "Thư viện Python lỗi: $chk" }

Write-Step "4/9 Node.js 22.19+"
$nodeOk = $false
if (Get-Command node -ErrorAction SilentlyContinue) { $nodeOk = [version]((node -v).TrimStart('v')) -ge [version]'22.19' }
if (-not $nodeOk) { Install-Winget "OpenJS.NodeJS.LTS"; if (Get-Command node -ErrorAction SilentlyContinue) { $nodeOk = [version]((node -v).TrimStart('v')) -ge [version]'22.19' } }
if ($nodeOk) { Write-Ok "Node $(node -v)" } else { Write-Bad "Cần Node.js 22.19 trở lên (đồ hoạ HyperFrames sẽ tắt, video vẫn dựng được)" }

Write-Step "5/9 HyperFrames $HF + Chrome để render"
if ($nodeOk) {
    npx --yes "hyperframes@$HF" telemetry disable 2>$null | Out-Null
    npx --yes "hyperframes@$HF" browser ensure 2>$null | Out-Null
    $p = npx --yes "hyperframes@$HF" browser path 2>$null | Select-Object -Last 1
    if ($p -and (Test-Path $p.Trim())) { Write-Ok "HyperFrames $HF, Chrome: $($p.Trim())" } else { Write-Bad "HyperFrames/Chrome chưa sẵn sàng" }
}

Write-Step "6/9 GPU (tuỳ chọn)"
$hasNvidia = [bool](Get-Command nvidia-smi -ErrorAction SilentlyContinue)
if ($Gpu -and $hasNvidia) {
    & $py -m pip install --upgrade --quiet nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*" 2>&1 | Select-String -NotMatch 'notice|RemoteException' | ForEach-Object { Write-Host "   $_" }
    Write-Ok "Đã cài thư viện CUDA cho phiên âm"
} elseif ($hasNvidia) { Write-Host "   Có card NVIDIA. Thêm -Gpu để phiên âm nhanh hơn (tải ~1GB)." }
else { Write-Host "   Không có card NVIDIA - phiên âm chạy bằng CPU." }

Write-Step "7/9 Lọc ồn DeepFilterNet $DF"
if ($NoDenoise) { Write-Host "   Bỏ qua (-NoDenoise)." }
else {
    $dfDir = Join-Path $env:LOCALAPPDATA "spa-video\bin"
    $dfExe = Join-Path $dfDir "deep-filter.exe"
    $ok = (Test-Path $dfExe) -and ((Get-FileHash $dfExe -Algorithm SHA256).Hash -eq $DF_SHA)
    if (-not $ok) {
        New-Item -ItemType Directory -Force $dfDir | Out-Null
        $tmp = "$dfExe.download"
        Write-Host "   Tải deep-filter.exe (~26MB) từ github.com/Rikorose/DeepFilterNet ..."
        try {
            Invoke-WebRequest -Uri "https://github.com/Rikorose/DeepFilterNet/releases/download/v$DF/deep-filter-$DF-x86_64-pc-windows-msvc.exe" -OutFile $tmp -UserAgent "spa-video-setup" -UseBasicParsing
            if ((Get-FileHash $tmp -Algorithm SHA256).Hash -eq $DF_SHA) { Move-Item -Force $tmp $dfExe; $ok = $true }
            else { Remove-Item $tmp -Force; Write-Bad "deep-filter.exe tải về sai mã SHA256 - đã xoá, bỏ qua lọc ồn" }
        } catch { Write-Bad "Không tải được DeepFilterNet: $($_.Exception.Message)" }
    }
    if ($ok) { Write-Ok "DeepFilterNet $DF (đã kiểm tra SHA256): $dfExe" }
}

Write-Step "8/9 Model phiên âm"
if ($Model) {
    & $py -c "from faster_whisper import WhisperModel; WhisperModel('large-v3-turbo', device='cpu', compute_type='int8'); print('ok')" 2>&1 | Select-Object -Last 1 | ForEach-Object { Write-Host "   $_" }
} else { Write-Host "   Bỏ qua (model sẽ tự tải ở lần phiên âm đầu tiên, ~1.6GB)." }

Write-Step "9/9 Thư mục dự án $ProjectDir"
& $py "$here\init_project.py" --dir $ProjectDir

if (-not $SkipTest) {
    Write-Step "Chạy thử toàn bộ quy trình"
    Push-Location $ProjectDir
    & $py "$here\selftest.py"
    if ($LASTEXITCODE -ne 0) { Write-Bad "Chạy thử thất bại (xem lỗi ở trên)" }
    Pop-Location
}

$marker = Join-Path $env:LOCALAPPDATA "spa-video\setup.json"
New-Item -ItemType Directory -Force (Split-Path $marker) | Out-Null
$rev = (Get-Content -Raw -Encoding UTF8 (Join-Path $here "setup-rev.json") | ConvertFrom-Json).rev
@{ setup_rev = $rev; hyperframes = $HF; deepfilternet = $(if ($NoDenoise) { $null } else { $DF }); python = $py; project = $ProjectDir; gpu = [bool]($Gpu -and $hasNvidia); date = (Get-Date -Format s); loi = $fail } |
    ConvertTo-Json | Set-Content -Encoding UTF8 $marker

Write-Host ""
if ($fail.Count) { Write-Host "XONG NHƯNG CÒN LỖI:"; $fail | ForEach-Object { Write-Host " - $_" }; exit 2 }
Write-Host "XONG: máy đã sẵn sàng. Mở Claude Code tại $ProjectDir và gõ /edit-video"
