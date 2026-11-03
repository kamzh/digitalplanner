#!/usr/bin/env python3
"""
Korean Study Planner — BASE build.
Generates a single hyperlinked, undated PDF sized for GoodNotes on iPad.

Structure (base stage):
  - Home page (6 linked section cards)
  - 6 dividers (Vocabulary, Grammar, Alphabet & Writing, The Four Skills,
    Sentence Building, Planner & Trackers)
  - 1 starter template per section
  - A persistent nav tab bar linking every page together
"""

import os
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ----------------------------------------------------------------------
# Paths
# ----------------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "fonts")
OUT_DIR = os.path.join(ROOT, "output")
OUT_PATH = os.path.join(OUT_DIR, "Korean_Study_Planner.pdf")

# ----------------------------------------------------------------------
# Fonts
# ----------------------------------------------------------------------
pdfmetrics.registerFont(TTFont("Gothic", os.path.join(FONT_DIR, "NanumGothic.ttf")))
pdfmetrics.registerFont(TTFont("GothicBold", os.path.join(FONT_DIR, "NanumGothicBold.ttf")))
pdfmetrics.registerFont(TTFont("Display", os.path.join(FONT_DIR, "NanumMyeongjo.ttf")))
pdfmetrics.registerFont(TTFont("DisplayBold", os.path.join(FONT_DIR, "NanumMyeongjoBold.ttf")))

# ----------------------------------------------------------------------
# Page geometry — portrait, 3:4, iPad/GoodNotes friendly
# ----------------------------------------------------------------------
PAGE_W, PAGE_H = 1620, 2160
MARGIN = 90
NAV_H = 104
CONTENT_TOP = PAGE_H - NAV_H
CONTENT_W = PAGE_W - 2 * MARGIN
CONTENT_BOTTOM = MARGIN + 40  # leave breathing room above the footer mark
TEMPLATE_BOTTOM = CONTENT_BOTTOM + 40  # templates also reserve room for prev/next nav
N_COPIES = 4  # reusable, undated spreads generated per section template

# ----------------------------------------------------------------------
# Palette — calm, warm, minimal
# ----------------------------------------------------------------------
BG = HexColor("#FBF8F3")
NAV_BG = HexColor("#F5F0E6")
INK = HexColor("#2E2B27")
INK_SOFT = HexColor("#7A736A")
INK_FAINT = HexColor("#B8AFA2")
LINE = HexColor("#E4DDD0")
LINE_STRONG = HexColor("#D6CCB9")
WHITE = white

# ----------------------------------------------------------------------
# Section data
# ----------------------------------------------------------------------
SECTIONS = [
    dict(
        key="vocab", num="01", tab="Vocab",
        kr="단어", en="Vocabulary",
        desc="Build your word bank with meaning, sound, and use.",
        bullets=[
            "Write the word, sound, and meaning",
            "Add one example sentence",
            "Mark words you've mastered",
        ],
        accent="#B97A6E",
        tmpl_kr="단어장", tmpl_en="Word List",
    ),
    dict(
        key="grammar", num="02", tab="Grammar",
        kr="문법", en="Grammar",
        desc="Patterns, particles, and how sentences hold together.",
        bullets=[
            "Record the pattern and its meaning",
            "Collect example sentences",
            "Practice writing your own",
        ],
        accent="#7C8F6E",
        tmpl_kr="문법 노트", tmpl_en="Grammar Note",
    ),
    dict(
        key="alphabet", num="03", tab="Alphabet",
        kr="한글 쓰기", en="Alphabet & Writing",
        desc="Hangul strokes, sounds, and handwriting practice.",
        bullets=[
            "Trace consonants and vowels",
            "Practice stroke order",
            "Combine letters into syllables",
        ],
        accent="#C08552",
        tmpl_kr="한글 쓰기 연습", tmpl_en="Writing Practice",
    ),
    dict(
        key="skills", num="04", tab="Skills",
        kr="네 가지 기능", en="The Four Skills",
        desc="Listening, speaking, reading, and writing practice.",
        bullets=[
            "Log listening & reading practice",
            "Log speaking & writing practice",
            "Rate your confidence each session",
        ],
        accent="#6E8AA6",
        tmpl_kr="학습 기록", tmpl_en="Skill Practice Log",
    ),
    dict(
        key="sentence", num="05", tab="Sentences",
        kr="문장 만들기", en="Sentence Building",
        desc="Combine words and grammar into real sentences.",
        bullets=[
            "Fill in subject, object, and verb",
            "Write the full sentence",
            "Add the English translation",
        ],
        accent="#8B6F8E",
        tmpl_kr="문장 만들기 연습", tmpl_en="Sentence Practice",
    ),
    dict(
        key="planner", num="06", tab="Trackers",
        kr="계획 & 기록", en="Planner & Trackers",
        desc="Weekly goals, study logs, and habit tracking.",
        bullets=[
            "Plan your study goals for the week",
            "Track daily study habits",
            "Reflect on your progress",
        ],
        accent="#5C8A82",
        tmpl_kr="주간 학습 트래커", tmpl_en="Weekly Study Tracker",
    ),
]
for s in SECTIONS:
    s["accent_c"] = HexColor(s["accent"])
    s["div_key"] = f"div_{s['key']}"


