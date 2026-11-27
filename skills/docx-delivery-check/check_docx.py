# -*- coding: utf-8 -*-
"""docx 交作业前自检：直接格式、引用标注、AI 声明、提示词、落款。

用法：python check_docx.py "路径.docx" [姓名]
只读，不修改文件。WPS/Word 的“样式继承”在检查端通常读不到，
所以本脚本按“直接格式字段”（w:sz / w:jc / w:ind / w:spacing / w:color）统计。
"""
import sys, zipfile, re
from collections import Counter
from lxml import etree

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W = "{%s}" % NS["w"]
HALF = 2.0  # w:sz 单位是半磅


def ptext(p):
    return "".join(t.text or "" for t in p.iter(W + "t"))


def run_size(r):
    rpr = r.find("w:rPr", NS)
    if rpr is None:
        return None
    s = rpr.find("w:sz", NS)
    return int(s.get(W + "val")) / HALF if s is not None else None


def run_color(r):
    rpr = r.find("w:rPr", NS)
    if rpr is None:
        return None
    c = rpr.find("w:color", NS)
    return c.get(W + "val") if c is not None else None


def para_jc(p):
    ppr = p.find("w:pPr", NS)
    if ppr is None:
        return None
    j = ppr.find("w:jc", NS)
    return j.get(W + "val") if j is not None else None


def para_ind(p):
    ppr = p.find("w:pPr", NS)
    if ppr is None:
        return {}
    ind = ppr.find("w:ind", NS)
    return dict(ind.attrib) if ind is not None else {}


def para_before(p):
    ppr = p.find("w:pPr", NS)
    if ppr is None:
        return None
    sp = ppr.find("w:spacing", NS)
    if sp is None:
        return None
    return sp.get(W + "beforeLines") or sp.get(W + "before")


def style_map(z):
    out = {}
    try:
        root = etree.fromstring(z.read("word/styles.xml"))
    except KeyError:
        return out
    for st in root.findall("w:style", NS):
        sid = st.get(W + "styleId")
        info = {"name": None, "size": None, "jc": None, "line": None, "numpr": False}
        nm = st.find("w:name", NS)
        if nm is not None:
            info["name"] = nm.get(W + "val")
        rpr, ppr = st.find("w:rPr", NS), st.find("w:pPr", NS)
        if rpr is not None and rpr.find("w:sz", NS) is not None:
            info["size"] = int(rpr.find("w:sz", NS).get(W + "val")) / HALF
        if ppr is not None:
            if ppr.find("w:jc", NS) is not None:
                info["jc"] = ppr.find("w:jc", NS).get(W + "val")
            sp = ppr.find("w:spacing", NS)
            if sp is not None:
                info["line"] = (sp.get(W + "lineRule"), sp.get(W + "line"))
            info["numpr"] = ppr.find("w:numPr", NS) is not None
        out[sid] = info
    return out


def style_audit(paras, styles):
    """统计正文里“只靠样式、没写直接格式”的字数占比，并列出行距/自动编号隐患。"""
    inherit = Counter()
    total = 0
    for p in paras:
        ppr = p.find("w:pPr", NS)
        ps = ppr.find("w:pStyle", NS).get(W + "val") if ppr is not None and ppr.find("w:pStyle", NS) is not None else None
        for r in p.findall("w:r", NS):
            t = "".join(x.text or "" for x in r.findall("w:t", NS))
            if not t.strip():
                continue
            total += len(t)
            rpr = r.find("w:rPr", NS)
            explicit_sz = rpr is not None and rpr.find("w:sz", NS) is not None
            if not explicit_sz:
                inherit[ps or "(默认)"] += len(t)
    print("[样式] 字号只靠样式继承的字数：%s" % (
        "，".join(f"{k} {v}字" for k, v in inherit.most_common(3)) or "无"))
    for sid in {k for k in inherit}:
        info = styles.get(sid)
        if not info:
            continue
        flags = []
        if info["line"] and info["line"][0] == "exact":
            flags.append(f"固定行距{int(info['line'][1]) / 20:.0f}磅")
        if info["numpr"]:
            flags.append("样式自带自动编号")
        if flags:
            print(f"        样式 {info['name'] or sid}：{'，'.join(flags)}（人眼正常，检查端/图片排版易出问题）")


