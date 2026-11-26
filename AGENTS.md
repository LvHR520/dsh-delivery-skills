# AGENTS.md

给编码助手读的项目说明书。人读的版本在 [README.md](README.md)。

## 这个项目是什么

一组 DSH 技能（skill），组成「用 AI 做交付物」的工作流。每个技能是一个目录，里面有 `SKILL.md`（YAML front matter + 指令正文）和可选脚本。

**这不是一个程序，没有入口文件，没有构建步骤。** 改动的效果要在 DSH 会话里加载技能才能看到。

## 目录约定

```
skills/<技能名>/SKILL.md          必需，YAML front matter 必须有 name 和 description
skills/<技能名>/*.py|*.ps1        可选，技能正文里引用的脚本
```

`SKILL.md` 的 front matter：

```yaml
---
name: 技能名            # 要和目录名一致
description: 什么时候加载这个技能，写触发场景，不写功能列表
---
```

`description` 决定技能会不会被自动加载，写错等于技能不存在。它要回答「用户说什么/出现什么情况时该用我」，而不是「我能干什么」。

## 验证改动的命令

改完必须跑：

```powershell
# 1. 五个技能的 front matter 齐全，且 name 与目录名一致
Get-ChildItem skills -Directory | ForEach-Object {
  $md = Join-Path $_.FullName 'SKILL.md'
  if (-not (Test-Path $md)) { throw "$($_.Name) 缺 SKILL.md" }
  $head = Get-Content $md -TotalCount 5
  if (-not ($head -match '^name:\s*' + [regex]::Escape($_.Name))) { throw "$($_.Name) 的 name 和目录名不一致" }
  if (-not ($head -match '^description:\s*\S')) { throw "$($_.Name) 缺 description" }
}

# 2. Python 脚本能编译
python -m py_compile skills/deliverable-workflow/acceptance.py,skills/deliverable-workflow/new_task.py,skills/docx-delivery-check/check_docx.py
```

CI 会跑同样的检查（`.github/workflows/validate.yml`）。

## 硬规则

| 规则 | 原因 |
|---|---|
| **不许出现本机绝对路径** | 别人拷走就跑不起来。用 `<skill>/脚本名` 或参数 |
| **不许出现作者的个人工作区名** | 同上，而且会暴露私人目录结构 |
| `SKILL.md` 正文用中文写 | 目标用户是中文使用者，翻译会丢失语气规则 |
| 新增脚本要能被单独运行 | 便于验证，也便于别人照着调 |

## 改技能时容易犯的错

- **把 description 写成功能介绍**。正确写法是触发条件：「需求含糊、边界没定、要改长期规则时使用」。
- **在 SKILL.md 里写死脚本路径**。技能目录位置由用户决定，一律用 `<skill>/xxx.py`。
- **加了一堆规则但没有产物**。每段流程都要有能看见的产物，否则这套东西就退化成提示词了。

## 提交前

- 不要提交 `__pycache__/`、`任务/`、`out/`
- 改行为要更新 `CHANGELOG.md`
- 新增技能要同步更新 README 的技能表和目录树