def tmpl_key(s, idx):
    return f"tmpl_{s['key']}_{idx}"


def tint(hexcolor, amount):
    """Mix a color toward white. amount=1 -> white, 0 -> original."""
    c = HexColor(hexcolor)
    r = c.red + (1 - c.red) * amount
    g = c.green + (1 - c.green) * amount
    b = c.blue + (1 - c.blue) * amount
    from reportlab.lib.colors import Color
    return Color(r, g, b)


# ----------------------------------------------------------------------
# Low-level drawing helpers
# ----------------------------------------------------------------------

def wrap_text(text, font, size, max_width):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if pdfmetrics.stringWidth(trial, font, size) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def tracked_width(text, font, size, char_space):
    return pdfmetrics.stringWidth(text, font, size) + char_space * len(text)


def draw_tracked(c, text, font, size, color, x, y, char_space=2.2, align="left"):
    w = tracked_width(text, font, size, char_space)
    if align == "center":
        x = x - w / 2
    elif align == "right":
        x = x - w
    t = c.beginText(x, y)
    t.setFont(font, size)
    t.setFillColor(color)
    t.setCharSpace(char_space)
    t.textOut(text)
    c.drawText(t)
    return w


def centered(c, text, font, size, color, cx, y):
    w = pdfmetrics.stringWidth(text, font, size)
    c.setFont(font, size)
    c.setFillColor(color)
    c.drawString(cx - w / 2, y, text)
    return w


def rounded_rect(c, x, y, w, h, r, fill=None, stroke=None, lw=1):
    c.saveState()
    if fill is not None:
        c.setFillColor(fill)
    if stroke is not None:
        c.setStrokeColor(stroke)
        c.setLineWidth(lw)
    c.roundRect(x, y, w, h, r, stroke=1 if stroke is not None else 0,
                fill=1 if fill is not None else 0)
    c.restoreState()


def hline(c, x1, x2, y, color=LINE, lw=1, dash=None):
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(lw)
    if dash:
        c.setDash(dash, 0)
    c.line(x1, y, x2, y)
    c.restoreState()


def ruled_lines(c, x, y_top, width, n, gap, color=LINE, lw=1):
    y = y_top
    for _ in range(n):
        hline(c, x, x + width, y, color=color, lw=lw)
        y -= gap
    return y


def small_caps_label(c, text, x, y, color=INK_SOFT, size=14, char_space=2.4, align="left", bold=False):
    font = "GothicBold" if bold else "Gothic"
    draw_tracked(c, text.upper(), font, size, color, x, y, char_space, align)


def dot(c, cx, cy, r, color):
    c.saveState()
    c.setFillColor(color)
    c.circle(cx, cy, r, stroke=0, fill=1)
    c.restoreState()


def open_circle(c, cx, cy, r, color, lw=1.2):
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(lw)
    c.circle(cx, cy, r, stroke=1, fill=0)
    c.restoreState()


def link(c, x1, y1, x2, y2, dest):
    c.linkRect("", dest, (x1, y1, x2, y2), relative=0, thickness=0)


def page_bg(c):
    c.setFillColor(BG)
    c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)


# ----------------------------------------------------------------------
# Nav tab bar — appears on every page
# ----------------------------------------------------------------------

