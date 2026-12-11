# -*- coding: utf-8 -*-
"""
按 A4 原卷（照片糊，但版式可辨）用 Word 重排清晰卷：
  - 纸张 A4；边距 / 字号 / 图宽 / 题间距对齐原卷观感
  - 逐页生成再合并，页断与源卷 pages-hd 一致
  - 图用清晰重绘，不贴糊扫描
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pymupdf
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from theme import RGB_SKY_DEEP  # noqa: E402  # 仅页脚淡色

DIAG = ROOT / "printables" / "_diagrams"

# A4 原卷观感参数（对照 pages-hd：题距拉开、留作答空，内容铺到近页底）
MARGIN_L = 1.6
MARGIN_R = 1.6
MARGIN_T = 1.2
MARGIN_B = 1.2
SIZE_TITLE = 15          # 卷头标题
SIZE_META = 10.5         # 时间、姓名栏
SIZE_BODY = 10.5         # 正文五号
SIZE_SECTION = 11        # 大题标题
SIZE_OPT = 10.5          # 选项
SIZE_FOOT = 9            # 页脚
SPACE_Q = 10             # 题间距（磅）—— 对齐原卷作答留白
SPACE_LINE = 3
LINE_SPACING = 1.28
IMG_ABACUS = 7.0
IMG_NUMLINE = 12.5
IMG_PLACE = 11.0
IMG_MC = 14.0
IMG_SMALL = 7.0
IMG_MED = 10.0
IMG_WIDE = 13.5

OUT_MAP = {
    "u01": ROOT / "printables" / "u01" / "04-考前测试" / "U1_四上_第一单元_大数的认识",
    "u02": ROOT / "printables" / "u02" / "04-考前测试" / "U2_四上_第二单元_角的度量",
    "u03": ROOT / "printables" / "u03" / "04-考前测试" / "U3_四上_第三单元_三位数乘两位数",
    "u04": ROOT / "printables" / "u04" / "04-考前测试" / "U4_四上_第四单元_加法模型和乘法模型",
    "u05": ROOT / "printables" / "u05" / "04-考前测试" / "U5_四上_第五单元_平行四边形和梯形",
    "u06": ROOT / "printables" / "u06" / "04-考前测试" / "U6_四上_第六单元_条形统计图",
}
UNIT_DIRS = {
    "u01": "u01-大数的认识",
    "u02": "u02-角的度量",
    "u03": "u03-三位数乘两位数",
    "u04": "u04-加法模型和乘法模型",
    "u05": "u05-平行四边形和梯形",
    "u06": "u06-条形统计图",
}
ANSWER_MD = {
    "u01": ROOT / "answers" / "U1_四上_第一单元_大数的认识-参考答案.md",
    "u02": ROOT / "answers" / "U2_四上_第二单元_角的度量-参考答案.md",
    "u03": ROOT / "answers" / "U3_四上_第三单元_多位数乘两位数-参考答案.md",
    "u04": ROOT / "answers" / "U4_四上_第四单元_加法模型和乘法模型-参考答案.md",
    "u05": ROOT / "answers" / "U5_四上_第五单元_平行四边形和梯形-参考答案.md",
    "u06": ROOT / "answers" / "U6_四上_第六单元_条形统计图-参考答案.md",
}


def set_run_font(run, name="宋体", size=SIZE_BODY, bold=False, color=None):
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    if color is not None:
        run.font.color.rgb = RGBColor(*color)


def add_para(
    doc,
    text,
    *,
    size=SIZE_BODY,
    bold=False,
    align=None,
    space_after=SPACE_LINE,
    space_before=0,
    color=None,
    first_line=None,
):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = LINE_SPACING
    if first_line is not None:
        pf.first_line_indent = first_line
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color)
    return p


def gap(doc, pt: float = 14):
    """题间 / 作答区竖向留白（对齐原卷空档）。"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(pt)
    pf.line_spacing = 1.0
    run = p.add_run("")
    set_run_font(run, size=1)
    return p


def write_lines(doc, n: int = 2, width: str = "________________________________"):
    for _ in range(n):
        q(doc, f"　　{width}", space_after=6)


def _clear_table_borders(table) -> None:
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        el.set(qn("w:sz"), "0")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")
        borders.append(el)
    tblPr.append(borders)


def cell_para(cell, text, *, size=SIZE_OPT, bold=False, space_after=1):
    cell.text = ""
    p = cell.paragraphs[0]
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.15
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold)
    return p


def add_cell_image(cell, path: Path, width_cm: float):
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width_cm))


def grid_table(doc, rows, *, size=10):
    tb = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tb.style = "Table Grid"
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = tb.rows[ri].cells[ci]
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            run = p.add_run(str(val))
            set_run_font(run, size=size, bold=(ri == 0))
    return tb


def add_image(doc, path: Path, width_cm: float, *, space_before: float = 4, space_after: float = 8):
    if not path.exists():
        add_para(doc, f"【缺图：{path.name}】", size=9, color=RGB_SKY_DEEP)
        return
    doc.add_picture(str(path), width=Cm(width_cm))
    p = doc.paragraphs[-1]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)


def new_doc() -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = Cm(MARGIN_L)
    sec.right_margin = Cm(MARGIN_R)
    sec.top_margin = Cm(MARGIN_T)
    sec.bottom_margin = Cm(MARGIN_B)
    style = doc.styles["Normal"]
    style.font.name = "宋体"
    style.font.size = Pt(SIZE_BODY)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    return doc


def paper_header(doc, unit_cn: str, minutes="40"):
    add_para(
        doc,
        f"数学 · 四上 · {unit_cn}练习",
        size=SIZE_TITLE,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=2,
    )
    add_para(doc, f"时间：{minutes} 分钟", size=SIZE_META, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=3)
    add_para(
        doc,
        "学校____________　四年级____班　姓名____________",
        size=SIZE_META,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=8,
    )


def footer(doc, unit_cn: str, page: int, total: int = 4):
    add_para(
        doc,
        f"数学 · 四上 · {unit_cn}　第 {page} 页（共 {total} 页）",
        size=SIZE_FOOT,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color=RGB_SKY_DEEP,
        space_before=6,
        space_after=0,
    )


def section(doc, title: str):
    add_para(doc, title, size=SIZE_SECTION, bold=True, space_before=6, space_after=4)


def q(doc, text, *, size=SIZE_BODY, space_after=SPACE_Q, first_line=None):
    add_para(doc, text, size=size, space_after=space_after, first_line=first_line)


def blank_page(unit_cn: str, page: int) -> Document:
    doc = new_doc()
    paper_header(doc, unit_cn)
    add_para(doc, "【待补】本页原卷照片尚未提供；上传后按原卷排版补全。", size=10, color=RGB_SKY_DEEP, space_after=10)
    for i in range(1, 8):
        q(doc, f"{i}. ________________________________________________", space_after=10)
    footer(doc, unit_cn, page)
    return doc


def docx_to_pdf(docx_path: Path, pdf_path: Path, word) -> None:
    docx_path = docx_path.resolve()
    pdf_path = pdf_path.resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    # 先写到纯 ASCII 临时路径，避免中文路径导致 Word COM 异常
    ascii_pdf = ROOT / "_tmp" / "word_export" / f"{docx_path.stem}.pdf"
    ascii_pdf.parent.mkdir(parents=True, exist_ok=True)
    d = word.Documents.Open(str(docx_path), ReadOnly=True)
    try:
        d.ExportAsFixedFormat(str(ascii_pdf), 17)  # wdExportFormatPDF
    except Exception:
        d.SaveAs(str(ascii_pdf), FileFormat=17)
    d.Close(False)
    shutil.copy2(ascii_pdf, pdf_path)