def main(path, name=None):
    z = zipfile.ZipFile(path)
    styles = style_map(z)
    root = etree.fromstring(z.read("word/document.xml"))
    body = root.find("w:body", NS)
    paras = list(body.iter(W + "p"))
    texts = [ptext(p) for p in paras]

    # 参考文献起点（若无则全文都算正文）
    cut = len(paras)
    for i, t in enumerate(texts):
        if t.strip() in ("参考文献", "References", "REFERENCES"):
            cut = i
            break
    ref_entries = sum(1 for t in texts[cut:] if re.match(r"\s*\[\d+\]", t))
    body_paras = paras[:cut]
    body_text = "".join(texts[:cut])

    total = sz_small4 = jc_both = ind_200 = 0
    for p in body_paras:
        pstyle = None
        ppr = p.find("w:pPr", NS)
        if ppr is not None and ppr.find("w:pStyle", NS) is not None:
            pstyle = ppr.find("w:pStyle", NS).get(W + "val")
        jc = para_jc(p)
        ind = para_ind(p)
        for r in p.findall("w:r", NS):
            t = "".join(x.text or "" for x in r.findall("w:t", NS))
            if not t.strip():
                continue
            n = len(t)
            total += n
            if run_size(r) == 12.0:
                sz_small4 += n
            if jc == "both":
                jc_both += n
        if str(ind.get(W + "firstLineChars")) == "200":
            ind_200 += len(ptext(p))

    cites = re.findall(r"\[\d+\]", body_text)
    ai_kw = ("AI", "人工智能", "生成式")
    decl_kw = ("声明", "使用说明", "使用情况说明", "辅助说明")
    has_ai = any(k in body_text for k in ai_kw)
    has_decl = any(k in body_text for k in decl_kw)
    has_prompt = ("提示词" in body_text) or ("Prompt" in body_text) or ("prompt" in body_text)
    has_harvest = any(k in body_text for k in ("个人收获", "心得体会", "学习体会", "收获与体会"))
    has_ai_note = ("AI" in body_text and ("由AI" in body_text or "AI生成" in body_text))

    # 落款：含姓名且靠后的段落
    sign_idx = [i for i, t in enumerate(texts) if name and name in t and i > len(texts) * 0.5]
    sign_report = []
    for i in sign_idx:
        p = paras[i]
        sizes = sorted({run_size(r) for r in p.findall("w:r", NS) if (r.findtext(W + "t") or "").strip()} - {None})
        colors = sorted({run_color(r) for r in p.findall("w:r", NS) if (r.findtext(W + "t") or "").strip()} - {None})
        sign_report.append((i, sizes, colors, para_before(p), para_jc(p)))

    def pct(a, b):
        return f"{a / b * 100:.1f}%" if b else "0%"

    print(f"文件：{path}")
    print(f"正文字符：{total}　参考文献条目：{ref_entries}")
    print("-" * 52)
    print(f"[字号] 显式小四(12pt)占比：{pct(sz_small4, total)}　（样式继承的不计入）")
    print(f"[对齐] 显式两端对齐(both)占比：{pct(jc_both, total)}")
    print(f"[缩进] 显式“首行缩进2字符”段落字数占比：{pct(ind_200, total)}")
    print(f"[引用] 正文标注数量：{len(cites)}　参考文献条数：{ref_entries}", end="　")
    if ref_entries and not cites:
        print("→ 有文献但正文 0 处标注")
    elif ref_entries and len(cites) < ref_entries:
        print("→ 标注少于文献条数")
    else:
        print("")
    print(f"[声明] 含 AI 字样：{has_ai}　含“声明/使用说明”：{has_decl}　有AI生成注记：{has_ai_note}")
    print(f"[材料] 含“提示词/Prompt”：{has_prompt}")
    print(f"[内容] 含“个人收获/体会”类章节：{has_harvest}")
    style_audit(body_paras, styles)
    if sign_report:
        for i, sizes, colors, before, jc in sign_report:
            print(f"[落款] 第{i + 1}段 字号={sizes or '未写'} 颜色={colors or '未写'} 段前={before or '未写'} 对齐={jc}")
    else:
        print("[落款] 未找到含姓名的落款段" if name else "[落款] 未提供姓名（第二个参数），跳过落款检查")
    print("-" * 52)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    # 第二个参数是姓名，用于定位落款；不传就跳过落款检查
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)