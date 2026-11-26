# 更新日志

## [0.1.0] - 2026-11-26

### 新增

- 首次发布，包含五个 DSH 技能：
  - `requirements-grill`：需求拆成决策树，问完才动手
  - `prior-art-survey`：动手前扫工作区和本机，生成 `SURVEY.md`
  - `deliverable-workflow`：六段式交付流水线，闸门是 `acceptance.py` 的退出码
  - `docx-delivery-check`：Word/PDF/PPT 交付前检查
  - `session-retro`：复盘，只报最值得改的 3 条
- `survey.ps1`：`prior-art-survey` 的执行脚本，`-Root` 参数化
- `new_task.py`：建任务目录与任务卡
- `acceptance.py`：跑断言，退出码即判定
- `check_docx.py`：Word 文档检查脚本

### 说明

- 本版**绑定 DSH**。技能正文里的术语（工作区、闸门、技能加载）都按 DSH 的约定写，不适用其他 AI 工具。
- 发布前已做脱敏：移除所有本机绝对路径与个人工作区引用，`survey.ps1` 的根目录改为参数。