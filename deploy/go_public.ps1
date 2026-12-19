# DataShine 一键公网（内网穿透，无需服务器）
# 用法：powershell -ExecutionPolicy Bypass -File deploy\go_public.ps1
#
# 首选 cpolar（国内快，需免费注册一次）：
#   1) https://dashboard.cpolar.com/get-started 注册
#   2) 下载 Windows 版并安装（或解压到 PATH）
#   3) cpolar authtoken <你的token>     （控制台 Authtoken 页可查）
#   之后运行本脚本即可。
#
# 未装 cpolar 时自动回退 localtunnel（免注册，但国内访客可能较慢，
# 且首次访问需输入你本机的公网 IP 作为 tunnel 密码）。

$ErrorActionPreference = "Stop"
$port = 8100

Write-Host "[1/2] 检查本机 DataShine 网关 (127.0.0.1:$port)..."
try {
  $null = Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$port" -TimeoutSec 4
  Write-Host "  服务在线" -ForegroundColor Green
} catch {
  Write-Host "  8100 未响应。请先启动三个服务（README 快速开始），再运行本脚本。" -ForegroundColor Red
  exit 1
}

Write-Host "[2/2] 建立公网隧道..."
if (Get-Command cpolar -ErrorAction SilentlyContinue) {
  Write-Host "使用 cpolar（隧道信息见下方输出，把 https://xxx.cpolar.cn 发给别人即可）"
  cpolar http $port
} else {
  Write-Host "未检测到 cpolar，改用 localtunnel（npx 下载中）..."
  Write-Host "提示：访客首次打开链接需输入你的公网 IP（百度搜“我的IP”查询）"
  npx --yes localtunnel --port $port
}