def draw_navbar(c, active_key=None):
    y0 = PAGE_H - NAV_H
    c.setFillColor(NAV_BG)
    c.rect(0, y0, PAGE_W, NAV_H, stroke=0, fill=1)
    hline(c, 0, PAGE_W, y0, color=LINE_STRONG, lw=1.2)

    mid_y = y0 + NAV_H / 2 - 7

    # Brand / Home zone
    brand_x = MARGIN
    brand_w = 280
    c.setFont("DisplayBold", 21)
    c.setFillColor(INK)
    c.drawString(brand_x, mid_y, "한국어 플래너")
    link(c, 0, y0, brand_x + brand_w, PAGE_H, "home")

    # small "home" caption under brand mark, act as explicit affordance
    small_caps_label(c, "Home", brand_x, mid_y - 24, color=INK_FAINT, size=10.5, char_space=2)

    # divider between brand and tabs
    sep_x = brand_x + brand_w
    hline(c, sep_x, sep_x, y0 + 18, color=LINE_STRONG, lw=1)
    c.saveState()
    c.setStrokeColor(LINE_STRONG)
    c.setLineWidth(1)
    c.line(sep_x, y0 + 16, sep_x, PAGE_H - 16)
    c.restoreState()

    # Tabs zone
    zone_x = sep_x + 24
    zone_w = (PAGE_W - MARGIN) - zone_x
    tab_w = zone_w / len(SECTIONS)

    for i, s in enumerate(SECTIONS):
        tx0 = zone_x + tab_w * i
        tx1 = tx0 + tab_w
        cx = (tx0 + tx1) / 2
        active = (s["key"] == active_key)
        if active:
            centered(c, s["tab"], "GothicBold", 18.5, s["accent_c"], cx, mid_y)
            c.setStrokeColor(s["accent_c"])
            c.setLineWidth(3)
            uw = pdfmetrics.stringWidth(s["tab"], "GothicBold", 18.5)
            c.line(cx - uw / 2, mid_y - 14, cx + uw / 2, mid_y - 14)
        else:
            centered(c, s["tab"], "Gothic", 18, INK_SOFT, cx, mid_y)
        link(c, tx0, y0, tx1, PAGE_H, s["div_key"])


def breadcrumb(c, text, dest, y=None):
    if y is None:
        y = CONTENT_TOP - 50
    c.setFont("Gothic", 15)
    c.setFillColor(INK_SOFT)
    c.drawString(MARGIN, y, text)
    w = pdfmetrics.stringWidth(text, "Gothic", 15)
    link(c, MARGIN - 10, y - 10, MARGIN + w + 10, y + 22, dest)


def footer_mark(c, accent=None):
    fy = MARGIN - 34
    hline(c, MARGIN, PAGE_W - MARGIN, fy + 26, color=LINE)
    color = accent if accent else INK_FAINT
    dot(c, MARGIN + 4, fy + 10, 3, color)
    c.setFont("Gothic", 11.5)
    c.setFillColor(INK_FAINT)
    c.drawString(MARGIN + 18, fy + 5, "한국어 플래너 · Korean Study Planner")


# ----------------------------------------------------------------------
# Home page
# ----------------------------------------------------------------------

