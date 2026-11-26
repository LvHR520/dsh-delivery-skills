# -*- coding: utf-8 -*-
"""按交付流水线建一个任务目录，带齐模板文件。

用法：
    python new_task.py "图书馆数据分析作业3"
    python new_task.py "节能减排申报" --root ./任务
"""
import argparse
import datetime
import os

TASK_CARD = """# 任务卡：{name}

- 建立时间：{now}
- 来源（通知 / 题目 / 平台页面）：（贴原文或截图路径）
- 截止时间：
- 提交方式（平台 / 邮箱 / 线下）：

## 一、交付清单（每条都要能指到文件）

| # | 交付物 | 格式 | 命名 | 状态 |
| --- | --- | --- | --- | --- |
| 1 |  |  |  | 待做 |

## 二、硬要求（题目或模板里写死的）

- 字号 / 对齐 / 行距：
- 参考文献条数与标注：
- AI 声明 / 提示词材料：
- 落款（姓名 / 日期）：
- 页数 / 图表数量：

## 三、评分点（老师会看什么）

- 

## 四、不确定项（最多 3 条，开工前问）

1. 

## 五、进度

- [ ] 立案
- [ ] 骨架
- [ ] 生产
- [ ] 自检
- [ ] 复检
- [ ] 验收
- [ ] 打包交付
"""

SKELETON = """# 骨架：{name}

> 一节一句“主张句”，不是“背景介绍”这种名词。

| 序号 | 标题（结论句） | 要放的内容 | 图表 |
| --- | --- | --- | --- |
| 1 |  |  |  |

## 覆盖检查

- [ ] 任务卡第二节的每条硬要求，都能在本骨架里找到落点
- [ ] 任务卡第一节的每个交付物，都有对应的章节/页面
"""

REVIEW = """# 评审单：{name}

> 由独立 reviewer（新上下文、只读）填写；只挑问题，不夸。

| 级别 | 位置 | 问题 | 建议 |
| --- | --- | --- | --- |
| P0 |  |  |  |

- P0 = 交不了（缺件、格式不符、结论错误）
- P1 = 会扣分（引用缺失、结构缺节、字号偏小）
- P2 = 可以更好（措辞、排版细节）

结论：P0 = 0 才进验收。
"""

ACCEPT = """# 验收单：{name}

## 一、人工勾选

- [ ] 交付清单逐条对上文件
- [ ] 硬要求逐条对上（字号/引用/声明/落款/页数）
- [ ] 打包清单与通知一致
- [ ] 已抽查解压/打开一次

## 二、证据

- 检查脚本输出：
- 渲染图 / 截图：
- 打包清单：

## 三、机器判定

（运行 `python acceptance.py "<本目录>"` 后自动生成）
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--root", default="任务")
    args = ap.parse_args()

    now = datetime.datetime.now()
    folder = f"{now:%Y%m%d}-{args.name}"
    base = os.path.join(args.root, folder)
    os.makedirs(os.path.join(base, "交付"), exist_ok=True)
    os.makedirs(os.path.join(base, "证据"), exist_ok=True)

    files = {
        "00-任务卡.md": TASK_CARD,
        "01-骨架.md": SKELETON,
        "03-评审单.md": REVIEW,
        "04-验收单.md": ACCEPT,
    }
    for fn, tpl in files.items():
        p = os.path.join(base, fn)
        if not os.path.exists(p):
            with open(p, "w", encoding="utf-8") as f:
                f.write(tpl.format(name=args.name, now=f"{now:%Y-%m-%d %H:%M}"))

    print(f"已建立：{base}")
    for fn in files:
        print("  ", fn)
    print("   交付/")
    print("   证据/")
    print("下一步：先填 00-任务卡.md，再写 01-骨架.md。")


if __name__ == "__main__":
    main()