def fit_one(pdf_path: Path) -> None:
    """若略超一页，等比缩进单页，避免丢题。"""
    doc = pymupdf.open(pdf_path)
    if doc.page_count <= 1:
        doc.close()
        return
    a4_w, a4_h = 595, 842
    margin = 20
    pixs = [doc[i].get_pixmap(matrix=pymupdf.Matrix(1.6, 1.6), alpha=False) for i in range(doc.page_count)]
    doc.close()
    total_h = sum(p.height for p in pixs)
    max_w = max(p.width for p in pixs)
    avail_w, avail_h = a4_w - 2 * margin, a4_h - 2 * margin
    scale = min(avail_w / max_w, avail_h / total_h, 1.0)
    out = pymupdf.open()
    page = out.new_page(width=a4_w, height=a4_h)
    y = margin
    for pix in pixs:
        w, h = pix.width * scale, pix.height * scale
        x = margin + (avail_w - w) / 2
        page.insert_image(pymupdf.Rect(x, y, x + w, y + h), pixmap=pix)
        y += h
    out.save(pdf_path, deflate=True, garbage=4)
    out.close()


# ——— U1（对齐 u01-p01..p04） ———
def u01_p1() -> Document:
    doc = new_doc()
    paper_header(doc, "第一单元")
    section(doc, "一、填空。")
    q(doc, "1. 10 个一万是（　　），10 个一百万是（　　），一千万是（　　）个十万，一亿是（　　）个一百万。", space_after=6)
    gap(doc, 28)
    q(doc, "2. 在 ○ 里填上“＞”“＜”或“＝”。", space_after=4)
    q(doc, "　　5430079 ○ 5430790　　　　1010100 ○ 110100", space_after=4)
    q(doc, "　　48 万 ○ 480000　　　　　　6299000 ○ 630 万", space_after=6)
    gap(doc, 28)
    q(
        doc,
        "3. 马里亚纳海沟，是目前所知地球上最深的海沟，最深处在斐查兹海渊，为 11034 米，是地球的最深点。"
        "横线上的数读作（　　　　　　　　）米。它是由（　　）个万和（　　）个一组成的。",
        space_after=6,
    )
    gap(doc, 28)
    q(
        doc,
        "4. 一个八位数，各个数位上都是 9，再加上 1，得到的数是（　　　　　　）。"
        "新得到的这个数是（　　）位数，最高位在（　　）位上。",
        space_after=6,
    )
    gap(doc, 28)
    q(
        doc,
        "5. 嫦娥六号月球探测器从月球背面起飞，成功采回 1935.3 克样品。"
        "从月球到地球的平均距离约三十八万四千四百千米。"
        "横线上的数写作（　　　　）千米，省略“万”后面的尾数约是（　　）万千米。",
        space_after=6,
    )
    gap(doc, 28)
    q(doc, "6. 28058306 这个数中，万级的数字 8 表示（　　　　　　），个级的数字 8 表示（　　　　　　）。", space_after=6)
    gap(doc, 28)
    q(doc, "7. 下面 □ 里可以填哪些数字？把这些数字填在括号里。", space_after=6)
    q(doc, "　　8□989≈8 万，□里可以填（　　　　　　）。", space_after=10)
    q(doc, "　　10□0074000≈11 亿，□里可以填（　　　　　　）。", space_after=8)
    footer(doc, "第一单元", 1)
    return doc


def u01_p2() -> Document:
    doc = new_doc()
    q(
        doc,
        "8. 35□8270060 是一个十位数，□里填（　　）时，这个数最接近 35 亿；"
        "如果这个数最接近 36 亿，□里应填（　　）。",
        space_after=12,
    )
    q(
        doc,
        "9. 算盘是我国古代的伟大发明，是我国传统的计算工具。"
        "如图，算盘表示的数写作____________________。"
        "请在下面数线上用“↑”标出这个数的大致位置。",
        space_after=4,
    )
    add_image(doc, DIAG / "u1_abacus_numline_exact.jpg", IMG_NUMLINE, space_after=12)
    q(doc, "10. 11 颗珠子，放在不同的数位上表示的数不同。下图表示的是五位数 51023。", space_after=4)
    add_image(doc, DIAG / "u1_place_value_exact.jpg", IMG_PLACE, space_after=8)
    q(doc, "如果用这 11 颗珠子组成一个新的五位数（每个数位上都要有珠子），这个五位数最大是（　　　　）。", space_after=12)
    section(doc, "二、选一选。")
    q(doc, "1. 543100 中的“3”表示（　　）。", space_after=4)
    q(doc, "　　① 3 个一百　　② 3 个一千　　③ 3 个一万　　④ 3 个十万", size=SIZE_OPT, space_after=10)
    q(doc, "2. 有一个数，万级上是 406，个级上是 273，这个数是（　　）。", space_after=4)
    q(doc, "　　① 406273　　② 4060273　　③ 4062730　　④ 40600273", size=SIZE_OPT, space_after=10)
    q(doc, "3. 在数字 4 和 7 之间添（　　）个 0，可以组成四千万零七。", space_after=4)
    q(doc, "　　① 4　　② 5　　③ 6　　④ 7", size=SIZE_OPT, space_after=8)
    footer(doc, "第一单元", 2)
    return doc


def u01_p3() -> Document:
    doc = new_doc()
    q(doc, "4. 数学课上，四位同学用不同的方法表示了 120000，其中不正确的是（　　）。", space_after=3)
    add_image(doc, DIAG / "u1_mc120000_exact.jpg", 12.5, space_after=6)
    q(doc, "5. 一个数的近似数是 476 万，如果原来这个数万位上的数字是 6，那么原数千位上的数字最大是（　　）。", space_after=3)
    q(doc, "　　① 4　　② 5　　③ 0　　④ 9", size=SIZE_OPT, space_after=6)
    q(doc, "6. 下面四个数中，（　　）可能是图中 M 点表示的数。", space_after=3)
    add_image(doc, DIAG / "u1_numline_M_exact.jpg", 9.5, space_after=4)
    q(doc, "　　① 63000　　② 65000　　③ 67000　　④ 69000", size=SIZE_OPT, space_after=6)
    section(doc, "三、按要求完成下面各题。")
    q(doc, "1. 连一连。", space_after=3)
    q(doc, "　　一个 0 都不读　　　　读出一个 0　　　　读出两个 0", space_after=4)
    q(doc, "　　80072050　　80700025　　87025000　　87205000", space_after=8)
    q(doc, "2. 填上合适的数。", space_after=3)
    q(doc, "　　(1) 379614＝100000×（　）＋（　）×7＋（　）×9＋100×（　）＋10×（　）＋（　）×1", space_after=5)
    q(doc, "　　(2) 看数线填一填（50000—60000—70000）。", space_after=8)
    q(doc, "3. 将表格中四大行星到太阳的平均距离按从大到小的顺序排一排。", space_after=3)
    tb = doc.add_table(rows=2, cols=5)
    tb.style = "Table Grid"
    for i, h in enumerate(["行星", "地球", "木星", "水星", "金星"]):
        tb.rows[0].cells[i].text = h
    for i, d in enumerate(["到太阳的平均距离（千米）", "149600000", "778330000", "57910000", "108200000"]):
        tb.rows[1].cells[i].text = d
    gap(doc, 6)
    q(doc, "从大到小：________________ → ________________ → ________________ → ________________", space_after=4)
    footer(doc, "第一单元", 3)
    return doc


