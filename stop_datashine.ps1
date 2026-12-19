# 停止 DataShine 本地服务
$ErrorActionPreference = "SilentlyContinue"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$pidFile = "$root\.datashine_pids"
if (Test-Path $pidFile) {
    Get-Content $pidFile | ForEach-Object {
        if ($_ -match '^\d+$') { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }
    }
    Remove-Item $pidFile
    Write-Host "DataShine 服务已停止" -ForegroundColor Green
} else {
    # 兜底：按命令行匹配 uvicorn
    Get-CimInstance Win32_Process -Filter "Name like 'python%'" |
        Where-Object { $_.CommandLine -match 'uvicorn.*(8100|8101|8102)' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
    Write-Host "已按端口清理残留 uvicorn 进程" -ForegroundColor Green
}