def draw_home(c):
    c.bookmarkPage("home")
    c.addOutlineEntry("Home", "home", level=0)
    page_bg(c)
    draw_navbar(c, active_key=None)

    cy = PAGE_W / 2
    y = CONTENT_TOP - 172
    small_caps_label(c, "Korean Study Planner", cy, y, color=INK_SOFT, size=15.5,
                      char_space=3.2, align="center")

    y -= 84
    centered(c, "한국어 플래너", "DisplayBold", 78, INK, cy, y)

    y -= 64
    centered(c, "매일 조금씩, 꾸준하게.", "Gothic", 21, INK_SOFT, cy, y)

    # ---- section cards, 2 columns x 3 rows — sized to fill the page ----
    gutter = 46
    grid_top = y - 108
    available_h = grid_top - CONTENT_BOTTOM
    card_h = (available_h - 2 * gutter) / 3
    card_w = (CONTENT_W - gutter) / 2

    for idx, s in enumerate(SECTIONS):
        row, col = idx // 2, idx % 2
        x = MARGIN + col * (card_w + gutter)
        top = grid_top - row * (card_h + gutter)
        bottom = top - card_h

        c.saveState()
        p = c.beginPath()
        p.roundRect(x, bottom, card_w, card_h, 18)
        c.clipPath(p, stroke=0, fill=0)
        rounded_rect(c, x, bottom, card_w, card_h, 18, fill=tint(s["accent"], 0.93))

        # large faint watermark numeral, bottom-right, as quiet decoration
        c.setFont("DisplayBold", card_h * 0.8)
        c.setFillColor(tint(s["accent"], 0.87))
        c.drawRightString(x + card_w - 10, bottom + card_h * 0.17, s["num"])
        c.restoreState()

        rounded_rect(c, x, bottom, card_w, card_h, 18, stroke=tint(s["accent"], 0.55), lw=1.2)

        pad = 40
        c.setFont("DisplayBold", 16)
        c.setFillColor(s["accent_c"])
        c.drawString(x + pad, top - 46, s["num"])

        c.setFont("GothicBold", 32)
        c.setFillColor(INK)
        c.drawString(x + pad, top - 102, s["kr"])

        small_caps_label(c, s["en"], x + pad, top - 131, color=INK_SOFT, size=13.5, char_space=2)

        lines = wrap_text(s["desc"], "Gothic", 16, card_w - 2 * pad - 30)
        ty = top - 172
        for ln in lines[:3]:
            c.setFont("Gothic", 16)
            c.setFillColor(INK_SOFT)
            c.drawString(x + pad, ty, ln)
            ty -= 25

        rule_y = bottom + 56
        hline(c, x + pad, x + card_w - pad, rule_y, color=tint(s["accent"], 0.55), lw=1)

        cta = "열기  Open →"
        c.setFont("GothicBold", 16)
        c.setFillColor(s["accent_c"])
        c.drawString(x + pad, bottom + 28, cta)

        link(c, x, bottom, x + card_w, top, s["div_key"])

    footer_mark(c)
    c.showPage()


# ----------------------------------------------------------------------
# Divider pages
# ----------------------------------------------------------------------

def draw_divider(c, s):
    c.bookmarkPage(s["div_key"])
    c.addOutlineEntry(f"{s['num']}  {s['en']}", s["div_key"], level=0)
    page_bg(c)
    draw_navbar(c, active_key=s["key"])

    breadcrumb(c, "← 홈  Home", "home")

    y = CONTENT_TOP - 170
    c.setFont("DisplayBold", 24)
    c.setFillColor(s["accent_c"])
    c.drawString(MARGIN, y, s["num"])

    y -= 84
    c.setFont("DisplayBold", 66)
    c.setFillColor(INK)
    c.drawString(MARGIN, y, s["kr"])

    y -= 42
    small_caps_label(c, s["en"], MARGIN, y, color=INK_SOFT, size=19, char_space=2.6)

    y -= 46
    c.setStrokeColor(s["accent_c"])
    c.setLineWidth(3)
    c.line(MARGIN, y, MARGIN + 120, y)

    y -= 56
    for ln in wrap_text(s["desc"], "Gothic", 19, CONTENT_W - 400):
        c.setFont("Gothic", 19)
        c.setFillColor(INK)
        c.drawString(MARGIN, y, ln)
        y -= 30

    y -= 30
    for b in s["bullets"]:
        dot(c, MARGIN + 5, y + 6, 3.4, s["accent_c"])
        c.setFont("Gothic", 16.5)
        c.setFillColor(INK_SOFT)
        c.drawString(MARGIN + 26, y, b)
        y -= 42

    # CTA button -> template
    y -= 26
    btn_w, btn_h = 470, 72
    rounded_rect(c, MARGIN, y - btn_h, btn_w, btn_h, 14, fill=s["accent_c"])
    label = f"템플릿 열기   Open Starter Template →"
    c.setFont("GothicBold", 18)
    c.setFillColor(WHITE)
    lw = pdfmetrics.stringWidth(label, "GothicBold", 18)
    c.drawString(MARGIN + (btn_w - lw) / 2, y - btn_h / 2 - 6, label)
    link(c, MARGIN, y - btn_h, MARGIN + btn_w, y, tmpl_key(s, 1))

    # Notes strip at bottom of divider — quick handwriting space, filled to the page edge
    notes_top = y - btn_h - 70
    small_caps_label(c, "메모  Notes", MARGIN, notes_top, color=INK_FAINT, size=13, char_space=2)
    gap = 58
    n_lines = max(4, int((notes_top - 34 - CONTENT_BOTTOM) / gap))
    ruled_lines(c, MARGIN, notes_top - 34, CONTENT_W, n_lines, gap, color=LINE)

    footer_mark(c, accent=s["accent_c"])
    c.showPage()