def u01_p4() -> Document:
    doc = new_doc()
    section(doc, "四、列竖式计算（带※的题目要验算）。")
    q(doc, "1. 76×45＝　　　　　　　　　　2. 21.4－7.9＝", space_after=8)
    gap(doc, 56)
    q(doc, "3. 572÷7＝　　　　　　　　　　※4. 843÷5＝", space_after=8)
    gap(doc, 56)
    section(doc, "五、根据要求完成下面各题。")
    q(
        doc,
        "2022 年 2 月 4 日，第 24 届冬季奥林匹克运动会在北京开幕。"
        "国家体育场（鸟巢）于 2003 年 12 月 24 日开工建设，2008 年 6 月 28 日竣工，"
        "总投资 2267000000 元，建筑面积 258000 平方米，可容纳观众约 91000 人。"
        "本届冬奥会，中国体育代表团共获得 9 枚金牌、4 枚银牌、2 枚铜牌，共 15 枚奖牌。",
        size=10,
        first_line=Cm(0.74),
        space_after=10,
    )
    q(doc, "1. 将横线上的数按要求写下来。", space_after=4)
    q(doc, "　　2267000000 读作（　　　　　　　　　　　　　　）。", space_after=8)
    q(
        doc,
        "　　这个数中左边的“2”在（　　）位上，表示（　　　　　　）；"
        "右边的“2”在（　　）位上，表示（　　　　　　）。",
        space_after=8,
    )
    q(doc, "　　258000 省略万位后面的尾数，求出的近似数约是（　　）万。", space_after=10)
    q(doc, "2. 选一选。① 准确数　　② 近似数", space_after=4)
    q(doc, "　　“可容纳观众约 91000 人”中的 91000 是（　　）；“中国队共获得 9 枚金牌……”中的 9 是（　　）。", space_after=10)
    q(
        doc,
        "3. 冬奥会期间，小明看新闻时听到一条信息：“……带动约 3 亿人参与冰雪运动。”"
        "于是，他想利用所学的有关“四舍五入”的知识推测，这里的“约 3 亿人”最多可以是多少人。"
        "请把你的想法写出来。",
        space_after=6,
    )
    write_lines(doc, 5)
    footer(doc, "第一单元", 4)
    return doc


# ——— U2 ———
def u02_p1() -> Document:
    doc = new_doc()
    paper_header(doc, "第二单元")
    section(doc, "一、填空。")
    q(doc, "1. 1 周角＝（　　）平角＝（　　）直角。", space_after=4)
    q(doc, "　　（　　）角＜（　　）角＜（　　）角＜（　　）角＜周角。", space_after=12)
    q(doc, "2. 从早上 6 时到中午 12 时，时针转过（　　）°，相当于 2 个（　　）角的度数。", space_after=12)
    q(doc, "3. 下图中箭头所指的位置表示（　　）角，请你用“△”标出周角的位置。", space_after=4)
    add_image(doc, DIAG / "u2_degree_ray_exact.jpg", IMG_WIDE, space_after=12)
    q(doc, "4. 东东在用量角器量角时，错误地把外圈刻度当成内圈刻度，读出的度数是 56°，正确的度数应该是（　　）°。", space_after=12)
    q(
        doc,
        "5. 如右图，城城用半圆形的材料制作了一个量角器，它被分成了 9 个同样大小的角。"
        "如果用这个量角器测量 ∠1 的大小，∠1＝（　　）°。",
        space_after=4,
    )
    add_image(doc, DIAG / "u2_9sector_exact.jpg", IMG_SMALL, space_after=10)
    q(
        doc,
        "6. “二十四节气”是古人通过观察天体运行，认知一年中时令、气候、物候等变化规律所形成的知识体系。"
        "古人将太阳周年运动轨迹 360° 划分为 24 等份，每一等份为一个节气，统称“二十四节气”，"
        "每个节气的太阳运动轨迹是（　　）°。",
        size=10,
        space_after=12,
    )
    section(doc, "二、选一选。")
    q(doc, "1. 两个锐角可以组成的角不可能是（　　）。", space_after=4)
    q(doc, "　　① 锐角　　② 直角　　③ 钝角　　④ 平角", size=SIZE_OPT, space_after=8)
    footer(doc, "第二单元", 1)
    return doc


def u02_p2() -> Document:
    doc = new_doc()
    q(doc, "2. 如图，汽车经过收费亭时，转杆会慢慢地升起。转杆升起的过程中，与竖杆形成的角的变化情况为（　　）。", size=10, space_after=2)
    add_image(doc, DIAG / "u2_toll_exact.jpg", 7.2, space_before=2, space_after=3)
    q(doc, "　　① 直角→钝角→周角　　② 锐角→直角→钝角　　③ 直角→钝角→平角　　④ 锐角→钝角→直角", size=9, space_after=5)
    q(doc, "3. 从人体脊柱健康的角度考虑，座椅靠背角度在 103°～112° 之间。下面各图中符合要求的是（　　）。", size=10, space_after=2)
    add_image(doc, DIAG / "u2_chairs_exact.jpg", 9.5, space_before=2, space_after=5)
    q(doc, "4. 丽丽将一张长方形纸进行折叠（如图），∠1 的度数是（　　）。", size=10, space_after=2)
    add_image(doc, DIAG / "u2_fold_rect_exact.jpg", 4.5, space_before=2, space_after=3)
    q(doc, "　　① 90°　　② 105°　　③ 135°　　④ 150°", size=10, space_after=5)
    q(doc, "5. 思思选择了初级道，滑雪道和地面的夹角是 10°，爸爸选择了高级道，滑雪道和地面的夹角大约是（　　）。", size=10, space_after=2)
    add_image(doc, DIAG / "u2_ski_exact.jpg", 6.5, space_before=2, space_after=3)
    q(doc, "　　① 20°　　② 40°　　③ 60°　　④ 80°", size=10, space_after=5)
    section(doc, "三、解决问题。")
    q(doc, "1. 先估计，再量一量图中各角的度数并填空。", size=10, space_after=2)
    add_image(doc, DIAG / "u2_measure_angles_exact.jpg", 8.0, space_before=2, space_after=3)
    q(doc, "　　∠1＝（　　）°　　　　∠2＝（　　）°", size=10, space_after=5)
    q(doc, "2. 选择合适的方法在方框中画出下面各角，并标明它们分别是哪一种角。", size=10, space_after=2)
    add_image(doc, DIAG / "u2_draw_boxes_exact.jpg", 9.2, space_before=2, space_after=3)
    q(doc, "　　(1) 50°（　　）角　　　　(2) 150°（　　）角", size=10)
    footer(doc, "第二单元", 2)
    return doc


def u02_p3() -> Document:
    doc = new_doc()
    q(doc, "3. 把一张圆形纸连续对折三次。想一想，填一填。", space_after=6)
    add_image(doc, DIAG / "u2_circle_fold_exact.jpg", IMG_WIDE, space_after=16)
    q(doc, "4. 想一想，填一填。", space_after=6)
    q(doc, "　　(1) 填出下面三角尺上每个角的度数。", space_after=4)
    add_image(doc, DIAG / "u2_set_squares_exact.jpg", 12.5, space_after=12)
    q(doc, "　　(2) 填出下面三角尺上所标角的度数。", space_after=4)
    add_image(doc, DIAG / "u2_compose_angles_exact.jpg", IMG_WIDE, space_after=14)
    q(doc, "5. 求出下面图中指定角的度数。", space_after=6)
    add_image(doc, DIAG / "u2_intersect_exact.jpg", IMG_WIDE, space_after=8)
    footer(doc, "第二单元", 3)
    return doc


def u02_p4() -> Document:
    doc = new_doc()
    q(doc, "6. 下面是一个破损的量角器，请你在这个破损的量角器上画一个 75° 的角，并在图中标出角的度数。", space_after=4)
    add_image(doc, DIAG / "u2_broken_protractor_exact.jpg", 10.5, space_after=14)
    q(
        doc,
        "7. 如下图，东东想折一个纸飞机，先把一张正方形纸对折产生一条折痕，再将点 B 和点 C 都折到折痕的点 G 上。"
        "已知 ∠1＝60°，那么 ∠2 等于多少度？",
        space_after=4,
    )
    add_image(doc, DIAG / "u2_plane_fold_exact.jpg", 12.0, space_after=8)
    write_lines(doc, 2)
    q(doc, "8. 放风筝比赛时，选手们所用的风筝线一样长，假如他们都把风筝线放到最长。", space_after=4)
    add_image(doc, DIAG / "u2_kites_exact.jpg", 12.0, space_after=8)
    q(doc, "　　(1) 如图，量一量，甲的风筝线与地面的夹角是（　　）°，乙的风筝线与地面的夹角是（　　）°。", space_after=8)
    q(doc, "　　(2) 风筝飞的高度和风筝线与地面的夹角有什么关系？________________________________", space_after=8)
    q(doc, "　　(3) 如果丙的风筝线与地面的夹角为 30°，他的风筝飞得比甲、乙的高吗？请把这个角也在上图中画出来。", space_after=6)
    footer(doc, "第二单元", 4)
    return doc


