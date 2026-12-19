$ErrorActionPreference = "Continue"
$name = "Tang Mingchang"; $mail = "2524981693@qq.com"
$vn = "DataShine" + [char]0x6F14 + [char]0x793A + [char]0x89C6 + [char]0x9891 + "-2min.mp4"

git update-ref -d HEAD 2>&1 | Out-Null
git reset -q

git add -A -- . ":(exclude)*.mp4" ":(exclude)services/gateway/gateway_app/static/papers/**" 2>&1 | Out-Null
$n1 = (git diff --cached --name-only | Measure-Object).Count
git -c user.name=$name -c user.email=$mail commit -q -m "DataShine platform: services, UI, analysis and showcase sources"
$c1 = (git rev-parse --short HEAD)

git add -A -- services/gateway/gateway_app/static/papers 2>&1 | Out-Null
$n2 = (git diff --cached --name-only | Measure-Object).Count
git -c user.name=$name -c user.email=$mail commit -q -m "Literature library: 10 papers for the reading workspace"
$c2 = (git rev-parse --short HEAD)

git add -- $vn 2>&1 | Out-Null
$n3 = (git diff --cached --name-only | Measure-Object).Count
git -c user.name=$name -c user.email=$mail commit -q -m "Demo video: 2-minute cut with user-supplied soundtrack"
$c3 = (git rev-parse --short HEAD)

Write-Output "code $c1 n=$n1 | papers $c2 n=$n2 | video $c3 n=$n3"
Write-Output "=== heavy in code commit ==="
$h = git ls-tree -r HEAD~2 --name-only | Select-String -Pattern "\.pdf$|\.mp4$|showcase/out"
if ($h) { $h | Select-Object -First 5 } else { Write-Output "none" }
Write-Output "=== key files tracked ==="
git ls-tree -r HEAD~2 --name-only | Select-String -Pattern "README|requirements|gitignore|start_datashine" | Select-Object -First 6
Write-Output "=== dirty ==="
(git status --porcelain | Measure-Object).Count
