# 从源码构建 .skill 打包文件（每个含 SKILL.md 的目录各一个，输出到 dist\）
# 用法: .\build.ps1 [-Skill <name>]
param([string]$Skill = "")
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
$dist = Join-Path $repo 'dist'
New-Item -ItemType Directory -Path $dist -Force | Out-Null

$candidate = Join-Path $env:USERPROFILE '.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$py = if (Test-Path $candidate) { $candidate } else { 'python' }

$packager = Join-Path $env:USERPROFILE '.agents\skills\skill-creator'
if (-not (Test-Path $packager)) {
    Write-Host "未找到 skill-creator（打包器来源）。请先安装 skill-creator，或手动 zip 各 skill 目录。" -ForegroundColor Yellow
    exit 1
}

$skills = Get-ChildItem $repo -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'SKILL.md') }
if ($Skill) { $skills = $skills | Where-Object { $_.Name -eq $Skill } }
if (-not $skills -or $skills.Count -eq 0) {
    Write-Host "未找到可打包的 skill 目录（含 SKILL.md）。" -ForegroundColor Red
    exit 1
}

Set-Location $packager
foreach ($s in $skills) {
    Write-Host "打包 $($s.Name) ..." -ForegroundColor Cyan
    & $py -m scripts.package_skill $s.FullName $dist
    if ($LASTEXITCODE -ne 0) {
        Write-Host "FAIL $($s.Name)：打包失败，已中止。" -ForegroundColor Red
        exit 1
    }
}

Write-Host "Done:" -ForegroundColor Green
Get-ChildItem $dist -Filter *.skill | ForEach-Object { Write-Host "  $($_.Name) ($($_.Length) bytes)" }