# ——— U3 ———
def u03_p1() -> Document:
    doc = new_doc()
    paper_header(doc, "第三单元")
    section(doc, "一、填空。")
    q(doc, "1. 23 个 12 的和是（　　）。26 的 17 倍是（　　）。", space_after=4)
    gap(doc, 22)
    q(doc, "2. 最大的两位数与最小的三位数的积是（　　）。", space_after=4)
    gap(doc, 22)
    q(doc, "3. 457 加上（　　）正好是 82 的 9 倍。", space_after=4)
    gap(doc, 22)
    q(
        doc,
        "4. 2024 年 10 月 30 日凌晨，我国神舟十九号载人飞船发射取得圆满成功，三名航天员顺利进驻中国空间站。"
        "中国空间站绕地球飞行一圈大约需要 90 分钟，照这样计算，一天（24 小时）可以绕地球飞行（　　）圈。",
        space_after=4,
    )
    gap(doc, 18)
    q(doc, "5. 观察下面的算式和得数有什么特点，根据你的发现填一填。", space_after=6)
    q(doc, "　　12×9－8＝100", space_after=4)
    q(doc, "　　123×9－7＝1100", space_after=4)
    q(doc, "　　1234×9－6＝11100", space_after=4)
    q(doc, "　　12345×9－5＝（　　）", space_after=4)
    q(doc, "　　……", space_after=4)
    q(doc, "　　123456789×9－1＝（　　）", space_after=4)
    gap(doc, 16)
    q(doc, "6. 在计算 12×14 这道题时，同学们用了不同的方法。在对的方法后面的（　　）内打“√”。", space_after=6)
    q(doc, "　　东东：14＋14＋14＋14＋14＋14＋14＋14＋14＋14＋14＋14（　　）", space_after=6)
    q(doc, "　　城城：12×7＋2（　　）", space_after=6)
    q(doc, "　　思思：14×6＋14×6（　　）", space_after=6)
    q(doc, "　　乐乐：12×10＋12×4（　　）", space_after=6)
    footer(doc, "第三单元", 1, 4)
    return doc


def u03_p2() -> Document:
    doc = new_doc()
    q(
        doc,
        "7. 一块长方形绿地，如果长增加 1 m，面积就增加 16 m²；"
        "如果宽增加 1 m，面积就增加 25 m²。这块绿地的面积是（　　）。",
        space_after=6,
    )
    gap(doc, 24)
    section(doc, "二、选一选。")
    q(
        doc,
        "1. 我国发射的第一颗人造地球卫星绕地球 1 圈需要 114 分，绕地球 11 圈需要多少分？"
        "乐乐用如图所示的竖式进行了计算，竖式中“←”所指部分表示（　　）。",
        space_after=4,
    )
    add_image(doc, DIAG / "u3_114x11_exact.jpg", 6.2, space_after=6)
    q(doc, "　　① 人造地球卫星绕地球 1 圈需要 114 分", size=SIZE_OPT, space_after=4)
    q(doc, "　　② 人造地球卫星绕地球 1 圈需要 1140 分", size=SIZE_OPT, space_after=4)
    q(doc, "　　③ 人造地球卫星绕地球 10 圈需要 114 分", size=SIZE_OPT, space_after=4)
    q(doc, "　　④ 人造地球卫星绕地球 10 圈需要 1140 分", size=SIZE_OPT, space_after=6)
    gap(doc, 14)
    q(
        doc,
        "2. 在用计算器计算 3090×120 时，错误地输成 3090×20。"
        "除了清除后再重新输入外，下列（　　）操作也可以得到正确结果。",
        space_after=4,
    )
    q(doc, "　　① ÷10　　② ×10　　③ ×6　　④ ÷6", size=SIZE_OPT, space_after=6)
    gap(doc, 14)
    q(
        doc,
        "3. 学校开展“诗歌创作”活动，将优秀作品编辑成一本诗集。每本诗集需要 32 张纸，"
        "给四年级的 298 名同学每人制作一本诗集，需要准备多少张纸？"
        "下面四位同学，（　　）的估算方法能解决这个问题。",
        space_after=6,
    )
    q(doc, "　　① 东东：298×32≈8940（把 32 看作 30）", size=SIZE_OPT, space_after=5)
    q(doc, "　　② 城城：298×32≈8700（298≈290，32≈30）", size=SIZE_OPT, space_after=5)
    q(doc, "　　③ 思思：298×32≈9600（298≈300）", size=SIZE_OPT, space_after=5)
    q(doc, "　　④ 乐乐：298×32≈9000（298≈300，32≈30）", size=SIZE_OPT, space_after=6)
    footer(doc, "第三单元", 2, 4)
    return doc



def u03_p3() -> Document:
    doc = new_doc()
    q(
        doc,
        "4. 一栋大楼有 70 层，每层有 32 扇窗户，每扇窗户有 6 块玻璃。"
        "下列式子没有意义的是（　　）。",
        space_after=4,
    )
    q(doc, "　　① 70×32÷6　　② 32×6　　③ 70×32　　④ 70×32×6", size=SIZE_OPT, space_after=10)
    q(
        doc,
        "5. 乐乐用竖式计算晚餐总费用。比较右图式中的甲和乙，下面说法正确的是（　　）。",
        space_after=4,
    )
    add_image(doc, DIAG / "u3_dinner_jia_yi.jpg", 5.5, space_after=6)
    q(doc, "　　① 甲＞乙　　② 甲＜乙　　③ 甲＝乙　　④ 无法比较", size=SIZE_OPT, space_after=10)
    section(doc, "三、竖式计算。")
    q(doc, "　　29×24＝　　　　　　340×25＝", space_after=14)
    q(doc, "　　26×308＝　　　　　80×460＝", space_after=14)
    section(doc, "四、解决问题。")
    q(doc, "1. 蔬菜组运来 15 车黄瓜，每车 65 袋，一共运来黄瓜多少袋？", space_after=6)
    write_lines(doc, 2)
    q(
        doc,
        "2. 早上妈妈去公园锻炼，步行 9 分钟后，手机计步 App 显示如图。"
        "照这样计算，她步行 27 分钟，能走多少步？",
        space_after=4,
    )
    add_image(doc, DIAG / "u3_steps_app.jpg", 7.5, space_after=6)
    write_lines(doc, 2)
    footer(doc, "第三单元", 3, 4)
    return doc


def u03_p4() -> Document:
    doc = new_doc()
    q(
        doc,
        "3. 一个社区共有 52 个住户，一个住户每天大约要产生 3 袋垃圾。"
        "这个社区一个星期（7 天）大约会产生多少袋垃圾？",
        space_after=6,
    )
    write_lines(doc, 2)
    q(
        doc,
        "4. 学校准备在礼堂召开家庭教育讲座，礼堂内每排有 131 个座位，共 22 排，"
        "有 2500 位家长来参加此次讲座，礼堂的座位够吗？",
        space_after=6,
    )
    write_lines(doc, 3)
    q(
        doc,
        "5. 母亲节来临之际，花店推出了康乃馨的促销活动。张老师要为学校购买 250 盆康乃馨，"
        "那么他按照现价购买比按照原价购买少花了多少钱？",
        space_after=4,
    )
    q(doc, "　　原价：每盆 30 元　　现价：56 元 / 2 盆", space_after=6)
    write_lines(doc, 3)
    q(
        doc,
        "6. 学校准备开展数学节活动，李老师要为魔方比赛准备 245 个魔方。"
        "请你帮他计算一下，在哪里购买魔方比较优惠。",
        space_after=4,
    )
    q(doc, "　　A 商店：原价 12 元/个；促销：每满 100 元减 15 元", size=SIZE_OPT, space_after=4)
    q(doc, "　　B 商店：原价 12 元/个；促销：买 8 个送 1 个", size=SIZE_OPT, space_after=6)
    write_lines(doc, 4)
    footer(doc, "第三单元", 4, 4)
    return doc


