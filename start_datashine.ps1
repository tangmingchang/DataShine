# ============================================================
#  DataShine 一键启动脚本（本地安装 / 演示）
#  用法：右键"使用 PowerShell 运行"，或在终端执行：
#        powershell -ExecutionPolicy Bypass -File start_datashine.ps1
#  流程：检测 Python -> 建虚拟环境 -> 装依赖 -> 启动三服务 -> 打开浏览器
# ============================================================
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$GATEWAY = "http://127.0.0.1:8100"

function Step($msg) { Write-Host "`n>> $msg" -ForegroundColor Green }

# ---------- 1. Python ----------
Step "检测 Python 3.10+ ..."
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { Write-Host "未找到 python，请先安装 Python 3.10+ 并勾选 Add to PATH" -ForegroundColor Red; exit 1 }
$ver = (& python -c "import sys; print('%d.%d' % sys.version_info[:2])")
Write-Host "Python $ver 检测成功"

# ---------- 2. 虚拟环境 ----------
Step "准备虚拟环境 .venv ..."
if (-not (Test-Path "$root\.venv")) {
    & python -m venv .venv
    if ($LASTEXITCODE -ne 0) { Write-Host "创建虚拟环境失败" -ForegroundColor Red; exit 1 }
}
$pip = "$root\.venv\Scripts\pip.exe"
$spp = "$root\.venv\Scripts\python.exe"

# ---------- 3. 依赖 ----------
Step "安装依赖（首次约 2-4 分钟，已装过会秒过） ..."
& $pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple --quiet
if ($LASTEXITCODE -ne 0) { Write-Host "依赖安装失败，请检查网络" -ForegroundColor Red; exit 1 }

# Playwright 浏览器内核（采集/渲染用；已存在则跳过）
Step "检查 Playwright Chromium ..."
& $spp -m playwright install chromium --with-deps 2>$null
if ($LASTEXITCODE -ne 0) { & $spp -m playwright install chromium }

# ---------- 4. 启动服务 ----------
Step "启动后端服务（gateway:8100 / analysis:8101 / crawler:8102） ..."
$services = @(
    @{ mod = "services.gateway.gateway_app.main:app";        port = 8100; name = "gateway"  },
    @{ mod = "services.analysis_service.app.main:app";       port = 8101; name = "analysis" },
    @{ mod = "services.crawler_service.app.main:app";        port = 8102; name = "crawler"  }
)
$procs = @()
foreach ($s in $services) {
    # 端口已占用则跳过（服务已在运行）
    $used = (Test-NetConnection -ComputerName 127.0.0.1 -Port $s.port -WarningAction SilentlyContinue).TcpTestSucceeded
    if ($used) { Write-Host "  [$($s.name)] :$($s.port) 已在运行，跳过" -ForegroundColor Yellow; continue }
    $p = Start-Process -FilePath "$root\.venv\Scripts\python.exe" `
        -ArgumentList "-m","uvicorn",$s.mod,"--host","127.0.0.1","--port",$s.port `
        -WorkingDirectory $root -WindowStyle Hidden -PassThru
    $procs += $p
    Write-Host "  [$($s.name)] 启动中 -> http://127.0.0.1:$($s.port)"
}
$procs | ForEach-Object { $_.Id } | Out-File "$root\.datashine_pids" -Encoding ascii

# ---------- 5. 等待就绪并打开浏览器 ----------
Step "等待 gateway 就绪 ..."
$ok = $false
for ($i = 0; $i -lt 40; $i++) {
    try {
        $r = Invoke-WebRequest -Uri $GATEWAY -UseBasicParsing -TimeoutSec 2
        if ($r.StatusCode -eq 200) { $ok = $true; break }
    } catch { Start-Sleep -Milliseconds 500 }
}
if (-not $ok) { Write-Host "gateway 未在 20 秒内就绪，请查看 .venv 下服务日志" -ForegroundColor Red; exit 1 }

Step "启动完成！正在打开浏览器 ..."
Start-Process $GATEWAY
Write-Host @"

============================================================
  DataShine 已启动
  平台入口  : http://127.0.0.1:8100
  停止服务  : 运行 stop_datashine.ps1，或直接关闭本窗口后执行：
              Get-Content .datashine_pids | ForEach-Object { Stop-Process -Id $_ -Force }
============================================================
"@ -ForegroundColor Cyan