def template_header(c, s, idx, total):
    key = tmpl_key(s, idx)
    c.bookmarkPage(key)
    suffix = f"  ·  Set {idx}/{total}" if total > 1 else ""
    c.addOutlineEntry(f"{s['tmpl_en']}{suffix}", key, level=1)
    page_bg(c)
    draw_navbar(c, active_key=s["key"])
    breadcrumb(c, f"← {s['kr']}  Back", s["div_key"])

    y = CONTENT_TOP - 140
    c.setFont("DisplayBold", 38)
    c.setFillColor(INK)
    c.drawString(MARGIN, y, s["tmpl_kr"])
    small_caps_label(c, s["tmpl_en"], MARGIN, y - 30, color=s["accent_c"], size=14.5, char_space=2.4, bold=True)

    if total > 1:
        set_label = f"{idx} / {total}"
        c.setFont("Gothic", 14)
        c.setFillColor(INK_FAINT)
        c.drawRightString(PAGE_W - MARGIN, y - 6, set_label)

    c.setStrokeColor(LINE_STRONG)
    c.setLineWidth(1)
    c.line(MARGIN, y - 52, PAGE_W - MARGIN, y - 52)

    return y - 100  # content start y


def page_nav(c, s, idx, total):
    """Prev/next links chaining the reusable copies of a template together."""
    if total <= 1:
        return
    y = MARGIN + 14

    prev_dest = s["div_key"] if idx == 1 else tmpl_key(s, idx - 1)
    prev_label = "← 섹션으로  Back to Section" if idx == 1 else "← 이전  Previous"
    c.setFont("Gothic", 13)
    c.setFillColor(INK_SOFT)
    c.drawString(MARGIN, y, prev_label)
    pw = pdfmetrics.stringWidth(prev_label, "Gothic", 13)
    link(c, MARGIN - 10, y - 8, MARGIN + pw + 10, y + 18, prev_dest)

    if idx < total:
        next_label = "다음  Next →"
        c.setFont("Gothic", 13)
        c.setFillColor(INK_SOFT)
        nw = pdfmetrics.stringWidth(next_label, "Gothic", 13)
        c.drawString(PAGE_W - MARGIN - nw, y, next_label)
        link(c, PAGE_W - MARGIN - nw - 10, y - 8, PAGE_W - MARGIN + 10, y + 18, tmpl_key(s, idx + 1))


# ---- Template 1: Vocabulary — word list -------------------------------

def draw_tmpl_vocab(c, s, idx, total):
    top = template_header(c, s, idx, total)
    headers = ["No.", "한국어  Korean", "발음  Pronunciation", "뜻  Meaning", "✓"]
    col_w = [70, 430, 380, 430, 100]
    x = MARGIN
    header_h = 46
    n_rows = 11
    n_ex_lines = 3
    example_block_h = 24 + 34 + n_ex_lines * 50
    row_h = (top - TEMPLATE_BOTTOM - header_h - example_block_h) / n_rows

    rounded_rect(c, MARGIN, top - header_h, CONTENT_W, header_h, 8, fill=tint(s["accent"], 0.88))
    cx = x
    c.setFont("GothicBold", 14.5)
    for h, w in zip(headers, col_w):
        c.setFillColor(INK)
        c.drawString(cx + 16, top - header_h + 15, h)
        cx += w

    y = top - header_h
    for r in range(n_rows):
        y2 = y - row_h
        hline(c, MARGIN, MARGIN + CONTENT_W, y2, color=LINE)
        cx = x
        for w in col_w[:-1]:
            cx += w
            c.setStrokeColor(LINE)
            c.setLineWidth(0.8)
            c.line(cx, y, cx, y2)
        # checkbox in last column
        cbx = x + sum(col_w[:-1]) + col_w[-1] / 2
        open_circle(c, cbx, (y + y2) / 2, 11, INK_FAINT, lw=1.3)
        y = y2

    bottom = y - 40
    small_caps_label(c, "예문  Example Sentence", MARGIN, bottom, color=INK_FAINT, size=13, char_space=2)
    ruled_lines(c, MARGIN, bottom - 34, CONTENT_W, n_ex_lines, 50, color=LINE)

    page_nav(c, s, idx, total)
    footer_mark(c, accent=s["accent_c"])
    c.showPage()