# ——— U4 ———
def u04_p1() -> Document:
    doc = new_doc()
    paper_header(doc, "第四单元")
    section(doc, "一、填空。")
    q(
        doc,
        "1. 故宫文创店全天接待消费者 1280 人，上午 659 人，下午（　　）人。"
        "是根据数量关系（　　）－（　　）＝（　　）来解决问题的。",
        space_after=4,
    )
    gap(doc, 20)
    q(
        doc,
        "2. 图书馆购买了 15 套《经典名著丛书》，每套 108 元，图书馆一共花了（　　）元，"
        "是根据数量关系（　　）×（　　）＝（　　）来解决问题的。",
        space_after=4,
    )
    gap(doc, 20)
    q(
        doc,
        "3. 沪宁高速公路全长 274 千米，一辆汽车从南京开往上海，行驶 3 小时后离上海还有 34 千米，"
        "这辆汽车平均每小时行驶（　　）千米。",
        space_after=4,
    )
    gap(doc, 20)
    q(doc, "4. 某校四年级男生 113 人，比女生少 46 人，四年级共有学生（　　）人。", space_after=4)
    gap(doc, 20)
    q(doc, "5. 在括号里填“单价”“数量”“总价”或它们之间的关系式。", space_after=6)
    q(doc, "　　(1) 思思和妈妈购物时，妈妈说：“牛肉真是太贵了！”妈妈的说法指的是（　　）高。", space_after=4)
    gap(doc, 10)
    q(doc, "　　(2) 每台笔记本电脑 4360 元，买 2 台要用多少钱？题目中已知（　　）和（　　），要求的是（　　）。", space_after=4)
    gap(doc, 10)
    q(doc, "　　(3) 每套校服 120 元，买 5 套要用多少钱？解决这个问题用到的数量关系式是（　　）。", space_after=4)
    gap(doc, 16)
    q(
        doc,
        "6. 王老师从 A 市到 B 市出差，两地相距约 1260 千米，她早上 8:50 出发，当天 14:50 到达。"
        "根据以上信息，可以推断她乘坐的交通工具是（　　）。",
        space_after=6,
    )
    tb = doc.add_table(rows=2, cols=5)
    tb.style = "Table Grid"
    for i, h in enumerate(["交通工具", "汽车", "普通列车", "高铁列车", "飞机"]):
        tb.rows[0].cells[i].text = h
    for i, h in enumerate(["速度", "80 千米/时", "120 千米/时", "230 千米/时", "730 千米/时"]):
        tb.rows[1].cells[i].text = h
    gap(doc, 12)
    footer(doc, "第四单元", 1, 4)
    return doc


def u04_p2() -> Document:
    """内容多：必须 Word 单页矢量字；溢出后 fit_one 会整页位图缩放，字变小。"""
    doc = new_doc()
    q(
        doc,
        "7. 一款毛衣单价 125 元，如图乘法竖式中，箭头所指的部分可以表示（　　）件毛衣的总价，这部分是（　　）元。",
        space_after=4,
    )
    add_image(doc, DIAG / "u4_125x23_exact.jpg", 4.6, space_after=4)
    section(doc, "二、选一选。")
    q(
        doc,
        "1. 我国高铁技术发展迅速，复兴号列车的运营时速最高可达每小时 350 千米。"
        "一列高铁以这个速度行驶 15 分钟能行驶多少千米？是求（　　）。",
        space_after=3,
    )
    q(doc, "　　① 速度　　② 路程　　③ 时间　　④ 车次", size=SIZE_OPT, space_after=6)
    q(doc, "2. 体育社团购买 10 个同样的篮球，花了 400 元，每个篮球多少元？是求（　　）。", space_after=3)
    q(doc, "　　① 单价　　② 数量　　③ 总价　　④ 速度", size=SIZE_OPT, space_after=6)
    q(doc, "3. 比一比，（　　）的速度最快。", space_after=3)
    q(doc, "　　① 八级大风：约 20 米/秒　　② 高速列车：约 5 千米/分", size=SIZE_OPT, space_after=2)
    q(doc, "　　③ 民用客机：约 900 千米/时　　④ 小轿车：约 90 千米/时", size=SIZE_OPT, space_after=6)
    q(
        doc,
        "4. 城城骑自行车锻炼身体，每分钟行 225 米，12 分钟行多少米？"
        "竖式中箭头所指的这一步是在计算（　　）。",
        space_after=3,
    )
    add_image(doc, DIAG / "u4_225x12_exact.jpg", 4.6, space_after=3)
    q(doc, "　　① 1 分钟可以行多少米　　② 2 分钟可以行多少米", size=SIZE_OPT, space_after=2)
    q(doc, "　　③ 10 分钟可以行多少米　　④ 12 分钟可以行多少米", size=SIZE_OPT, space_after=6)
    q(doc, "5. 下面不能用 15×4 解决的是选项（　　）中的问题。", space_after=3)
    q(doc, "　　① 一根彩带长 15 米，4 根一共长多少米？", size=SIZE_OPT, space_after=2)
    q(doc, "　　② 甲有 15 元，乙是甲的 4 倍，乙有多少钱？", size=SIZE_OPT, space_after=2)
    q(doc, "　　③ 宽 15 米，长是宽的 4 倍，求这块地的面积。", size=SIZE_OPT, space_after=2)
    q(doc, "　　④ 鸡蛋现价每千克 15 元，买 4 千克需要多少元？（原价 20 元/千克）", size=SIZE_OPT, space_after=4)
    footer(doc, "第四单元", 2, 4)
    return doc



def u04_p3() -> Document:
    doc = new_doc()
    q(
        doc,
        "6. 东东、乐乐分别从相距 14 千米的两地同时出发，相向而行。"
        "东东每小时行 4 千米，乐乐每小时行 3 千米。"
        "算式 3×[14÷(4＋3)] 求的是（　　）。",
        space_after=4,
    )
    q(doc, "　　① 经过几小时相遇　　② 相遇时东东行的路程", size=SIZE_OPT, space_after=3)
    q(doc, "　　③ 相遇时乐乐行的路程　　④ 两人一共行驶的路程", size=SIZE_OPT, space_after=10)
    q(
        doc,
        "7. 东东家离学校大约 1200 米。他早上 7:30 从家出发，走路去学校，平均每分钟走 50 米。"
        "早上 7:50 东东最可能到达（　　）处。",
        space_after=4,
    )
    add_image(doc, DIAG / "u4_path_home_school.jpg", 12.0, space_after=8)
    section(doc, "三、竖式计算。")
    q(doc, "　　354×18＝　　　　　　750×40＝", space_after=14)
    q(doc, "　　75×504＝　　　　　　138×25＝", space_after=14)
    section(doc, "四、解决问题。")
    q(
        doc,
        "1. 阅读是我们获取知识、启智增慧的重要途径。"
        "学校计划为四年级 16 个班每班购买一套课外图书，共要花多少钱？（120 元/套）",
        space_after=6,
    )
    write_lines(doc, 2)
    q(
        doc,
        "2. 乐乐家和学校相距 900 米，她从家走到学校用时 18 分钟。"
        "如果她用同样的速度从家去相距 450 米的书店，需要用多长时间？",
        space_after=6,
    )
    write_lines(doc, 2)
    q(
        doc,
        "3. 秦汉时期的古书中记载：“千里马”可日行千里，夜行八百。"
        "秦汉时期的一里大约是现在的 420 米。“千里马”一昼夜最远可行多少米？",
        space_after=6,
    )
    write_lines(doc, 2)
    footer(doc, "第四单元", 3, 4)
    return doc


