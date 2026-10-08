"""Compact, printer-friendly one-page renderer for Cypher 2nd edition characters."""

import re
from io import BytesIO
from typing import List
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor, black
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Flowable,
    Frame,
    KeepTogether,
    NextPageTemplate,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from src.json_loader import CharacterData

MAROON = HexColor("#7B2A2A")
GREY = HexColor("#777777")
PAGE_W, PAGE_H = landscape(letter)
MARGIN = 0.3 * inch
GUTTER = 0.15 * inch
BAND_H = 1.15 * inch
BAND_GAP = 9
COLS = 3
LEFT_W = 3.0 * inch
WOUND_W = 2.45 * inch
# Largest size that keeps the sheet on one page wins; 6.5 is the legibility floor.
FONT_SIZES = (11, 10.5, 10, 9.5, 9, 8.5, 8, 7.5, 7, 6.5)


class WritingLines(Flowable):
    """Block of dotted blank lines drawn as one unit so it is never split across columns."""

    def __init__(self, count: int, pitch: float):
        super().__init__()
        self.count = count
        self.pitch = pitch

    def wrap(self, avail_w, avail_h):
        self.width = avail_w
        self.height = self.count * self.pitch
        return avail_w, self.height

    def draw(self):
        self.canv.setStrokeColor(GREY)
        self.canv.setLineWidth(0.4)
        self.canv.setDash(1, 2)
        for i in range(self.count):
            y = self.height - (i + 1) * self.pitch
            self.canv.line(0, y, self.width, y)


_BOLD_RE = re.compile(r"(?<![\w*])\*\*(?=\S)(.+?)(?<=\S)\*\*(?![\w*])")
_ITALIC_RE = re.compile(r"(?<![\w_])__(?=\S)(.+?)(?<=\S)__(?![\w_])")


def rich_text(text: str) -> str:
    """Escape text for ReportLab, then turn __italic__ and **bold** markers into tags.

    Unmatched markers are left as literal text.
    """
    html = escape(text)
    html = _BOLD_RE.sub(r"<b>\1</b>", html)
    return _ITALIC_RE.sub(r"<i>\1</i>", html)


def _fit(text: str, font: str, size: float, width: float, floor: float = 6) -> float:
    while size > floor and stringWidth(text, font, size) > width:
        size -= 0.5
    return size


def _ellipsize(text: str, font: str, size: float, width: float) -> str:
    if stringWidth(text, font, size) <= width:
        return text
    while text and stringWidth(text + "...", font, size) > width:
        text = text[:-1]
    return text.rstrip() + "..."


