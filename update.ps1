# 一键更新：拉取本仓库最新版本，并打印每个 skill 的版本
# 用法: .\update.ps1
# 前提: 已通过 git clone 安装本仓库（不是 .skill 解压安装）
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $repo

Write-Host "拉取最新版本..." -ForegroundColor Cyan
git pull

if ($LASTEXITCODE -ne 0) {
    Write-Host "拉取失败，请检查网络或是否有本地改动未提交。" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "已更新到最新版本。" -ForegroundColor Green
Write-Host "DSH / Codex 会自动重扫 ~/.agents/skills，无需重启。" -ForegroundColor Green
Write-Host "Claude Code 用户需确认 ~/.claude/skills/<name> 链接仍指向本仓库。" -ForegroundColor Yellow
Write-Host ""
Write-Host "当前版本："
Get-ChildItem $repo -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'SKILL.md') } | ForEach-Object {
    $version = (Get-Content (Join-Path $_.FullName 'SKILL.md') -TotalCount 6 | Select-String '^version:').Line
    Write-Host ("  {0,-16} {1}" -f $_.Name, ($version -replace '^version:\s*', ''))
}