def u04_p4() -> Document:
    doc = new_doc()
    q(doc, "4. 王叔叔打算买 8 千克苹果和 9 千克葡萄，应付多少钱？", space_after=4)
    add_image(doc, DIAG / "u4_fruit_prices.jpg", 8.0, space_after=6)
    write_lines(doc, 3)
    q(
        doc,
        "5. 东东一家自驾前往承德旅行，全程 370 km。爸爸驾车行驶 160 km，平均每小时行驶 80 km。"
        "为避免疲劳驾驶，妈妈驾车行完余下行程，用了 3 小时。",
        space_after=4,
    )
    q(doc, "　　（1）妈妈驾车的平均速度是多少？（先画图分析，再解答）", space_after=6)
    write_lines(doc, 3)
    q(doc, "　　（2）根据上面信息，370÷(160÷80＋3) 解决的问题是（　　）。", space_after=8)
    q(doc, "6. 同学们在老师带领下去烈士陵园缅怀革命先烈。", space_after=4)
    q(doc, "　　① 同学们从学校步行去烈士陵园，8:20 出发，8:56 到达；", size=SIZE_OPT, space_after=3)
    q(doc, "　　② 老师带了 840 元去花店买花；", size=SIZE_OPT, space_after=3)
    q(doc, "　　③ 同学们的步行速度是 57 米/分；", size=SIZE_OPT, space_after=3)
    q(doc, "　　④ 老师刚好可以买 24 束百合花；老师也可以买 22 束菊花，还剩 4 元。", size=SIZE_OPT, space_after=6)
    q(doc, "　　（1）想计算“学校到烈士陵园有多远”应选择信息（　　）（填序号），解决这个问题用到的数量关系是（　　）。", space_after=6)
    q(doc, "　　（2）请你列式计算解决上面的问题。", space_after=6)
    write_lines(doc, 2)
    q(doc, "　　（3）请你提出其他数学问题并解答。", space_after=6)
    write_lines(doc, 3)
    footer(doc, "第四单元", 4, 4)
    return doc


# ——— U5 ———
def u05_p1() -> Document:
    doc = new_doc()
    paper_header(doc, "第五单元")
    section(doc, "一、填空。")
    q(doc, "1. 观察下面各图，量一量，并在括号里填上序号。", space_after=2)
    add_image(doc, DIAG / "u5_lines_exact.jpg", 12.5, space_before=2, space_after=3)
    q(doc, "　　互相垂直的是（　　），互相平行的是（　　）。", space_after=6)
    q(doc, "2. 在梯形下面的括号里画“○”，在平行四边形下面的括号里画“△”。", space_after=2)
    add_image(doc, DIAG / "u5_shapes_exact.jpg", 12.5, space_before=2, space_after=6)
    q(doc, "3. 从直线外一点到这条直线所画的（　　）最短，它的长度叫做这点到直线的（　　）。", space_after=6)
    q(
        doc,
        "4. 只有一组对边平行的四边形是（　　），互相平行的一组对边分别叫做（　　）和（　　），"
        "不平行的一组对边叫做（　　）。",
        space_after=6,
    )
    q(doc, "5. 一个梯形中最多有（　　）个直角，这样的梯形叫做（　　）梯形。", space_after=6)
    q(doc, "6. 等腰梯形的两腰（　　），两底角（　　）。", space_after=6)
    q(doc, "7. 一个平行四边形两条相邻的边长度分别是 15 厘米和 18 厘米，这个平行四边形的周长是（　　）厘米。", space_after=6)
    q(doc, "8. 有一组直线（如右图）：", space_after=2)
    add_image(doc, DIAG / "u5_abcd_exact.jpg", 7.5, space_before=2, space_after=4)
    q(doc, "　　其中直线（　　）和直线（　　）互相垂直；直线（　　）和直线（　　）互相平行。", space_after=4)
    footer(doc, "第五单元", 1, 4)
    return doc


def u05_p2() -> Document:
    """内容多：必须 Word 单页矢量字；溢出后 fit_one 会整页位图缩放，字变小。"""
    doc = new_doc()
    section(doc, "二、选一选。")
    r1 = doc.add_table(rows=1, cols=2)
    _clear_table_borders(r1)
    r1.columns[0].width = Cm(11.8)
    r1.columns[1].width = Cm(5.0)
    left = r1.cell(0, 0)
    cell_para(left, "1. 一个图形被挡住一部分，如图所示，这个图形不可能是（　　）。", size=SIZE_BODY, space_after=2)
    p = left.add_paragraph()
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run("　　① 等腰梯形　　② 平行四边形")
    set_run_font(run, size=SIZE_OPT)
    p = left.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run("　　③ 长方形　　④ 直角梯形")
    set_run_font(run, size=SIZE_OPT)
    add_cell_image(r1.cell(0, 1), DIAG / "u5_obscured_exact.jpg", 4.2)
    gap(doc, 3)
    q(doc, "2. 在一个等腰梯形中画一条直线，不能把它分成两个完全相同的（　　）。", space_after=1)
    q(doc, "　　① 梯形　　② 平行四边形　　③ 三角形　　④ 长方形", size=SIZE_OPT, space_after=3)
    q(doc, "3. 两组对边分别平行的四边形是（　　）。", space_after=1)
    q(doc, "　　① 直角梯形　　② 平行四边形　　③ 三角形　　④ 等腰梯形", size=SIZE_OPT, space_after=3)
    r4 = doc.add_table(rows=1, cols=2)
    _clear_table_borders(r4)
    r4.columns[0].width = Cm(8.5)
    r4.columns[1].width = Cm(8.3)
    left = r4.cell(0, 0)
    cell_para(left, "4. 如图，用圆规比较线段 AB、CD 的长短，结果正确的是（　　）。", size=SIZE_BODY, space_after=2)
    for opt in ("① CD＞AB", "② CD＝AB", "③ CD＜AB", "④ 无法确定"):
        p = left.add_paragraph()
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(opt)
        set_run_font(run, size=SIZE_OPT)
    add_cell_image(r4.cell(0, 1), DIAG / "u5_compass_exact.jpg", 7.2)
    gap(doc, 3)
    r5 = doc.add_table(rows=1, cols=2)
    _clear_table_borders(r5)
    r5.columns[0].width = Cm(10.2)
    r5.columns[1].width = Cm(6.6)
    left = r5.cell(0, 0)
    cell_para(
        left,
        "5. 如图，在梯形 ABCD 中，AD∥BC。将点 D 沿 AD 所在的直线向左平移，直到与 A 重合后停止运动。"
        "这个图形的变化顺序是（　　）。",
        size=SIZE_BODY,
        space_after=2,
    )
    for opt in (
        "① 梯形→平行四边形→梯形",
        "② 梯形→平行四边形→三角形",
        "③ 梯形→三角形→平行四边形→梯形",
        "④ 梯形→平行四边形→梯形→三角形",
    ):
        p = left.add_paragraph()
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(opt)
        set_run_font(run, size=SIZE_OPT)
    add_cell_image(r5.cell(0, 1), DIAG / "u5_trap_motion_exact.jpg", 5.8)
    gap(doc, 4)
    section(doc, "三、解决问题。")
    q(doc, "1. 按要求画出图形。", space_after=2)
    q(doc, "　　（1）过点 P 画角两边的垂线。", space_after=2)
    add_image(doc, DIAG / "u5_angle_P_exact.jpg", 5.0, space_before=0, space_after=3)
    q(doc, "　　（2）分别过直线 l 上方的点 A、下方的点 B 画已知直线 l 的垂线。", space_after=2)
    add_image(doc, DIAG / "u5_line_AB_exact.jpg", 6.8, space_before=0, space_after=2)
    q(doc, "　　你所画的两条垂线的位置关系是互相（　　）。", space_after=2)
    footer(doc, "第五单元", 2, 4)
    return doc


def u05_p3() -> Document:
    """作答空留给画图，但仍须单页矢量字，禁止 fit_one 压成小字。"""
    doc = new_doc()
    q(doc, "　　（3）画出从 P 点到直线的最短线段，再量出它的长度是（　　）毫米。", space_after=2)
    add_image(doc, DIAG / "u5_p_to_line.jpg", 6.5, space_before=1, space_after=3)
    q(doc, "　　（4）画一个长 4 厘米、宽 3 厘米的长方形。", space_after=3)
    gap(doc, 92)
    q(doc, "2. 测量并回答问题。", space_after=2)
    add_image(doc, DIAG / "u5_parallelogram_measure.jpg", 6.8, space_before=1, space_after=3)
    q(doc, "　　（1）量出平行四边形四条边的长度，并填在横线上。", space_after=2)
    q(doc, "　　AB＝________，BC＝________，CD＝________，DA＝________。", space_after=2)
    q(doc, "　　通过测量边长可以知道：________________________________。", space_after=4)
    q(doc, "　　（2）量出平行四边形四个角的度数，并填在横线上。", space_after=2)
    q(doc, "　　∠A＝________，∠B＝________，∠C＝________，∠D＝________。", space_after=2)
    q(doc, "　　通过测量角的度数，我发现：________________________________。", space_after=4)
    q(doc, "3. 看图回答问题。", space_after=2)
    q(
        doc,
        "　　（1）下面是一条公路的示意图，点 P 处是一个公园。从公园修一条路直达公路 AO 段，"
        "要使修的路最短，应该怎么修？请在图上画出来。",
        space_after=2,
    )
    add_image(doc, DIAG / "u5_road_AO.jpg", 8.0, space_before=1, space_after=2)
    footer(doc, "第五单元", 3, 4)
    return doc