# ---- Template 2: Grammar note ------------------------------------------

def draw_tmpl_grammar(c, s, idx, total):
    top = template_header(c, s, idx, total)
    y = top

    small_caps_label(c, "문형  Pattern", MARGIN, y, color=INK_FAINT, size=13, char_space=2)
    box_h = 110
    rounded_rect(c, MARGIN, y - 22 - box_h, CONTENT_W, box_h, 12,
                 fill=tint(s["accent"], 0.93), stroke=tint(s["accent"], 0.55), lw=1)
    y = y - 22 - box_h - 46

    small_caps_label(c, "의미  Meaning", MARGIN, y, color=INK_FAINT, size=13, char_space=2)
    y = ruled_lines(c, MARGIN, y - 30, CONTENT_W, 1, 50) - 20

    small_caps_label(c, "설명  Notes", MARGIN, y, color=INK_FAINT, size=13, char_space=2)
    y = ruled_lines(c, MARGIN, y - 30, CONTENT_W, 3, 50) - 20

    small_caps_label(c, "예문  Examples", MARGIN, y, color=INK_FAINT, size=13, char_space=2)
    y -= 30
    for i in range(3):
        num = f"{i + 1}."
        c.setFont("GothicBold", 15)
        c.setFillColor(s["accent_c"])
        c.drawString(MARGIN, y, num)
        hline(c, MARGIN + 34, MARGIN + CONTENT_W, y - 4, color=LINE)
        y -= 40
        hline(c, MARGIN + 34, MARGIN + CONTENT_W, y - 4, color=LINE, lw=0.8)
        y -= 46

    small_caps_label(c, "연습  Practice", MARGIN, y, color=INK_FAINT, size=13, char_space=2)
    gap = 50
    n_lines = max(3, int((y - 30 - TEMPLATE_BOTTOM) / gap))
    ruled_lines(c, MARGIN, y - 30, CONTENT_W, n_lines, gap)

    page_nav(c, s, idx, total)
    footer_mark(c, accent=s["accent_c"])
    c.showPage()


# ---- Template 3: Alphabet & Writing — practice grid --------------------

def draw_tmpl_alphabet(c, s, idx, total):
    top = template_header(c, s, idx, total)
    small_caps_label(c, "따라 쓰기  Trace & Practice", MARGIN, top, color=INK_FAINT, size=13, char_space=2)

    grid_top = top - 30
    cols, rows = 5, 6
    gutter = 18
    box_w = (CONTENT_W - gutter * (cols - 1)) / cols
    box_h = box_w

    total_h = rows * box_h + (rows - 1) * gutter
    bottom_limit = TEMPLATE_BOTTOM
    if grid_top - total_h < bottom_limit:
        box_h = (grid_top - bottom_limit - (rows - 1) * gutter) / rows
        total_h = rows * box_h + (rows - 1) * gutter

    for r in range(rows):
        for col in range(cols):
            x = MARGIN + col * (box_w + gutter)
            y = grid_top - total_h + r * (box_h + gutter)
            c.setStrokeColor(LINE_STRONG)
            c.setLineWidth(1)
            c.roundRect(x, y, box_w, box_h, 8, stroke=1, fill=0)
            c.saveState()
            c.setStrokeColor(LINE)
            c.setLineWidth(0.6)
            c.setDash([2, 4], 0)
            c.line(x, y + box_h / 2, x + box_w, y + box_h / 2)
            c.line(x + box_w / 2, y, x + box_w / 2, y + box_h)
            c.restoreState()

    page_nav(c, s, idx, total)
    footer_mark(c, accent=s["accent_c"])
    c.showPage()


# ---- Template 4: Four Skills — practice log -----------------------------

