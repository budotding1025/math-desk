# -*- coding: utf-8 -*-
"""Archive U6 photos, split 4 pages, draw bar charts with PIL, crop girl figure."""
from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "units" / "u06-条形统计图" / "04-考前测试" / "source"
PAGE_DIR = SRC_DIR / "pages"
FIG = ROOT / "printables" / "_diagrams"
ASSET_A = Path(
    r"C:\Users\ASUS\.cursor\projects\d-AI-WorkSPACE-Math-Desk\assets"
    r"\8e0f65958fa180a5b0a53b118d1c1281-c3add751-8ffa-40f5-91b9-58398059dbd6.png"
)
ASSET_B = Path(
    r"C:\Users\ASUS\.cursor\projects\d-AI-WorkSPACE-Math-Desk\assets"
    r"\dc1791dfa374bea2c610f22ab7e1275a-0bd0a39d-8b12-477a-b149-4427263e87b1.png"
)

for p in (SRC_DIR, PAGE_DIR, FIG):
    p.mkdir(parents=True, exist_ok=True)

INK = "#1a1a1a"
GRID = "#d0d0d0"
BAR_A = "#b8c0c8"
BAR_B = "#5a626a"


def font(size: int):
    for name in (
        r"C:\Windows\Fonts\simsun.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\msyh.ttc",
    ):
        p = Path(name)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def text_w(d, s, f):
    b = d.textbbox((0, 0), s, font=f)
    return b[2] - b[0]


def save(im: Image.Image, path: Path):
    im.save(path, quality=94)
    print("fig", path.name, im.size)


def new(w, h):
    return Image.new("RGB", (w, h), "white"), None


def canvas(w, h):
    im = Image.new("RGB", (w, h), "white")
    return im, ImageDraw.Draw(im)