def u05_p4() -> Document:
    doc = new_doc()
    q(doc, "　　（2）在下面方格中分别画出一个等腰梯形和一个直角梯形，并标出梯形的各部分名称。", space_after=2)
    add_image(doc, DIAG / "u5_grid_blank.jpg", 14.0, space_before=2, space_after=8)
    q(
        doc,
        "4. 在梯形中画一条线段，可以把梯形分成两个图形。给出下面几种不同的情况，"
        "请你先任选一种在括号里打“√”，然后在梯形中画一画。",
        space_after=4,
    )
    q(doc, "　　（1）一个平行四边形和一个梯形。（　　）", space_after=3)
    q(doc, "　　（2）两个梯形。（　　）", space_after=3)
    q(doc, "　　（3）两个三角形。（　　）", space_after=4)
    add_image(doc, DIAG / "u5_trap_divide.jpg", 7.5, space_before=2, space_after=10)
    q(
        doc,
        "5.（选做）如图，在梯形 ABCD 中，AB∥DC，∠B＝90°，BC＝8 cm，CD＝24 cm，AB＝26 cm。"
        "点 P 从 C 出发，以 1 cm/s 的速度向 D 运动；点 Q 从 A 出发，以 1 cm/s 的速度向 B 运动。"
        "两点同时出发，当一个动点到达端点时，另一个动点随之停止运动。"
        "经过多少时间，四边形 AQPD 是平行四边形？",
        space_after=4,
    )
    add_image(doc, DIAG / "u5_trap_PQ.jpg", 14.0, space_before=2, space_after=6)
    write_lines(doc, 3)
    footer(doc, "第五单元", 4, 4)
    return doc


# ——— U6 条形统计图 ———
def u06_p1() -> Document:
    doc = new_doc()
    paper_header(doc, "第六单元")
    section(doc, "一、填空。")
    q(
        doc,
        "1. “五岳”是我国传统文化中五大名山的总称，分别为东岳泰山、西岳华山、南岳衡山、北岳恒山、中岳嵩山。"
        "如图是我国“五岳”海拔统计图，根据统计图回答问题。",
        space_after=3,
    )
    add_image(doc, DIAG / "u6_wuyue.jpg", 12.2, space_before=2, space_after=4)
    q(doc, "　　（1）图中纵轴每格代表（　　　　）米。", space_after=6)
    q(doc, "　　（2）“五岳”中（　　　　）海拔最高，是（　　　　）米；（　　　　）最低，是（　　　　）米。", space_after=6)
    q(doc, "　　（3）“五岳”海拔从高到低排序依次是：（　　）＞（　　）＞（　　）＞（　　）＞（　　）。", space_after=8)
    q(
        doc,
        "2. 乐乐和思思在研学中了解到水资源是有限的，节约用水十分重要。她们各自调查了自己家 2025 年各季度用水量的情况，"
        "用统计图做了对比分析。",
        space_after=3,
    )
    add_image(doc, DIAG / "u6_water.jpg", 13.0, space_before=2, space_after=4)
    q(doc, "　　（1）乐乐家第二季度的用水量是（　　　　）吨。", space_after=6)
    q(doc, "　　（2）思思家用水量最少的是第（　　　　）季度。", space_after=6)
    q(doc, "　　（3）乐乐家用水量和思思家相比，在第（　　　　）季度相差最多，相差了（　　　　）吨。", space_after=4)
    footer(doc, "第六单元", 1, 4)
    return doc


def u06_p2() -> Document:
    doc = new_doc()
    q(doc, "3. 东东调查了四年级学生喜欢《西游记》人物的情况。", space_after=2)
    add_image(doc, DIAG / "u6_xiyou.jpg", 12.2, space_before=1, space_after=2)
    q(
        doc,
        "　　（1）观察上面的统计图，东东在调查 10 人喜欢《西游记》人物的情况中，喜欢（　　　　）的人最多，有（　　）人；"
        "在调查 50 人喜欢《西游记》人物的情况中，喜欢（　　　　）的人最多，有（　　）人。",
        space_after=4,
    )
    q(doc, "　　（2）想一想：两幅统计图都是调查喜欢《西游记》人物的情况，为什么结果不同？", space_after=2)
    gtb = doc.add_table(rows=1, cols=2)
    _clear_table_borders(gtb)
    gtb.columns[0].width = Cm(3.2)
    gtb.columns[1].width = Cm(12.5)
    add_cell_image(gtb.cell(0, 0), DIAG / "u6_girl.jpg", 2.4)
    cell_para(gtb.cell(0, 1), "　　________________________________________________", size=SIZE_BODY, space_after=6)
    p2 = gtb.cell(0, 1).add_paragraph()
    p2.paragraph_format.space_after = Pt(4)
    r2 = p2.add_run("　　________________________________________________")
    set_run_font(r2, size=SIZE_BODY)
    gap(doc, 2)
    section(doc, "二、选一选。")
    q(doc, "1. 把一张统计表画成条形统计图，“以 1 代表 5”，如果条形太长那么可以（　　）。", space_after=2)
    q(doc, "　　① 以 1 代表 1　　② 以 1 代表 10　　③ 把表中数据改小　　④ 把表中数据改大", size=SIZE_OPT, space_after=3)
    q(doc, "2. 如图，这幅条形统计图统计的内容可能是（　　）。", space_after=2)
    q2 = doc.add_table(rows=1, cols=2)
    _clear_table_borders(q2)
    q2.columns[0].width = Cm(10.8)
    q2.columns[1].width = Cm(5.0)
    left = q2.cell(0, 0)
    cell_para(left, "① 东东 6～10 岁的身高", space_after=2)
    p = left.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run("② 北京市 8 至 12 月份的月平均气温")
    set_run_font(run, size=SIZE_OPT)
    p = left.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run("③ 四年级 5 个班参加轮滑社团的人数")
    set_run_font(run, size=SIZE_OPT)
    p = left.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run("④ 某商场一天四种品牌矿泉水的销售情况")
    set_run_font(run, size=SIZE_OPT)
    add_cell_image(q2.cell(0, 1), DIAG / "u6_mc2_chart.jpg", 4.0)
    gap(doc, 4)
    q(
        doc,
        "3. 学校举办“读书节”活动，乐乐调查了哪类图书最受同学欢迎，并将调查的结果制成如下统计表。"
        "与统计表中表示的信息相一致的统计图是（　　）。",
        space_after=2,
    )
    grid_table(doc, [
        ["图书种类", "科技类", "文学类", "漫画类", "故事类"],
        ["人数", "15", "3", "27", "15"],
    ])
    gap(doc, 4)
    add_image(doc, DIAG / "u6_books_mc.jpg", 12.2, space_before=1, space_after=2)
    footer(doc, "第六单元", 2, 4)
    return doc


