# Build local images, retag for Aliyun Container Registry, and push.
# Usage:
#   1) Copy .env.aliyun.example -> .env.aliyun and fill values
#   2) docker login <registry>
#   3) powershell -ExecutionPolicy Bypass -File scripts/push_aliyun_images.ps1
# Optional: -SkipBuild  -SkipPush

param(
  [string]$EnvFile = ".env.aliyun",
  [switch]$SkipBuild,
  [switch]$SkipPush
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Read-EnvFile([string]$Path) {
  $map = @{}
  if (-not (Test-Path $Path)) { return $map }
  Get-Content -LiteralPath $Path -Encoding UTF8 | ForEach-Object {
    $line = $_.Trim()
    if (-not $line -or $line.StartsWith("#")) { return }
    $parts = $line.Split("=", 2)
    if ($parts.Count -eq 2) {
      $map[$parts[0].Trim()] = $parts[1].Trim()
    }
  }
  return $map
}

$envMap = Read-EnvFile (Join-Path $Root $EnvFile)
$Registry = if ($envMap["ALIYUN_REGISTRY"]) { $envMap["ALIYUN_REGISTRY"] } else { "registry.cn-hangzhou.aliyuncs.com" }
$Namespace = $envMap["ALIYUN_NAMESPACE"]
$Tag = if ($envMap["IMAGE_TAG"]) { $envMap["IMAGE_TAG"] } else { "v1.0.0" }

if (-not $Namespace -or $Namespace -eq "your_namespace") {
  throw "Please set ALIYUN_NAMESPACE in .env.aliyun first."
}

$services = @(
  @{ Local = "datashine-gateway";  Dockerfile = "services/gateway/Dockerfile";          Remote = "datashine-gateway" },
  @{ Local = "datashine-analysis"; Dockerfile = "services/analysis_service/Dockerfile"; Remote = "datashine-analysis" },
  @{ Local = "datashine-crawler";  Dockerfile = "services/crawler_service/Dockerfile";  Remote = "datashine-crawler" },
  @{ Local = "datashine-mcp";      Dockerfile = "services/mcp_service/Dockerfile";      Remote = "datashine-mcp" }
)

Write-Host "==> Registry: $Registry/$Namespace  tag=$Tag"

if (-not $SkipBuild) {
  Write-Host "==> Building images via docker compose"
  docker compose build
  if ($LASTEXITCODE -ne 0) { throw "docker compose build failed" }
}

foreach ($svc in $services) {
  $remote = "$Registry/$Namespace/$($svc.Remote):$Tag"
  $latest = "$Registry/$Namespace/$($svc.Remote):latest"
  Write-Host "==> Tag $($svc.Local):latest -> $remote"
  docker tag "$($svc.Local):latest" $remote
  if ($LASTEXITCODE -ne 0) { throw "docker tag failed for $($svc.Local). Build images first: docker compose build" }
  docker tag "$($svc.Local):latest" $latest
  if (-not $SkipPush) {
    Write-Host "==> Push $remote"
    docker push $remote
    if ($LASTEXITCODE -ne 0) { throw "docker push failed for $remote. Run: docker login $Registry" }
    Write-Host "==> Push $latest"
    docker push $latest
    if ($LASTEXITCODE -ne 0) { throw "docker push failed for $latest" }
  }
}

Write-Host ""
Write-Host "Done. Image URLs for your report:"
foreach ($svc in $services) {
  Write-Host ("  - {0}/{1}/{2}:{3}" -f $Registry, $Namespace, $svc.Remote, $Tag)
}