def archive_and_split():
    a = SRC_DIR / "upload-01.png"
    b = SRC_DIR / "upload-02.png"
    shutil.copy2(ASSET_A, a)
    shutil.copy2(ASSET_B, b)
    im1 = Image.open(a).convert("RGB")
    im2 = Image.open(b).convert("RGB")
    w1, h1 = im1.size
    w2, h2 = im2.size
    pages = [
        im1.crop((0, 0, w1 // 2, h1)),
        im1.crop((w1 // 2, 0, w1, h1)),
        im2.crop((0, 0, w2 // 2, h2)),
        im2.crop((w2 // 2, 0, w2, h2)),
    ]
    for i, pg in enumerate(pages, 1):
        pg.save(PAGE_DIR / f"p{i:02d}.jpg", quality=95)
        print("page", i, pg.size)
    return pages


def crop_frac(im: Image.Image, box, path: Path, scale=2.5):
    w, h = im.size
    l, t, r, b = box
    out = im.crop((int(l * w), int(t * h), int(r * w), int(b * h))).convert("RGB")
    out = ImageOps.autocontrast(out, cutoff=0.4)
    out = ImageEnhance.Sharpness(out).enhance(1.3)
    out = out.resize((max(1, int(out.width * scale)), max(1, int(out.height * scale))), Image.Resampling.LANCZOS)
    out.save(path, quality=94)
    print("crop", path.name, out.size)


def draw_wuyue():
    im, d = canvas(1100, 620)
    f10, f12, f14 = font(20), font(22), font(26)
    d.text((280, 12), "我国“五岳”海拔统计图", fill=INK, font=f14)
    d.text((860, 18), "2024年3月", fill=INK, font=f10)
    d.text((8, 280), "海拔/米", fill=INK, font=f12)
    left, right, top, bottom = 90, 1050, 70, 500
    d.rectangle([left, top, right, bottom], outline=INK, width=2)
    ymax = 2400
    for i, yv in enumerate(range(0, 2401, 400)):
        y = bottom - int((yv / ymax) * (bottom - top))
        d.line([left, y, right, y], fill=GRID, width=1)
        lab = str(yv)
        d.text((left - 8 - text_w(d, lab, f10), y - 10), lab, fill=INK, font=f10)
    names = ["东岳\n泰山", "西岳\n华山", "南岳\n衡山", "北岳\n恒山", "中岳\n嵩山"]
    vals = [1533, 2155, 1300, 2016, 1492]
    n = len(vals)
    gap = (right - left) / n
    bw = int(gap * 0.48)
    for i, (name, v) in enumerate(zip(names, vals)):
        cx = left + gap * (i + 0.5)
        h = int((v / ymax) * (bottom - top))
        x0, x1 = int(cx - bw / 2), int(cx + bw / 2)
        d.rectangle([x0, bottom - h, x1, bottom], fill=BAR_A, outline=INK, width=2)
        d.text((int(cx - text_w(d, str(v), f10) / 2), bottom - h - 26), str(v), fill=INK, font=f10)
        lines = name.split("\n")
        d.text((int(cx - text_w(d, lines[0], f10) / 2), bottom + 8), lines[0], fill=INK, font=f10)
        d.text((int(cx - text_w(d, lines[1], f10) / 2), bottom + 32), lines[1], fill=INK, font=f10)
    d.line([left, bottom, right, bottom], fill=INK, width=2)
    save(im, FIG / "u6_wuyue.jpg")


def draw_water():
    im, d = canvas(1180, 560)
    f10, f14 = font(20), font(24)
    title = "乐乐家和思思家2025年各季度用水量情况统计图"
    d.text((180, 12), title, fill=INK, font=f14)
    left, right, top, bottom = 160, 1080, 70, 430
    d.rectangle([left, top, right, bottom], outline=INK, width=2)
    xmax = 42
    for xv in range(0, 45, 5):
        x = left + int((xv / xmax) * (right - left))
        d.line([x, top, x, bottom], fill=GRID, width=1)
        lab = str(xv)
        d.text((x - text_w(d, lab, f10) / 2, bottom + 8), lab, fill=INK, font=f10)
    d.text((520, 510), "用水量/吨", fill=INK, font=f10)
    seasons = ["第四季度", "第三季度", "第二季度", "第一季度"]
    lele = [24, 35, 23, 18]
    sisi = [27, 40, 26, 20]
    row_h = (bottom - top) / 4
    bh = int(row_h * 0.28)
    for i, (s, a, b) in enumerate(zip(seasons, lele, sisi)):
        cy = top + row_h * (i + 0.5)
        d.text((20, int(cy - 10)), s, fill=INK, font=f10)
        wa = int((a / xmax) * (right - left))
        wb = int((b / xmax) * (right - left))
        d.rectangle([left, int(cy - bh - 4), left + wa, int(cy - 4)], fill="#d0d0d0", outline=INK, width=2)
        d.rectangle([left, int(cy + 4), left + wb, int(cy + 4 + bh)], fill=BAR_B, outline=INK, width=2)
        d.text((left + wa + 8, int(cy - bh - 6)), str(a), fill=INK, font=f10)
        d.text((left + wb + 8, int(cy + 2)), str(b), fill=INK, font=f10)
    d.rectangle([900, 80, 930, 100], fill="#d0d0d0", outline=INK, width=1)
    d.text((940, 80), "乐乐家", fill=INK, font=f10)
    d.rectangle([900, 108, 930, 128], fill=BAR_B, outline=INK, width=1)
    d.text((940, 108), "思思家", fill=INK, font=f10)
    d.text((30, 240), "季度", fill=INK, font=f10)
    save(im, FIG / "u6_water.jpg")


def draw_xiyou():
    im, d = canvas(1400, 560)
    f9, f11 = font(18), font(20)
    panels = [
        (40, "四年级10名学生喜欢《西游记》人物情况统计图", [2, 3, 4, 1], 6, None),
        (740, "四年级50名学生喜欢《西游记》人物情况统计图", [10, 15, 20, 5], 30, 2),
    ]
    people = ["唐僧", "悟空", "八戒", "沙僧"]
    for x0, title, data, ymax, hide in panels:
        d.text((x0 + 20, 10), title, fill=INK, font=f11)
        left, right, top, bottom = x0 + 50, x0 + 620, 60, 470
        d.rectangle([left, top, right, bottom], outline=INK, width=2)
        d.text((x0 + 8, 240), "人数", fill=INK, font=f9)
        step = ymax // 6
        for k in range(0, ymax + 1, step):
            y = bottom - int((k / ymax) * (bottom - top))
            d.line([left, y, right, y], fill=GRID, width=1)
            lab = str(k)
            d.text((left - 8 - text_w(d, lab, f9), y - 8), lab, fill=INK, font=f9)
        gap = (right - left) / 4
        bw = int(gap * 0.42)
        for i, (name, v) in enumerate(zip(people, data)):
            cx = left + gap * (i + 0.5)
            h = int((v / ymax) * (bottom - top))
            d.rectangle([int(cx - bw / 2), bottom - h, int(cx + bw / 2), bottom], fill=BAR_A, outline=INK, width=2)
            label = "（    ）" if hide == i else str(v)
            d.text((int(cx - text_w(d, label, f9) / 2), bottom - h - 24), label, fill=INK, font=f9)
            d.text((int(cx - text_w(d, name, f9) / 2), bottom + 10), name, fill=INK, font=f9)
        d.text((x0 + 300, 520), "人物", fill=INK, font=f9)
    save(im, FIG / "u6_xiyou.jpg")


def draw_mc2():
    im, d = canvas(420, 340)
    left, right, top, bottom = 40, 390, 20, 310
    d.rectangle([left, top, right, bottom], outline=INK, width=2)
    vals = [6.2, 7.0, 6.5, 7.3]
    gap = (right - left) / 4
    bw = int(gap * 0.45)
    for i, v in enumerate(vals):
        cx = left + gap * (i + 0.5)
        h = int((v / 10) * (bottom - top))
        d.rectangle([int(cx - bw / 2), bottom - h, int(cx + bw / 2), bottom], fill=BAR_A, outline=INK, width=2)
    save(im, FIG / "u6_mc2_chart.jpg")


def draw_books_mc():
    im, d = canvas(1400, 380)
    f12 = font(24)
    series = [[15, 3, 27, 15], [15, 27, 3, 15], [27, 15, 15, 3], [15, 3, 15, 8]]
    labels = ["①", "②", "③", "④"]
    for n, (vals, lab) in enumerate(zip(series, labels)):
        x0 = 30 + n * 345
        d.text((x0 + 140, 8), lab, fill=INK, font=f12)
        left, right, top, bottom = x0 + 20, x0 + 310, 50, 350
        d.rectangle([left, top, right, bottom], outline=INK, width=2)
        gap = (right - left) / 4
        bw = int(gap * 0.5)
        for i, v in enumerate(vals):
            cx = left + gap * (i + 0.5)
            h = int((v / 30) * (bottom - top - 8))
            d.rectangle([int(cx - bw / 2), bottom - h, int(cx + bw / 2), bottom], fill=BAR_A, outline=INK, width=2)
    save(im, FIG / "u6_books_mc.jpg")


def draw_sports():
    im, d = canvas(980, 430)
    f10, f13 = font(20), font(24)
    d.text((180, 10), "四、五年级同学周末喜欢的运动项目统计图", fill=INK, font=f13)
    left, right, top, bottom = 140, 900, 60, 340
    d.rectangle([left, top, right, bottom], outline=INK, width=2)
    xmax = 18
    for xv in range(0, 19, 2):
        x = left + int((xv / xmax) * (right - left))
        d.line([x, top, x, bottom], fill=GRID, width=1)
        lab = str(xv)
        d.text((x - text_w(d, lab, f10) / 2, bottom + 8), lab, fill=INK, font=f10)
    d.text((500, 390), "人数", fill=INK, font=f10)
    items = ["游泳", "滑冰", "跑步"]
    g4 = [3, 8, 15]
    g5 = [5, 6, 11]
    row_h = (bottom - top) / 3
    bh = int(row_h * 0.28)
    for i, (s, a, b) in enumerate(zip(items, g4, g5)):
        cy = top + row_h * (i + 0.5)
        d.text((40, int(cy - 10)), s, fill=INK, font=f10)
        wa = int((a / xmax) * (right - left))
        wb = int((b / xmax) * (right - left))
        d.rectangle([left, int(cy - bh - 3), left + wa, int(cy - 3)], fill="#d0d0d0", outline=INK, width=2)
        d.rectangle([left, int(cy + 3), left + wb, int(cy + 3 + bh)], fill=BAR_B, outline=INK, width=2)
        d.text((left + wa + 6, int(cy - bh - 6)), str(a), fill=INK, font=f10)
        d.text((left + wb + 6, int(cy + 2)), str(b), fill=INK, font=f10)
    d.rectangle([720, 70, 748, 90], fill="#d0d0d0", outline=INK, width=1)
    d.text((756, 70), "四年级", fill=INK, font=f10)
    d.rectangle([720, 98, 748, 118], fill=BAR_B, outline=INK, width=1)
    d.text((756, 98), "五年级", fill=INK, font=f10)
    d.text((8, 70), "运动项目", fill=INK, font=f10)
    save(im, FIG / "u6_sports.jpg")


def draw_commute():
    im, d = canvas(1180, 620)
    f10, f13 = font(20), font(24)
    d.text((250, 10), "李叔叔坐公交车和骑自行车上班所用时间统计图", fill=INK, font=f13)
    left, right, top, bottom = 90, 1100, 70, 500
    d.rectangle([left, top, right, bottom], outline=INK, width=2)
    d.text((8, 250), "时间/分", fill=INK, font=f10)
    ymin, ymax = 20, 52
    for yv in (25, 30, 35, 40, 45, 50):
        y = bottom - int(((yv - ymin) / (ymax - ymin)) * (bottom - top))
        d.line([left, y, right, y], fill=GRID, width=1)
        lab = str(yv)
        d.text((left - 8 - text_w(d, lab, f10), y - 10), lab, fill=INK, font=f10)
    days = ["星期一", "星期二", "星期三", "星期四", "星期五"]
    bus = [34, 30, 45, None, 39]
    bike = [38, 36, 35, None, 34]
    gap = (right - left) / 5
    bw = int(gap * 0.28)
    for i, day in enumerate(days):
        cx = left + gap * (i + 0.5)
        d.text((int(cx - text_w(d, day, f10) / 2), bottom + 10), day, fill=INK, font=f10)
        if bus[i] is None:
            continue
        h1 = int(((bus[i] - ymin) / (ymax - ymin)) * (bottom - top))
        h2 = int(((bike[i] - ymin) / (ymax - ymin)) * (bottom - top))
        x1 = int(cx - bw - 4)
        x2 = int(cx + 4)
        d.rectangle([x1, bottom - h1, x1 + bw, bottom], fill="#d0d0d0", outline=INK, width=2)
        d.rectangle([x2, bottom - h2, x2 + bw, bottom], fill=BAR_B, outline=INK, width=2)
        d.text((x1, bottom - h1 - 22), str(bus[i]), fill=INK, font=f10)
        d.text((x2, bottom - h2 - 22), str(bike[i]), fill=INK, font=f10)
    d.rectangle([860, 80, 888, 100], fill="#d0d0d0", outline=INK, width=1)
    d.text((896, 80), "坐公交车", fill=INK, font=f10)
    d.rectangle([860, 108, 888, 128], fill=BAR_B, outline=INK, width=1)
    d.text((896, 108), "骑自行车", fill=INK, font=f10)
    d.text((520, 560), "工作日", fill=INK, font=f10)
    save(im, FIG / "u6_commute.jpg")


def draw_cars():
    im, d = canvas(1280, 720)
    f10, f13 = font(20), font(24)
    d.text((280, 10), "2019－2025年中国和日本汽车出口量统计图", fill=INK, font=f13)
    left, right, top, bottom = 90, 1200, 70, 620
    d.rectangle([left, top, right, bottom], outline=INK, width=2)
    d.text((6, 300), "汽车出口量/万辆", fill=INK, font=f10)
    ymax = 900
    for yv in range(0, 901, 100):
        y = bottom - int((yv / ymax) * (bottom - top))
        d.line([left, y, right, y], fill=GRID, width=1)
        lab = str(yv)
        d.text((left - 8 - text_w(d, lab, f10), y - 10), lab, fill=INK, font=f10)
    years = ["2019", "2020", "2021", "2022", "2023", "2024", "2025"]
    cn = [102, 100, 202, 311, 491, 564, 833]
    jp = [482, 374, 382, 384, 442, 421, 405]
    gap = (right - left) / 7
    bw = int(gap * 0.28)
    for i, y in enumerate(years):
        cx = left + gap * (i + 0.5)
        h1 = int((cn[i] / ymax) * (bottom - top))
        h2 = int((jp[i] / ymax) * (bottom - top))
        x1 = int(cx - bw - 3)
        x2 = int(cx + 3)
        d.rectangle([x1, bottom - h1, x1 + bw, bottom], fill="#d0d0d0", outline=INK, width=2)
        d.rectangle([x2, bottom - h2, x2 + bw, bottom], fill=BAR_B, outline=INK, width=2)
        d.text((x1 - 4, bottom - h1 - 22), str(cn[i]), fill=INK, font=f10)
        d.text((x2 - 4, bottom - h2 - 22), str(jp[i]), fill=INK, font=f10)
        d.text((int(cx - text_w(d, y, f10) / 2), bottom + 10), y, fill=INK, font=f10)
    d.rectangle([980, 90, 1008, 110], fill="#d0d0d0", outline=INK, width=1)
    d.text((1016, 90), "中国", fill=INK, font=f10)
    d.rectangle([980, 118, 1008, 138], fill=BAR_B, outline=INK, width=1)
    d.text((1016, 118), "日本", fill=INK, font=f10)
    d.text((600, 670), "年份", fill=INK, font=f10)
    save(im, FIG / "u6_cars.jpg")


def main():
    pages = archive_and_split()
    draw_wuyue()
    draw_water()
    draw_xiyou()
    draw_mc2()
    draw_books_mc()
    draw_sports()
    draw_commute()
    draw_cars()
    crop_frac(pages[1], (0.00, 0.322, 0.175, 0.418), FIG / "u6_girl.jpg", scale=4.0)
    trans = SRC_DIR.parent / "TRANSCRIPT.md"
    trans.write_text(
        "# 第六单元练习 · 条形统计图\n\n"
        "原卷标题：数学·四上·第六单元练习。时间 40 分钟。共 4 页。\n"
        "一填空、二选一选、三列竖式、四解决问题。统计图已按原卷数据重绘。\n",
        encoding="utf-8",
    )
    print("ok")


if __name__ == "__main__":
    main()
