# AI 交付技能包（DSH 专用）

> 让 AI 做「要交出去的东西」时，不再靠它自己说「做完了」。

五个 [DSH](https://github.com/deepseek-ai) 技能，拼成一条从「看到要求」到「验收交付」的流水线：需求先被拆成决策树，动手前先查有没有现成的，生产完由脚本验收，错了按固定类目复盘。

不是提示词合集，是**带闸门的工作流**。

## 快速事实

| 项 | 内容 |
|---|---|
| 是什么 | 五个 DSH 技能组成的工作流，管「用 AI 做交付物」这件事 |
| 解决什么 | 需求含糊就开工、重复造轮子、靠自述验收、同一个坑反复踩 |
| 要不要联网 | 不要，纯本地 |
| 依赖 | DSH；部分脚本要 Python / PowerShell |
| 许可证 | MIT |

![演示：缺附件时判定不通过，补齐后判定通过](docs/demo.gif)

<sub>真实运行输出：`examples/demo.py` 造两份按规范排版的 docx，用 `acceptance.py` 跑验收。</sub>

## 为什么需要这个

用 AI 干活最常见的失败不是「写不出来」，是「写出来了但不对，而且没人发现」。

- 需求含糊就开始做 → 做完发现方向错了
- 有现成工具却从零造 → 白干三天
- AI 说「已完成」→ 其实少交了一个附件
- 同一个坑踩了五次 → 没人记下来

这五个技能对应这四个窟窿，每一个都有明确的产物和判定方式。

## 五个技能

| 技能 | 什么时候触发 | 产物 |
|---|---|---|
| **requirements-grill** | 需求含糊、边界没定、要改长期规则 | 一棵填满的决策树 |
| **prior-art-survey** | 要做新工具 / 新功能 / 新脚本之前 | `SURVEY.md`（候选表 + 别人踩的坑） |
| **deliverable-workflow** | 要交作业、竞赛材料、申报书、汇报 | 任务卡 → 骨架 → 生产 → 自检 → 复检 → 验收单 |
| **docx-delivery-check** | 产出 Word / PDF / PPT 要交出去 | 排版与合规检查结果 |
| **session-retro** | 一轮干完，或问「为什么慢」「怎么改进」 | 最值得改的 3 条 |

### 它们怎么串起来

```
要求（含糊）
   │
   ├─ requirements-grill ──→ 决策树，问完才动手
   │
   ├─ prior-art-survey ────→ SURVEY.md，确认「没人做过」再开始
   │
   ├─ deliverable-workflow → 任务卡 / 骨架 / 生产 / 自检 / 复检
   │                            │
   │                            └─ docx-delivery-check（产出文档时）
   │
   └─ acceptance.py 跑断言 ──→ 退出码 0 才算交付
                               │
                               └─ session-retro，把这次的教训固化
```

## 核心设计：闸门是脚本，不是判断

这套东西和普通提示词最大的区别在最后一段：

```powershell
python "<skill>/acceptance.py" "任务目录" --require "报告,附件"
```

退出码非 0 就是没通过。**不接受「我看过了没问题」这种自述。**

流水线的每一段都有产物，缺产物就走不到下一步。这和「让 AI 自我检查」是两件事——后者只是换了个说法的自述。

## 安装

需要 DSH。把 `skills/` 下的五个目录拷进你的技能目录：

```powershell
# 项目级（推荐：只对这个工作区生效）
Copy-Item -Recurse .\skills\* 你的工作区\.dsh\skills\

# 或者全局
Copy-Item -Recurse .\skills\* $env:USERPROFILE\.dsh\skills\
```

重启会话后，DSH 会在匹配的场景自动加载对应技能；也可以直接说「用 requirements-grill」。

## 依赖

| 技能 | 依赖 |
|---|---|
| `deliverable-workflow` | Python 3.10+（跑 `acceptance.py` / `new_task.py`） |
| `docx-delivery-check` | Python + `python-docx`（跑 `check_docx.py`） |
| `prior-art-survey` | PowerShell 5.1+（跑 `survey.ps1`） |
| 其余 | 无 |

`acceptance.py` 建议用 DSH 运行时自带的 python 跑（`load_workspace_dependencies` 返回的那个）。自己另装的虚拟环境在 Windows 上可能写不进工作区。

## 目录

```
skills/
├── requirements-grill/SKILL.md        需求拷问，拆决策树
├── prior-art-survey/
│   ├── SKILL.md                       动手前先找现成的
│   └── survey.ps1                     扫工作区 + 本机，生成 SURVEY.md
├── deliverable-workflow/
│   ├── SKILL.md                       六段式交付流水线
│   ├── new_task.py                    建任务目录与任务卡
│   └── acceptance.py                  跑断言，退出码即判定
├── docx-delivery-check/
│   ├── SKILL.md                       Word/PDF/PPT 交付前检查
│   └── check_docx.py                  实际检查脚本
└── session-retro/SKILL.md             复盘，只报最值得改的 3 条
```

## 适用与不适用

**适用**：作业、竞赛材料、申报书、汇报材料这类「做错了要重做」的交付物，以及任何想给 AI 立规矩的长期项目。

**不适用**：一次性小脚本、纯探索性任务。给这些套流程只会拖慢。

## 许可

MIT