class CompactSheetPDF:
    def __init__(self, data: CharacterData, output_path: str):
        self.data = data
        self.output_path = output_path
        self.font_size = FONT_SIZES[-1]

    def generate(self) -> None:
        size = FONT_SIZES[-1]
        for candidate in FONT_SIZES:
            if self._build(BytesIO(), candidate) == 1:
                size = candidate
                break
        self.font_size = size
        self._build(self.output_path, size)

    # ---- document -------------------------------------------------------
    def _build(self, target, size: float) -> int:
        doc = BaseDocTemplate(
            target,
            pagesize=(PAGE_W, PAGE_H),
            leftMargin=MARGIN,
            rightMargin=MARGIN,
            topMargin=MARGIN,
            bottomMargin=MARGIN,
            title=self.data.name or "Cypher Character",
        )
        col_w = (PAGE_W - 2 * MARGIN - (COLS - 1) * GUTTER) / COLS

        def frames(height: float, prefix: str) -> List[Frame]:
            return [
                Frame(
                    MARGIN + i * (col_w + GUTTER), MARGIN, col_w, height,
                    leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
                    id=f"{prefix}{i}",
                )
                for i in range(COLS)
            ]

        first_h = PAGE_H - 2 * MARGIN - BAND_H - BAND_GAP
        doc.addPageTemplates([
            PageTemplate("first", frames=frames(first_h, "f"), onPage=self._draw_header),
            PageTemplate("later", frames=frames(PAGE_H - 2 * MARGIN, "l")),
        ])
        doc.build([NextPageTemplate("later")] + self._story(size, col_w))
        return doc.page

    # ---- flowing content ------------------------------------------------
    def _story(self, size: float, col_w: float) -> list:
        d = self.data
        body = ParagraphStyle("body", fontName="Helvetica", fontSize=size,
                              leading=size * 1.15, spaceAfter=size * 0.3)
        head = ParagraphStyle("head", fontName="Helvetica-Bold", fontSize=size + 0.5,
                              leading=size + 2, textColor=MAROON)
        story: list = []

        def block(title: str, items: list, extra: str = "") -> None:
            if not items:
                return
            title_html = escape(title.upper())
            if extra:
                title_html += f' <font size="{size - 1}" color="#777777">{escape(extra)}</font>'
            header = Table([[Paragraph(title_html, head)]], colWidths=[col_w])
            header.setStyle(TableStyle([
                ("LINEBELOW", (0, 0), (-1, -1), 0.75, MAROON),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ]))
            story.append(Spacer(1, size * 0.5))
            if isinstance(items[0], Paragraph):
                # Header plus roughly two lines of body must fit; the first paragraph itself may split.
                story.append(CondPageBreak(size + 6 + 2 * body.leading))
                story.extend([header, Spacer(1, 2), items[0]])
            else:
                story.append(KeepTogether([header, Spacer(1, 2), items[0]]))
            story.extend(items[1:])

        def lines(n: int) -> list:
            return [WritingLines(n, size * 1.6)] if n else []

        def paragraphs(text: str) -> list:
            return [Paragraph(escape(ln), body) for ln in text.splitlines() if ln.strip()]

        def para(html: str) -> Paragraph:
            return Paragraph(html, body)

        skills = []
        for s in d.skills:
            mark = f'<font color="#7B2A2A"><b>[{s.level}]</b></font> ' if s.level else ""
            asset = f" <i>(+{s.asset} asset)</i>" if s.asset else ""
            skills.append(para(f"{mark}<b>{escape(s.name)}</b>{asset}"))
        block("Skills", skills, "T trained  S specialized  E expert  I inability")

        weapons = []
        for w in d.weapons:
            meta = [f"Damage {w.damage}"]
            if w.distance:
                meta.append(w.distance)
            if w.mod:
                meta.append(f"{w.mod:+d} to attack")
            desc = f" {rich_text(w.description)}" if w.description else ""
            weapons.append(para(f"<b>{escape(w.name)}</b> <i>({escape(', '.join(meta))})</i>{desc}"))
        block("Attacks", weapons)

        block("Armor & Modifiers", paragraphs(d.armor))

        abilities = []
        for a in d.abilities:
            meta = []
            if a.cost and a.cost != "0":
                meta.append(f"{a.cost} {a.pool}".strip())
            if a.activation:
                meta.append(a.activation)
            meta_html = f" <i>({escape('; '.join(meta))})</i>" if meta else ""
            abilities.append(para(f"<b>{escape(a.name)}</b>{meta_html} {rich_text(a.text)}"))
        block("Special Abilities", abilities)

        cyphers = [
            para(f"<b>{escape(c.name)}</b> <i>(Level {c.level}, {escape(c.kind)})</i> {rich_text(c.text)}")
            for c in d.cyphers
        ]
        spare = min(3, max(0, d.cypher_limit - len(d.cyphers)))
        if cyphers or spare:
            block("Cyphers", cyphers + lines(spare),
                  f"{len(d.cyphers)} / {d.cypher_limit}" if d.cypher_limit else "")

        equipment = ", ".join(escape(e) for e in d.equipment)
        if d.money:
            equipment += f"{', ' if equipment else ''}Currency: {d.money}"
        block("Equipment", [para(equipment)] if equipment else [])

        block("Background", paragraphs(d.background))
        notes = paragraphs(d.notes)
        block("Notes", notes + lines(3))
        return story

    # ---- header band (canvas) -------------------------------------------
    def _draw_header(self, c, doc) -> None:
        d = self.data
        top = PAGE_H - MARGIN
        bottom = top - BAND_H
        usable = PAGE_W - 2 * MARGIN
        left_w, wound_w, gap, pool_gap = LEFT_W, WOUND_W, 0.15 * inch, 0.08 * inch
        pool_w = (usable - left_w - wound_w - 2 * gap - 2 * pool_gap) / 3
        c.saveState()
        c.setLineWidth(0.8)

        # Identity
        name_size = _fit(d.name, "Helvetica-Bold", 16, left_w, floor=9)
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", name_size)
        c.drawString(MARGIN, top - 16, _ellipsize(d.name, "Helvetica-Bold", name_size, left_w))
        id_size = _fit(d.identity, "Helvetica", 8.5, left_w, floor=7)
        c.setFont("Helvetica", id_size)
        if stringWidth(d.identity, "Helvetica", id_size) <= left_w:
            c.drawString(MARGIN, top - 29, d.identity)
        else:
            # Two tight lines fit between the name and the Tier row; anything longer is ellipsized.
            rows = simpleSplit(d.identity, "Helvetica", id_size, left_w)
            if len(rows) > 2:
                rows = [rows[0], " ".join(rows[1:])]
            rows[-1] = _ellipsize(rows[-1], "Helvetica", id_size, left_w)
            for i, row in enumerate(rows):
                c.drawString(MARGIN, top - 27.5 - i * (id_size + 0.5), row)

        # Tier / Effort / XP
        x, y = MARGIN, top - 56
        for label, value in (("TIER", d.tier), ("EFFORT", d.effort), ("XP", d.xp or "")):
            c.setFont("Helvetica-Bold", 7)
            c.setFillColor(MAROON)
            c.drawString(x, y + 5, label)
            x += stringWidth(label, "Helvetica-Bold", 7) + 3
            value_text = str(value)
            value_size = _fit(value_text, "Helvetica-Bold", 11, 20)
            box_w = max(24, stringWidth(value_text, "Helvetica-Bold", value_size) + 4)
            c.setStrokeColor(MAROON)
            c.rect(x, y, box_w, 17)
            c.setFillColor(black)
            c.setFont("Helvetica-Bold", value_size)
            c.drawCentredString(x + box_w / 2, y + 4.5 + (11 - value_size) / 4, value_text)
            x += box_w + 10

        # Recovery
        x, y = MARGIN, top - 78
        bonus = d.tier + d.recovery_bonus
        label = f"RECOVERY 1d6+{bonus}"
        c.setFont("Helvetica-Bold", 7)
        c.setFillColor(MAROON)
        c.drawString(x, y, label)
        x += stringWidth(label, "Helvetica-Bold", 7) + 8
        for text in ("1 act", "10 min", "1 hr", "10 hr"):
            c.setStrokeColor(MAROON)
            c.rect(x, y - 1, 7, 7)
            c.setFillColor(GREY)
            c.setFont("Helvetica", 6)
            c.drawString(x + 9, y, text)
            x += 9 + stringWidth(text, "Helvetica", 6) + 6

        # Pools
        px = MARGIN + left_w + gap
        for i, p in enumerate(d.pools):
            bx = px + i * (pool_w + pool_gap)
            c.setStrokeColor(MAROON)
            c.setLineWidth(0.8)
            c.roundRect(bx, bottom, pool_w, BAND_H, 3)
            c.setFillColor(MAROON)
            c.setFont("Helvetica-Bold", 8)
            c.drawCentredString(bx + pool_w / 2, top - 10, p.name.upper())
            if p.defense:
                c.setFillColor(GREY)
                c.setFont("Helvetica", 5.5)
                c.drawCentredString(bx + pool_w / 2, top - 17, f"Defense: {p.defense.title()}")
            c.setFillColor(black)
            c.setFont("Helvetica-Bold", 20)
            c.drawCentredString(bx + pool_w * 0.28, top - 42, str(p.pool))
            c.setFont("Helvetica-Bold", 14)
            c.drawCentredString(bx + pool_w * 0.72, top - 40, str(p.edge))
            c.setFillColor(GREY)
            c.setFont("Helvetica", 5.5)
            c.drawCentredString(bx + pool_w * 0.28, top - 50, "POOL")
            c.drawCentredString(bx + pool_w * 0.72, top - 50, "EDGE")
            c.setStrokeColor(GREY)
            c.setLineWidth(0.4)
            c.setDash(1, 2)
            c.line(bx + pool_w / 2, top - 24, bx + pool_w / 2, top - 52)
            c.setDash()
            c.setLineWidth(0.6)
            c.rect(bx + 4, bottom + 4, pool_w - 8, 18)
            c.setFont("Helvetica", 5)
            c.drawString(bx + 7, bottom + 6, "CURRENT")

        # Wounds
        wx = MARGIN + usable - wound_w
        c.setFillColor(MAROON)
        c.setFont("Helvetica-Bold", 7)
        c.drawString(wx, top - 9, "WOUNDS")
        for row, key in enumerate(("minor", "moderate", "major")):
            ry = top - 28 - row * 20
            c.setFillColor(black)
            c.setFont("Helvetica-Bold", 7)
            c.drawString(wx, ry + 2, key.upper())
            c.setStrokeColor(MAROON)
            c.setLineWidth(0.8)
            count = d.wounds[key]
            pitch = min(13, (wound_w - 48) / count) if count else 13
            box = min(10, pitch * 10 / 13)
            for n in range(count):
                c.rect(wx + 48 + n * pitch, ry, box, box)

        c.setStrokeColor(MAROON)
        c.setLineWidth(1)
        c.line(MARGIN, bottom - 3, PAGE_W - MARGIN, bottom - 3)
        c.restoreState()
