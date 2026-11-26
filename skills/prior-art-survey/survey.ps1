# survey.ps1 —— 动手前的"先找现成的"
#
# 用法：
#   powershell -NoProfile -ExecutionPolicy Bypass -File "<skill>/survey.ps1" -Task 新任务 -Keywords 抖音,评论
#   powershell -NoProfile -ExecutionPolicy Bypass -File "<skill>/survey.ps1" -Task 新任务 -Root D:\你的工作区
#   ... -Self     覆盖已存在的 SURVEY.md
#
# 它做三件事：
#   1. 扫 -Root 下已有哪些同类工具（目录名 / README 命中关键词）
#   2. 扫本机已装了哪些可能对口的命令与 python 包
#   3. 在任务目录生成 SURVEY.md 骨架（候选表 + 别人踩的坑 + 结论）

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Task,
    [string[]]$Keywords = @(),
    [string]$Root = (Get-Location).Path,
    [switch]$Self
)

$ErrorActionPreference = 'Continue'

if (-not (Test-Path -LiteralPath $Task)) {
    $Task = Join-Path $Root $Task
}
if (-not (Test-Path -LiteralPath $Task)) {
    New-Item -ItemType Directory -Force -Path $Task | Out-Null
    Write-Host "已创建任务目录：$Task"
}

$taskName = Split-Path $Task -Leaf
if (-not $Keywords -or $Keywords.Count -eq 0) { $Keywords = @($taskName) }
$pattern = ($Keywords | ForEach-Object { [regex]::Escape($_) }) -join '|'

Write-Host "=== 1. 工作区里已有的同类东西（关键词：$($Keywords -join ', ')）===" -ForegroundColor Cyan
$hits = @()
foreach ($d in Get-ChildItem $Root -Directory | Where-Object { $_.FullName -ne (Resolve-Path $Task).Path }) {
    $why = $null
    if ($d.Name -match $pattern) { $why = '目录名命中' }
    else {
        $readme = Get-ChildItem $d.FullName -File -Filter '*.md' -ErrorAction SilentlyContinue |
            Select-Object -First 3
        foreach ($r in $readme) {
            $txt = Get-Content $r.FullName -Raw -ErrorAction SilentlyContinue
            if ($txt -and $txt -match $pattern) { $why = "README 命中：$($r.Name)"; break }
        }
    }
    if ($why) {
        $hits += [pscustomobject]@{ 路径 = $d.Name; 命中原因 = $why }
        Write-Host ("  - {0}  ({1})" -f $d.Name, $why)
    }
}
if (-not $hits) { Write-Host '  （没找到同名/同关键词的目录——但别忘了翻子目录里的脚本）' -ForegroundColor Yellow }

Write-Host ''
Write-Host '=== 2. 本机已装的对口命令 / python 包 ===' -ForegroundColor Cyan
$declared = @()
foreach ($cmd in @('yt-dlp', 'ffmpeg', 'node', 'git', 'uv', 'python', 'adb', 'scrcpy')) {
    $c = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($c) { Write-Host ("  命令  {0,-10} {1}" -f $cmd, $c.Source); $declared += "命令 $cmd" }
}
$pyCmd = Get-Command 'python' -ErrorAction SilentlyContinue
if ($pyCmd) {
    $pkgs = & $pyCmd.Source -m pip list --disable-pip-version-check --format=freeze 2>$null |
        Where-Object { $_ -match $pattern }
    if ($pkgs) { $pkgs | ForEach-Object { Write-Host "  包    $_"; $declared += "包 $_" } }
}

Write-Host ''
Write-Host '=== 3. 生成 SURVEY.md 骨架 ===' -ForegroundColor Cyan
$survey = Join-Path $Task 'SURVEY.md'
if ((Test-Path $survey) -and -not $Self) {
    Write-Host "  已存在，未覆盖：$survey（要覆盖加 -Self）"
} else {
    $candidateRows = if ($declared) { ($declared | ForEach-Object { "| $_ | 本机已装 | | 待定 |" }) -join "`n" } else { '| | | | |' }
    $md = @"
# 方案调研：$taskName

日期：$(Get-Date -Format 'yyyy-MM-dd')
关键词：$($Keywords -join ', ')

## 要解决什么
<一两句话>

## 候选

| 候选 | 类型 | 代价 | 结论 |
|---|---|---|---|
$candidateRows
| | 工作区已有 | | 采用/否决 |
| | 网上开源/现成工具 | | 采用/否决 |
| | 从零自建 | | 仅在以上都不行时 |

## 别人放弃或踩过的坑
- <读到的 abandon / issue / 限制，来源链接>

## 结论
采用：<哪个>；理由：<一句话>
不采用：<候选> 因为 <理由>

"@
    Set-Content -LiteralPath $survey -Value $md -Encoding UTF8
    Write-Host "  已写入：$survey"
}

Write-Host ''
Write-Host '下一步：把 SURVEY.md 的候选表填满再动手。' -ForegroundColor Yellow