def u06_p3() -> Document:
    doc = new_doc()
    q(doc, "4. 观察统计图，下列哪个结论是正确的？（　　）", space_after=2)
    add_image(doc, DIAG / "u6_sports.jpg", 11.0, space_before=1, space_after=3)
    q(doc, "　　① 四年级比五年级有更多的同学喜欢游泳。", size=SIZE_OPT, space_after=1)
    q(doc, "　　② 四年级和五年级大部分同学都喜欢跑步。", size=SIZE_OPT, space_after=1)
    q(doc, "　　③ 喜欢跑步的人数，五年级比四年级多。", size=SIZE_OPT, space_after=1)
    q(doc, "　　④ 喜欢滑冰的人数，五年级是四年级的 2 倍。", size=SIZE_OPT, space_after=6)
    section(doc, "三、列竖式计算。")
    q(doc, "268×45＝                    109×23＝", space_after=4)
    gap(doc, 52)
    section(doc, "四、解决问题。")
    q(
        doc,
        "1. 李叔叔打算选择两种不同的交通方式上班，第一周坐公交车，第二周骑自行车。"
        "下面是他这两周每天上班路上所用时间的情况统计表。",
        space_after=3,
    )
    grid_table(doc, [
        ["交通方式", "星期一", "星期二", "星期三", "星期四", "星期五"],
        ["坐公交车", "34", "30", "45", "27", "39"],
        ["骑自行车", "38", "36", "35", "37", "34"],
    ])
    gap(doc, 4)
    q(doc, "　　（单位：分）", size=9, space_after=4)
    q(doc, "　　（1）根据统计表中的数据，将下面统计图补充完整。", space_after=3)
    add_image(doc, DIAG / "u6_commute.jpg", 12.6, space_before=1, space_after=4)
    footer(doc, "第六单元", 3, 4)
    return doc


def u06_p4() -> Document:
    doc = new_doc()
    q(doc, "　　（2）观察条形统计图，星期（　　　　）和星期（　　　　）李叔叔骑自行车上班所用的时间少于坐公交车所用的时间。", space_after=8)
    q(doc, "　　（3）根据以上数据，你建议李叔叔今后上班采用哪种出行方式？请说明你的理由。", space_after=4)
    write_lines(doc, 4, width="________________________________________________")
    q(
        doc,
        "2. 2023 年中国汽车出口首次超过日本跃居世界首位，成为全球最大的汽车出口国。",
        space_after=3,
    )
    add_image(doc, DIAG / "u6_cars.jpg", 13.6, space_before=2, space_after=4)
    q(doc, "　　（1）2019－2025 年期间，中国汽车出口量最少的是（　　　　）年，出口量是（　　　　）万辆。", space_after=8)
    q(
        doc,
        "　　（2）2019 年日本汽车出口量比中国多（　　　　）万辆。（　　　　）年中国汽车出口量和日本汽车出口量相差最多，"
        "多出口（　　　　）万辆。",
        space_after=8,
    )
    q(doc, "　　（3）根据上面的数据信息，请你预测一下中国 2026 年的汽车出口量可能是（　　　　）万辆，把理由写在下面。", space_after=4)
    write_lines(doc, 3, width="________________________________________________")
    footer(doc, "第六单元", 4, 4)
    return doc


PAGE_BUILDERS = {
    "u01": [u01_p1, u01_p2, u01_p3, u01_p4],
    "u02": [u02_p1, u02_p2, u02_p3, u02_p4],
    "u03": [u03_p1, u03_p2, u03_p3, u03_p4],
    "u04": [u04_p1, u04_p2, u04_p3, u04_p4],
    "u05": [u05_p1, u05_p2, u05_p3, u05_p4],
    "u06": [u06_p1, u06_p2, u06_p3, u06_p4],
}


def build_answer_doc(uid: str, title: str) -> Document:
    doc = new_doc()
    add_para(doc, f"{title} · 参考答案", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=3)
    add_para(doc, "单独答案页 · 可只打印这一页", size=9, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    md = ANSWER_MD.get(uid)
    if md and md.exists():
        for raw in md.read_text(encoding="utf-8").splitlines():
            line = raw.rstrip()
            if not line or line.startswith(">"):
                continue
            if line.startswith("#"):
                add_para(doc, line.lstrip("# ").strip(), size=11, bold=True, space_before=4, space_after=2)
            else:
                add_para(doc, line.replace("**", "").replace("`", ""), size=9.5, space_after=1)
    else:
        add_para(doc, "参考答案待按原卷补全。", size=10, color=RGB_SKY_DEEP)
    return doc


def main() -> int:
    import win32com.client

    only = {a for a in sys.argv[1:] if a in PAGE_BUILDERS}
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    tmp = ROOT / "_tmp" / "a4_word_pages"
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        for uid, builders in PAGE_BUILDERS.items():
            if only and uid not in only:
                continue
            stem = OUT_MAP[uid]
            stem.parent.mkdir(parents=True, exist_ok=True)
            print("==", uid)
            page_pdfs = []
            for i, builder in enumerate(builders, 1):
                docx_path = tmp / f"{uid}_p{i}.docx"
                pdf_path = tmp / f"{uid}_p{i}.pdf"
                builder().save(str(docx_path))
                docx_to_pdf(docx_path, pdf_path, word)
                before = pymupdf.open(pdf_path)
                n_before = before.page_count
                chars_before = sum(len(p.get_text().strip()) for p in before)
                before.close()
                if n_before > 1:
                    fit_one(pdf_path)
                after = pymupdf.open(pdf_path)
                print(
                    f"  p{i} word_pages={n_before} chars={chars_before} "
                    f"-> final_pages={after.page_count} final_chars={sum(len(p.get_text().strip()) for p in after)} "
                    f"size={pdf_path.stat().st_size}"
                )
                after.close()
                page_pdfs.append(pdf_path)

            # 合成为可编辑 docx（InsertFile，避免 Clipboard Paste 失败）
            full_docx = Path(str(stem) + ".docx")
            first = word.Documents.Open(str((tmp / f"{uid}_p1.docx").resolve()))
            for i in range(2, len(builders) + 1):
                end = first.Content
                end.Collapse(0)  # wdCollapseEnd
                end.InsertBreak(7)  # wdPageBreak
                end = first.Content
                end.Collapse(0)
                end.InsertFile(str((tmp / f"{uid}_p{i}.docx").resolve()))
            first.SaveAs(str(full_docx.resolve()))
            first.Close(False)

            q_out = Path(str(stem) + "_试卷.pdf")
            full = pymupdf.open()
            for p in page_pdfs:
                src = pymupdf.open(p)
                full.insert_pdf(src, from_page=0, to_page=0)
                src.close()
            full.save(q_out, deflate=True, garbage=4)
            full.close()

            title_cn = {
                "u01": "第一单元 · 大数的认识",
                "u02": "第二单元 · 角的度量",
                "u03": "第三单元 · 三位数乘两位数",
                "u04": "第四单元 · 加法模型和乘法模型",
                "u05": "第五单元 · 平行四边形和梯形",
                "u06": "第六单元 · 条形统计图",
            }[uid]
            ans_docx = Path(str(stem) + "_答案.docx")
            ans_pdf = Path(str(stem) + "_答案.pdf")
            ans_tmp_docx = tmp / f"{uid}_答案.docx"
            ans_tmp_pdf = tmp / f"{uid}_答案.pdf"
            build_answer_doc(uid, title_cn).save(str(ans_tmp_docx))
            docx_to_pdf(ans_tmp_docx, ans_tmp_pdf, word)
            shutil.copy2(ans_tmp_docx, ans_docx)
            shutil.copy2(ans_tmp_pdf, ans_pdf)

            combo = Path(str(stem) + ".pdf")
            c = pymupdf.open()
            q = pymupdf.open(q_out)
            c.insert_pdf(q)
            q.close()
            a = pymupdf.open(ans_pdf)
            c.insert_pdf(a)
            a.close()
            c.save(combo, deflate=True, garbage=4)
            c.close()

            unit_name = UNIT_DIRS[uid]
            orig = ROOT / "units" / unit_name / "04-考前测试" / "original"
            orig.mkdir(parents=True, exist_ok=True)
            for suffix in (".docx", ".pdf", "_试卷.pdf", "_答案.pdf", "_答案.docx"):
                src = Path(str(stem) + suffix)
                if src.exists():
                    shutil.copy2(src, orig / src.name)
            print("  ok", q_out.name, q_out.stat().st_size)
    finally:
        word.Quit()
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
