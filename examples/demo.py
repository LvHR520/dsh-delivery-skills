"""examples/demo.py —— 演示「交付闸门」怎么判定一次交付。

做法：造真实的 .docx 交付物，用 acceptance.py 跑两次：
第一次缺附件 -> 不通过；补上附件 -> 通过。输出都是脚本的真实结果，只做了路径缩写。

运行：python examples/demo.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACCEPTANCE = os.path.join(ROOT, "skills", "deliverable-workflow", "acceptance.py")

# 输出会被重定向到管道/文件，中文 Windows 默认 GBK，必须显式切 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def make_docx(path, title, paragraphs):
    """按检查口径生成：显式小四(12pt)、两端对齐、首行缩进 2 字符。"""
    doc = Document()
    doc.add_heading(title, level=1)
    for text in paragraphs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Pt(24)  # 2 字符 = 24pt
        run = p.add_run(text)
        run.font.size = Pt(12)
    doc.save(path)


def run(task):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    proc = subprocess.run(
        [sys.executable, ACCEPTANCE, task, "--require", "报告,附件"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
    )
    out = proc.stdout + proc.stderr
    # 把绝对路径缩成短标记，GitHub 上读起来才不费劲
    out = out.replace(os.path.abspath(task), "<任务>").replace(task, "<任务>")
    out = re.sub(r"[A-Za-z]:\\[^\s]*?deliver-[A-Za-z0-9]+", "<任务>", out)
    return proc.returncode, [ln for ln in out.strip().splitlines() if ln.strip()]


def main():
    task = tempfile.mkdtemp(prefix="deliver-")
    deliver = os.path.join(task, "交付")
    os.makedirs(deliver)
    try:
        make_docx(
            os.path.join(deliver, "报告.docx"),
            "周报",
            ["本周完成了发布流水线的整理。", "下周计划补上演示物料与回归测试。"] * 3,
        )

        print("$ python acceptance.py <任务> --require 报告,附件")
        print("")
        print("# 第一次：交付目录里只有 报告.docx")
        code, lines = run(task)
        for ln in lines:
            print(ln)
        print("退出码：%d" % code)
        print("")

        make_docx(os.path.join(deliver, "附件.docx"), "附件", ["附录数据：见下表。"] * 3)

        print("# 补上 附件.docx 后重跑")
        code, lines = run(task)
        for ln in lines:
            if ln.startswith(("结论", "退出码")):
                print(ln)
        print("退出码：%d" % code)
    finally:
        shutil.rmtree(task, ignore_errors=True)


if __name__ == "__main__":
    main()