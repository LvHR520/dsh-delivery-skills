# -*- coding: utf-8 -*-
"""交付闸门：按交付类型跑断言，写验收单，退出码非 0 即不许交付。

用法：
    python acceptance.py "任务目录"                 # 自动识别 交付/ 下的文件
    python acceptance.py "任务目录" --min-ratio 0.9 # 直接格式比例门槛
    python acceptance.py "任务目录" --require "报告,附件"

判定结果同时写入 <任务目录>/04-验收单.md 的“机器判定”段。
"""
import argparse
import datetime
import os
import re
import sys
import zipfile

OK, BAD, WARN = "PASS", "FAIL", "WARN"
results = []


def add(level, item, detail=""):
    results.append((level, item, detail))


# ---------------- docx ----------------
def check_docx(path, min_ratio):
    from docx import Document
    from docx.oxml.ns import qn
    W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    doc = Document(path)
    paras = list(doc.element.body.iter(W + "p"))
    texts = ["".join(t.text or "" for t in p.iter(W + "t")) for p in paras]

    cut = len(paras)
    for i, t in enumerate(texts):
        if t.strip() in ("参考文献", "References"):
            cut = i
            break
    total = sz12 = both = 0
    for p in paras[:cut]:
        ppr = p.find(W + "pPr")
        jc = ppr.find(W + "jc") if ppr is not None else None
        jcv = jc.get(W + "val") if jc is not None else None
        for r in p.findall(W + "r"):
            t = "".join(x.text or "" for x in r.findall(W + "t"))
            if not t.strip():
                continue
            total += len(t)
            rpr = r.find(W + "rPr")
            s = rpr.find(W + "sz") if rpr is not None else None
            if s is not None and int(s.get(W + "val")) == 24:
                sz12 += len(t)
            if jcv == "both":
                both += len(t)

    body = "".join(texts[:cut])
    refs = sum(1 for t in texts[cut:] if re.match(r"\s*\[\d+\]", t))
    cites = len(re.findall(r"\[\d+\]", body))

    if total:
        add(OK if sz12 / total >= min_ratio else BAD, "docx 显式小四占比",
            f"{sz12 / total * 100:.1f}%（门槛 {min_ratio * 100:.0f}%）")
        add(OK if both / total >= min_ratio else BAD, "docx 显式两端对齐占比",
            f"{both / total * 100:.1f}%（门槛 {min_ratio * 100:.0f}%）")
    if refs:
        add(OK if cites >= refs else BAD, "docx 正文标注 vs 文献", f"{cites} 处标注 / {refs} 条文献")
    has_ai = any(k in body for k in ("AI", "人工智能"))
    if not has_ai:
        add(WARN, "docx AI 声明", "全文未提 AI；若作业要求 AI 说明，需要补")
    else:
        has_decl = ("声明" in body) or ("使用说明" in body)
        add(OK if has_decl else BAD, "docx AI 声明", "有声明/使用说明小节" if has_decl else "有 AI 字样但无声明小节")


# ---------------- pptx ----------------
def check_pptx(path, min_font):
    from pptx import Presentation
    prs = Presentation(path)
    slides = list(prs.slides)
    add(OK if slides else BAD, "pptx 页数", f"{len(slides)} 页")
    small, no_notes = 0, 0
    for s in slides:
        sizes = [r.font.size.pt for sh in s.shapes if sh.has_text_frame
                 for p in sh.text_frame.paragraphs for r in p.runs if r.font.size and r.text.strip()]
        if sizes and min(sizes) < min_font:
            small += 1
        try:
            if not s.notes_slide.notes_text_frame.text.strip():
                no_notes += 1
        except Exception:
            no_notes += 1
    add(OK if small == 0 else WARN, "pptx 最小字号", f"{small} 页低于 {min_font:g}pt")
    add(OK if no_notes == 0 else WARN, "pptx 备注", f"{no_notes} 页无讲稿")


# ---------------- xlsx ----------------
def check_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    errs = 0
    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True):
            for v in row:
                if isinstance(v, str) and v.startswith("#") and v.endswith(("!", "?", "A")):
                    errs += 1
    add(OK if errs == 0 else BAD, "xlsx 公式错误值", f"{errs} 处")
    add(OK, "xlsx 可打开", f"{len(wb.worksheets)} 个工作表")


# ---------------- zip ----------------
def check_zip(path):
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        add(OK if names else BAD, "zip 条目", f"{len(names)} 个文件")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task_dir")
    ap.add_argument("--min-ratio", type=float, default=0.9)
    ap.add_argument("--min-font", type=float, default=14)
    ap.add_argument("--require", default="")
    ap.add_argument("--deliver", default="交付")
    args = ap.parse_args()

    task = os.path.abspath(args.task_dir)
    deliver = os.path.join(task, args.deliver)
    if not os.path.isdir(deliver):
        print("没有交付目录：", deliver)
        sys.exit(2)

    files = [os.path.join(deliver, f) for f in os.listdir(deliver)
             if os.path.isfile(os.path.join(deliver, f)) and not f.lower().endswith((".md", ".txt"))]
    add(OK if files else BAD, "交付物数量", f"{len(files)} 个")
    for f in files:
        size = os.path.getsize(f)
        add(OK if size > 1024 else WARN, "文件大小", f"{os.path.basename(f)} {size / 1024:.1f} KB")

    names = " ".join(os.path.basename(f) for f in files)
    for kw in [k.strip() for k in args.require.split(",") if k.strip()]:
        add(OK if kw in names else BAD, "必需文件", kw)

    for f in files:
        ext = os.path.splitext(f)[1].lower()
        try:
            if ext == ".docx":
                check_docx(f, args.min_ratio)
            elif ext == ".pptx":
                check_pptx(f, args.min_font)
            elif ext in (".xlsx", ".xlsm"):
                check_xlsx(f)
            elif ext == ".zip":
                check_zip(f)
        except Exception as e:
            add(BAD, f"解析失败 {os.path.basename(f)}", str(e)[:80])

    failed = [r for r in results if r[0] == BAD]
    warned = [r for r in results if r[0] == WARN]
    print(f"任务：{task}")
    print(f"交付物：{len(files)} 个")
    print("-" * 66)
    for level, item, detail in results:
        print(f"[{level:<4}] {item:<24} {detail}")
    print("-" * 66)
    verdict = "通过" if not failed else f"不通过（{len(failed)} 项 FAIL，{len(warned)} 项 WARN）"
    print("结论：" + verdict)

    out = os.path.join(task, "04-验收单.md")
    lines = [f"# 验收单（机器判定）", "",
             f"- 时间：{datetime.datetime.now():%Y-%m-%d %H:%M}",
             f"- 交付目录：`{deliver}`",
             f"- 结论：**{verdict}**", "", "| 级别 | 检查项 | 明细 |", "| --- | --- | --- |"]
    lines += [f"| {l} | {i} | {d} |" for l, i, d in results]
    lines += ["", "> 本段由 acceptance.py 生成；上面的“人工勾选”保留不动。"]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"已写入：{out}")
    sys.exit(0 if not failed else 1)


if __name__ == "__main__":
    main()