def draw_tmpl_skills(c, s, idx, total):
    top = template_header(c, s, idx, total)
    y = top

    small_caps_label(c, "오늘의 주제  Today's Focus", MARGIN, y, color=INK_FAINT, size=13, char_space=2)
    y = ruled_lines(c, MARGIN, y - 30, CONTENT_W, 1, 50) - 30

    quads = [
        ("듣기", "Listening"),
        ("말하기", "Speaking"),
        ("읽기", "Reading"),
        ("쓰기", "Writing"),
    ]
    gutter = 40
    q_w = (CONTENT_W - gutter) / 2
    grid_top = y
    q_h = (grid_top - TEMPLATE_BOTTOM - gutter) / 2

    for i, (kr, en) in enumerate(quads):
        row, col = i // 2, i % 2
        x = MARGIN + col * (q_w + gutter)
        qtop = grid_top - row * (q_h + gutter)
        qbottom = qtop - q_h

        rounded_rect(c, x, qbottom, q_w, q_h, 14,
                     fill=tint(s["accent"], 0.95), stroke=tint(s["accent"], 0.5), lw=1)
        pad = 28
        c.setFont("GothicBold", 21)
        c.setFillColor(INK)
        c.drawString(x + pad, qtop - 42, kr)
        small_caps_label(c, en, x + pad, qtop - 64, color=s["accent_c"], size=12.5, char_space=2, bold=True)

        # confidence dots
        dy = qtop - 92
        c.setFont("Gothic", 11.5)
        c.setFillColor(INK_FAINT)
        c.drawString(x + pad, dy, "자신감")
        for d in range(5):
            open_circle(c, x + pad + 60 + d * 26, dy + 4, 7, s["accent_c"])

        line_gap = 46
        n_lines = max(3, int((q_h - 130) / line_gap))
        ruled_lines(c, x + pad, qtop - 130, q_w - 2 * pad, n_lines, line_gap, color=LINE)

    page_nav(c, s, idx, total)
    footer_mark(c, accent=s["accent_c"])
    c.showPage()


# ---- Template 5: Sentence Building — construction blocks ---------------

def draw_tmpl_sentence(c, s, idx, total):
    top = template_header(c, s, idx, total)
    y = top

    slot_labels = [("주어", "Subject"), ("목적어", "Object"), ("동사", "Verb")]
    n_blocks = 4
    per_block = (top - TEMPLATE_BOTTOM) / n_blocks
    slot_h = 58

    for b in range(n_blocks):
        block_top = y
        slot_w = (CONTENT_W - 2 * 20) / 3
        cx = MARGIN
        for kr, en in slot_labels:
            rounded_rect(c, cx, y - slot_h, slot_w, slot_h, 8,
                         fill=tint(s["accent"], 0.93), stroke=tint(s["accent"], 0.5), lw=1)
            small_caps_label(c, f"{kr} {en}", cx + 14, y - slot_h + 16, color=INK_SOFT, size=11, char_space=1.2)
            cx += slot_w + 20

        # sentence lines fill whatever room this block has, instead of leaving dead space
        tail_h = 30 + 42 + 24  # gap-to-translation + translation row + gap-to-next-block
        sentence_room = per_block - slot_h - tail_h
        line_gap = 44
        n_sentence_lines = max(2, int(sentence_room / line_gap))

        y2 = y - slot_h - 30
        c.setFont("Gothic", 12.5)
        c.setFillColor(INK_FAINT)
        c.drawString(MARGIN, y2, "문장")
        for i in range(n_sentence_lines):
            hline(c, MARGIN + 54, MARGIN + CONTENT_W, y2 - 6 - i * line_gap, color=LINE)

        y3 = y2 - n_sentence_lines * line_gap - 12
        c.setFont("Gothic", 12.5)
        c.setFillColor(INK_FAINT)
        c.drawString(MARGIN, y3, "번역")
        c.saveState()
        c.setStrokeColor(LINE)
        c.setLineWidth(0.8)
        c.setDash([3, 3], 0)
        c.line(MARGIN + 54, y3 - 6, MARGIN + CONTENT_W, y3 - 6)
        c.restoreState()

        y = block_top - per_block
        if b < n_blocks - 1:
            hline(c, MARGIN, MARGIN + CONTENT_W, y + 24, color=LINE, lw=0.75)

    page_nav(c, s, idx, total)
    footer_mark(c, accent=s["accent_c"])
    c.showPage()


