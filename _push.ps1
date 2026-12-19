# -*- coding: utf-8 -*-
# Push in batches with retries (unstable GitHub TLS from CN)
$ErrorActionPreference = "Continue"
$px = "http://127.0.0.1:7890"
$h  = "!gh auth git-credential"
$common = @("-c","http.proxy=$px","-c","https.proxy=$px","-c","credential.helper=$h",
            "-c","http.postBuffer=524288000","-c","http.version=HTTP/1.1",
            "-c","http.lowSpeedLimit=0","-c","http.lowSpeedTime=600")

function Push-Try {
    param([int]$n = 6)
    for ($i = 1; $i -le $n; $i++) {
        Write-Output "push attempt $i ..."
        git @common push -f origin main 2>&1 | Select-Object -Last 2 | Write-Output
        if ($LASTEXITCODE -eq 0) { Write-Output "PUSH OK"; return $true }
        Start-Sleep -Seconds 5
    }
    Write-Output "PUSH FAILED"
    return $false
}

$name = "Tang Mingchang"
$mail = "2524981693@qq.com"

# reset the single commit, keep worktree
git update-ref -d HEAD 2>&1 | Out-Null
git reset -q 2>&1 | Out-Null

# batch 1: code (exclude papers pdf and video)
git add -A 2>&1 | Out-Null
git reset -q -- services/gateway/gateway_app/static/papers 2>&1 | Out-Null
git reset -q -- "DataShine演示视频-2min.mp4" 2>&1 | Out-Null
git -c user.name=$name -c user.email=$mail commit -q -m "DataShine platform: core services, UI, analysis and showcase sources"
$cnt = (git ls-files | Measure-Object).Count
Write-Output "batch1 tracked files: $cnt"
if (-not (Push-Try 6)) { exit 1 }

# batch 2: literature PDFs
git add -A -- services/gateway/gateway_app/static/papers 2>&1 | Out-Null
git -c user.name=$name -c user.email=$mail commit -q -m "Literature library: 10 papers for the reading workspace"
Write-Output "batch2 pushing papers ..."
if (-not (Push-Try 6)) { exit 1 }

# batch 3: demo video
git add -A -- "DataShine演示视频-2min.mp4" 2>&1 | Out-Null
git -c user.name=$name -c user.email=$mail commit -q -m "Demo video: 2-minute cut with user-supplied soundtrack"
Write-Output "batch3 pushing video ..."
if (-not (Push-Try 6)) { exit 1 }

Write-Output "=== ALL PUSHED ==="
git log --oneline -5
git status --short | Measure-Object | Select-Object -ExpandProperty Count