# ---- Template 6: Planner & Trackers — weekly tracker --------------------

def draw_tmpl_planner(c, s, idx, total):
    top = template_header(c, s, idx, total)
    y = top

    days = ["월", "화", "수", "목", "금", "토", "일"]
    rowlabels = ["단어\nVocab", "문법\nGrammar", "듣기·말하기\nListen/Speak", "읽기·쓰기\nRead/Write", "복습\nReview"]

    label_w = 260
    day_w = (CONTENT_W - label_w) / 7
    header_h = 44
    reserved_below = 46 + 30 + 3 * 48 + 24 + 34  # goals block + streak row
    row_h = (top - TEMPLATE_BOTTOM - header_h - reserved_below) / len(rowlabels)

    rounded_rect(c, MARGIN, y - header_h, CONTENT_W, header_h, 8, fill=tint(s["accent"], 0.88))
    c.setFont("GothicBold", 13)
    c.setFillColor(INK)
    c.drawString(MARGIN + 16, y - header_h + 15, "학습 항목  Category")
    for i, d in enumerate(days):
        dx = MARGIN + label_w + i * day_w
        centered(c, d, "GothicBold", 15, INK, dx + day_w / 2, y - header_h + 15)

    ry = y - header_h
    for label in rowlabels:
        ry2 = ry - row_h
        hline(c, MARGIN, MARGIN + CONTENT_W, ry2, color=LINE)
        kr, en = label.split("\n")
        c.setFont("Gothic", 14.5)
        c.setFillColor(INK)
        c.drawString(MARGIN + 16, ry - 26, kr)
        c.setFont("Gothic", 10.5)
        c.setFillColor(INK_FAINT)
        c.drawString(MARGIN + 16, ry - 44, en)
        for i in range(7):
            dx = MARGIN + label_w + i * day_w
            c.setStrokeColor(LINE)
            c.setLineWidth(0.8)
            c.line(dx, ry, dx, ry2)
            open_circle(c, dx + day_w / 2, (ry + ry2) / 2, 10, INK_FAINT, lw=1.2)
        ry = ry2
    c.setStrokeColor(LINE_STRONG)
    c.setLineWidth(1)
    c.line(MARGIN, ry, MARGIN, y)
    c.line(MARGIN + CONTENT_W, ry, MARGIN + CONTENT_W, y)
    c.line(MARGIN + label_w, y, MARGIN + label_w, ry)

    y = ry - 46
    small_caps_label(c, "이번 주 목표  This Week's Goals", MARGIN, y, color=INK_FAINT, size=13, char_space=2)
    y = ruled_lines(c, MARGIN, y - 30, CONTENT_W, 3, 48) - 24

    small_caps_label(c, "연속 학습  Study Streak", MARGIN, y, color=INK_FAINT, size=13, char_space=2)
    y -= 34
    n_dots = 30
    gap = CONTENT_W / n_dots
    for i in range(n_dots):
        cx = MARGIN + gap * i + gap / 2
        open_circle(c, cx, y, 8, s["accent_c"], lw=1.3)

    page_nav(c, s, idx, total)
    footer_mark(c, accent=s["accent_c"])
    c.showPage()


TEMPLATE_FUNCS = {
    "vocab": draw_tmpl_vocab,
    "grammar": draw_tmpl_grammar,
    "alphabet": draw_tmpl_alphabet,
    "skills": draw_tmpl_skills,
    "sentence": draw_tmpl_sentence,
    "planner": draw_tmpl_planner,
}


# ----------------------------------------------------------------------
# Build
# ----------------------------------------------------------------------

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    c = canvas.Canvas(OUT_PATH, pagesize=(PAGE_W, PAGE_H))
    c.setTitle("Korean Study Planner")
    c.setAuthor("Korean Study Planner")
    c.setSubject("Undated Korean-learning digital planner for GoodNotes")

    draw_home(c)
    for s in SECTIONS:
        draw_divider(c, s)
        for idx in range(1, N_COPIES + 1):
            TEMPLATE_FUNCS[s["key"]](c, s, idx, N_COPIES)

    c.save()
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
