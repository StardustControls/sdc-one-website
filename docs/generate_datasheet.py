#!/usr/bin/env python3
"""Generate SDC ONE datasheet PDF (Rev A)."""

from pathlib import Path
import io

from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, Color, white, black
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    HRFlowable,
    KeepTogether,
    Flowable,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "SDC-ONE-Datasheet.pdf"
IMG = ROOT / "images" / "SDC-ONE-15.png"
BOARD_IMG = ROOT / "images" / "SDC-ONE-14.png"
if not IMG.exists():
    IMG = ROOT / "images" / "originals" / "SDC-ONE-15.png"
if not BOARD_IMG.exists():
    BOARD_IMG = ROOT / "images" / "originals" / "SDC-ONE-14.png"

INK = HexColor("#1a1a1a")
MUTED = HexColor("#5a5650")
BRASS = HexColor("#9a7b4a")
LINE = HexColor("#d8d4cc")
PANEL = HexColor("#f4f2ed")
HEADER_BG = HexColor("#12151a")
DIM = HexColor("#2a6f8a")
BOARD_FILL = HexColor("#2a2e32")
HOLE_FILL = HexColor("#f4f2ed")

# Mechanical (mm)
BOARD_W = 55.0
BOARD_H = 42.0
BOARD_T = 12.0
HOLE_D = 3.2
# NEMA 17 bolt pattern (center-to-center), centered on board
HOLE_PITCH = 31.0


def product_image(path, max_w, max_h, bg=(244, 242, 237, 255)):
    if not path.exists():
        return None
    im = PILImage.open(path).convert("RGBA")
    base = PILImage.new("RGBA", im.size, bg)
    composed = PILImage.alpha_composite(base, im).convert("RGB")
    composed.thumbnail((1100, 900), PILImage.LANCZOS)
    tmp = path.parent / f"_tmp_{path.stem}.jpg"
    # write next to docs for reportlab path
    tmp = OUT.parent / f"_tmp_{path.stem}.jpg"
    composed.save(tmp, format="JPEG", quality=90)
    iw, ih = composed.size
    scale = min(max_w / iw, max_h / ih)
    return Image(str(tmp), width=iw * scale, height=ih * scale), tmp


class BoardTopView(Flowable):
    """Dimensioned top-view board drawing."""

    def __init__(self, width=170 * mm, height=95 * mm):
        super().__init__()
        self.width = width
        self.height = height

    def wrap(self, availWidth, availHeight):
        return self.width, self.height

    def draw(self):
        c = self.canv
        # Drawing area margins for dimension lines
        left = 22 * mm
        bottom = 20 * mm
        draw_w = 110 * mm
        scale = draw_w / BOARD_W
        draw_h = BOARD_H * scale
        x0 = left
        y0 = bottom + 8 * mm

        # Title
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(0, self.height - 4 * mm, "Figure 1 — Board outline (top view)")

        # Board body
        c.setFillColor(BOARD_FILL)
        c.setStrokeColor(INK)
        c.setLineWidth(1.1)
        c.roundRect(x0, y0, draw_w, draw_h, 2.2 * mm, fill=1, stroke=1)

        # Mounting holes (NEMA 17 pattern, centered)
        cx = x0 + draw_w / 2
        cy = y0 + draw_h / 2
        pitch = HOLE_PITCH * scale
        r = (HOLE_D / 2) * scale
        centers = [
            (cx - pitch / 2, cy + pitch / 2),
            (cx + pitch / 2, cy + pitch / 2),
            (cx - pitch / 2, cy - pitch / 2),
            (cx + pitch / 2, cy - pitch / 2),
        ]
        c.setFillColor(HOLE_FILL)
        c.setStrokeColor(BRASS)
        c.setLineWidth(0.8)
        for hx, hy in centers:
            c.circle(hx, hy, r, fill=1, stroke=1)

        # Crosshair on one hole + diameter callout
        hx, hy = centers[1]
        c.setStrokeColor(DIM)
        c.setLineWidth(0.5)
        c.line(hx - r - 2 * mm, hy, hx + r + 2 * mm, hy)
        c.line(hx, hy - r - 2 * mm, hx, hy + r + 2 * mm)

        # Diameter leader
        c.setStrokeColor(DIM)
        c.setFillColor(DIM)
        c.setLineWidth(0.7)
        c.line(hx + r, hy, hx + 14 * mm, hy + 10 * mm)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(hx + 14.5 * mm, hy + 9.5 * mm, f"Ø {HOLE_D:.1f}")

        # Overall width dimension (below)
        self._dim_h(c, x0, y0 - 7 * mm, x0 + draw_w, y0 - 7 * mm, f"{BOARD_W:.0f}")
        # Overall height dimension (left)
        self._dim_v(c, x0 - 8 * mm, y0, x0 - 8 * mm, y0 + draw_h, f"{BOARD_H:.0f}")

        # Hole pitch dimensions
        lx = centers[2][0]
        rx = centers[3][0]
        by = centers[2][1]
        ty = centers[0][1]
        self._dim_h(c, lx, y0 + draw_h + 6 * mm, rx, y0 + draw_h + 6 * mm, f"{HOLE_PITCH:.0f}")
        self._dim_v(c, x0 + draw_w + 8 * mm, by, x0 + draw_w + 8 * mm, ty, f"{HOLE_PITCH:.0f}")

        # Notes
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 7.5)
        notes = [
            "Units: millimetres",
            f"Mounting holes: 4× Ø {HOLE_D:.1f} mm",
            f"Hole pattern: {HOLE_PITCH:.0f} × {HOLE_PITCH:.0f} mm (NEMA 17 pitch, centered)",
            "Compatible with NEMA 17 / 23 rear-face mounting",
        ]
        ny = 2 * mm
        for line in notes:
            c.drawString(0, ny, line)
            ny += 3.2 * mm

        # Legend box on right
        lx0 = x0 + draw_w + 28 * mm
        c.setFillColor(PANEL)
        c.setStrokeColor(LINE)
        c.rect(lx0, y0 + 8 * mm, 38 * mm, 28 * mm, fill=1, stroke=1)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(lx0 + 2 * mm, y0 + 30 * mm, "Key dims")
        c.setFont("Helvetica", 7.5)
        c.setFillColor(MUTED)
        rows = [
            f"L = {BOARD_W:.0f} mm",
            f"W = {BOARD_H:.0f} mm",
            f"T = {BOARD_T:.0f} mm",
            f"Ø = {HOLE_D:.1f} mm",
            f"P = {HOLE_PITCH:.0f} mm",
        ]
        yy = y0 + 24 * mm
        for row in rows:
            c.drawString(lx0 + 2 * mm, yy, row)
            yy -= 3.5 * mm

    def _dim_h(self, c, x1, y, x2, y2, label):
        c.setStrokeColor(DIM)
        c.setFillColor(DIM)
        c.setLineWidth(0.6)
        # extension ticks
        c.line(x1, y - 1.5 * mm, x1, y + 1.5 * mm)
        c.line(x2, y - 1.5 * mm, x2, y + 1.5 * mm)
        c.line(x1, y, x2, y)
        # arrows
        arr = 1.6 * mm
        c.line(x1, y, x1 + arr, y + arr * 0.45)
        c.line(x1, y, x1 + arr, y - arr * 0.45)
        c.line(x2, y, x2 - arr, y + arr * 0.45)
        c.line(x2, y, x2 - arr, y - arr * 0.45)
        c.setFont("Helvetica-Bold", 8)
        c.drawCentredString((x1 + x2) / 2, y + 1.8 * mm, label)

    def _dim_v(self, c, x, y1, x2, y2, label):
        c.setStrokeColor(DIM)
        c.setFillColor(DIM)
        c.setLineWidth(0.6)
        c.line(x - 1.5 * mm, y1, x + 1.5 * mm, y1)
        c.line(x - 1.5 * mm, y2, x + 1.5 * mm, y2)
        c.line(x, y1, x, y2)
        arr = 1.6 * mm
        c.line(x, y1, x + arr * 0.45, y1 + arr)
        c.line(x, y1, x - arr * 0.45, y1 + arr)
        c.line(x, y2, x + arr * 0.45, y2 - arr)
        c.line(x, y2, x - arr * 0.45, y2 - arr)
        c.saveState()
        c.translate(x - 2.2 * mm, (y1 + y2) / 2)
        c.rotate(90)
        c.setFont("Helvetica-Bold", 8)
        c.drawCentredString(0, 0, label)
        c.restoreState()


class BoardSideView(Flowable):
    """Dimensioned side-view (thickness)."""

    def __init__(self, width=170 * mm, height=48 * mm):
        super().__init__()
        self.width = width
        self.height = height

    def wrap(self, availWidth, availHeight):
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(0, self.height - 4 * mm, "Figure 2 — Board profile (side view)")

        left = 22 * mm
        y0 = 14 * mm
        draw_w = 110 * mm
        scale = draw_w / BOARD_W
        draw_h = BOARD_T * scale * 1.8  # exaggerate slightly for readability
        # keep proportional enough
        draw_h = max(BOARD_T * scale, 10 * mm)

        c.setFillColor(BOARD_FILL)
        c.setStrokeColor(INK)
        c.setLineWidth(1.1)
        c.rect(left, y0, draw_w, draw_h, fill=1, stroke=1)

        # Width dim
        self._dim_h(c, left, y0 - 6 * mm, left + draw_w, y0 - 6 * mm, f"{BOARD_W:.0f}")
        # Thickness dim
        self._dim_v(c, left + draw_w + 8 * mm, y0, left + draw_w + 8 * mm, y0 + draw_h, f"{BOARD_T:.0f}")

        c.setFillColor(MUTED)
        c.setFont("Helvetica", 7.5)
        c.drawString(0, 2 * mm, f"Overall envelope: {BOARD_W:.0f} × {BOARD_H:.0f} × {BOARD_T:.0f} mm  ·  Mass ≈ 28 g")

    def _dim_h(self, c, x1, y, x2, y2, label):
        c.setStrokeColor(DIM)
        c.setFillColor(DIM)
        c.setLineWidth(0.6)
        c.line(x1, y - 1.2 * mm, x1, y + 1.2 * mm)
        c.line(x2, y - 1.2 * mm, x2, y + 1.2 * mm)
        c.line(x1, y, x2, y)
        c.setFont("Helvetica-Bold", 8)
        c.drawCentredString((x1 + x2) / 2, y + 1.6 * mm, label)

    def _dim_v(self, c, x, y1, x2, y2, label):
        c.setStrokeColor(DIM)
        c.setFillColor(DIM)
        c.setLineWidth(0.6)
        c.line(x - 1.2 * mm, y1, x + 1.2 * mm, y1)
        c.line(x - 1.2 * mm, y2, x + 1.2 * mm, y2)
        c.line(x, y1, x, y2)
        c.saveState()
        c.translate(x - 2 * mm, (y1 + y2) / 2)
        c.rotate(90)
        c.setFont("Helvetica-Bold", 8)
        c.drawCentredString(0, 0, label)
        c.restoreState()


class ConnectorMap(Flowable):
    """Top-view connector callout diagram with placeholder labels."""

    def __init__(self, width=175 * mm, height=105 * mm):
        super().__init__()
        self.width = width
        self.height = height

    def wrap(self, availWidth, availHeight):
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(0, self.height - 4 * mm, "Figure 3 — Connector map (top view, placeholder)")

        # Board in center
        bw, bh = 70 * mm, 52 * mm
        bx = (self.width - bw) / 2
        by = 28 * mm
        c.setFillColor(BOARD_FILL)
        c.setStrokeColor(INK)
        c.setLineWidth(1.0)
        c.roundRect(bx, by, bw, bh, 2 * mm, fill=1, stroke=1)

        c.setFillColor(HexColor("#c8c4bc"))
        c.setFont("Helvetica-Bold", 8)
        c.drawCentredString(bx + bw / 2, by + bh / 2 - 1 * mm, "SDC ONE")

        # Connector blocks (cream-ish)
        conn = HexColor("#e8e0d0")
        c.setFillColor(conn)
        c.setStrokeColor(INK)
        c.setLineWidth(0.7)

        # Right edge: 4 small connectors
        rh = 7 * mm
        gap = 2.2 * mm
        total_h = 4 * rh + 3 * gap
        ry0 = by + (bh - total_h) / 2
        for i in range(4):
            c.roundRect(bx + bw - 1.5 * mm, ry0 + i * (rh + gap), 8 * mm, rh, 0.8 * mm, fill=1, stroke=1)

        # Top edge: 2 connectors
        c.roundRect(bx + 12 * mm, by + bh - 1.5 * mm, 14 * mm, 7 * mm, 0.8 * mm, fill=1, stroke=1)
        c.roundRect(bx + 30 * mm, by + bh - 1.5 * mm, 14 * mm, 7 * mm, 0.8 * mm, fill=1, stroke=1)

        # Bottom edge: 2 larger connectors
        c.roundRect(bx + 10 * mm, by - 5.5 * mm, 20 * mm, 8 * mm, 0.8 * mm, fill=1, stroke=1)
        c.roundRect(bx + 36 * mm, by - 5.5 * mm, 16 * mm, 8 * mm, 0.8 * mm, fill=1, stroke=1)

        # Left edge: header pins
        c.setFillColor(BRASS)
        for i in range(5):
            c.circle(bx - 2 * mm, by + 14 * mm + i * 5 * mm, 1.1 * mm, fill=1, stroke=0)

        # Callout helpers
        def callout(x1, y1, x2, y2, label, align="left"):
            c.setStrokeColor(DIM)
            c.setFillColor(DIM)
            c.setLineWidth(0.7)
            c.line(x1, y1, x2, y2)
            c.circle(x1, y1, 0.9 * mm, fill=1, stroke=0)
            c.setFont("Helvetica-Bold", 7.5)
            if align == "left":
                c.drawString(x2 + 1.5 * mm, y2 - 1 * mm, label)
            elif align == "right":
                c.drawRightString(x2 - 1.5 * mm, y2 - 1 * mm, label)
            else:
                c.drawCentredString(x2, y2 + 1.5 * mm, label)

        # Placeholder labels — replace later with real silkscreen / pinouts
        callout(bx + bw + 6 * mm, ry0 + 3.5 * (rh + gap) + rh / 2, bx + bw + 22 * mm, by + bh + 8 * mm, "J1 — Placeholder (I/O)", "left")
        callout(bx + bw + 6 * mm, ry0 + 2.5 * (rh + gap) + rh / 2, bx + bw + 22 * mm, by + bh - 2 * mm, "J2 — Placeholder (I/O)", "left")
        callout(bx + bw + 6 * mm, ry0 + 1.5 * (rh + gap) + rh / 2, bx + bw + 22 * mm, by + 18 * mm, "J3 — Placeholder (sense)", "left")
        callout(bx + bw + 6 * mm, ry0 + 0.5 * (rh + gap) + rh / 2, bx + bw + 22 * mm, by + 6 * mm, "J4 — Placeholder (aux)", "left")

        callout(bx + 19 * mm, by + bh + 5 * mm, bx + 8 * mm, by + bh + 16 * mm, "J5 — Placeholder", "left")
        callout(bx + 37 * mm, by + bh + 5 * mm, bx + 48 * mm, by + bh + 16 * mm, "J6 — Placeholder", "left")

        callout(bx + 20 * mm, by - 5 * mm, bx + 8 * mm, by - 16 * mm, "J7 — Placeholder (motor)", "left")
        callout(bx + 44 * mm, by - 5 * mm, bx + 58 * mm, by - 16 * mm, "J8 — Placeholder (pwr/CAN)", "left")

        callout(bx - 2 * mm, by + 24 * mm, bx - 18 * mm, by + 40 * mm, "P1 — Placeholder (debug)", "right")

        c.setFillColor(MUTED)
        c.setFont("Helvetica", 7.2)
        c.drawString(
            0,
            2 * mm,
            "Placeholder diagram — connector names, pinouts, and mating part numbers will be filled in later.",
        )


def header_footer(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(HEADER_BG)
    canvas.rect(0, h - 18 * mm, w, 18 * mm, fill=1, stroke=0)
    canvas.setFillColor(BRASS)
    canvas.setFont("Helvetica-Bold", 9)
    canvas.drawString(18 * mm, h - 11 * mm, "STARDUST CONTROLS")
    canvas.setFillColor(HexColor("#c8c4bc"))
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(w - 18 * mm, h - 11 * mm, "SDC ONE  ·  Datasheet  ·  Rev A")
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.4)
    canvas.line(18 * mm, 14 * mm, w - 18 * mm, 14 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(18 * mm, 8 * mm, "Confidential draft — for evaluation. Specs subject to change.")
    canvas.drawRightString(w - 18 * mm, 8 * mm, f"Page {doc.page}")
    canvas.restoreState()


def spec_table(styles, rows):
    data = [[Paragraph(k, styles["CellKey"]), Paragraph(v, styles["CellVal"])] for k, v in rows]
    t = Table(data, colWidths=[55 * mm, 120 * mm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PANEL),
                ("BOX", (0, 0), (-1, -1), 0.4, LINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, LINE),
                ("LEFTPADDING", (0, 0), (-1, -1), 3 * mm),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3 * mm),
                ("TOPPADDING", (0, 0), (-1, -1), 2.2 * mm),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2 * mm),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    return t


def main():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="DocTitle", fontName="Helvetica-Bold", fontSize=22, textColor=INK, spaceAfter=4 * mm, leading=26))
    styles.add(ParagraphStyle(name="DocSub", fontName="Helvetica", fontSize=10, textColor=MUTED, spaceAfter=6 * mm, leading=14))
    styles.add(ParagraphStyle(name="H2", fontName="Helvetica-Bold", fontSize=12, textColor=INK, spaceBefore=5 * mm, spaceAfter=3 * mm, leading=15))
    styles.add(ParagraphStyle(name="Body", fontName="Helvetica", fontSize=9.5, textColor=INK, leading=13, spaceAfter=2 * mm))
    styles.add(ParagraphStyle(name="Small", fontName="Helvetica", fontSize=8.5, textColor=MUTED, leading=11))
    styles.add(ParagraphStyle(name="CellKey", fontName="Helvetica", fontSize=8.5, textColor=MUTED, leading=11))
    styles.add(ParagraphStyle(name="CellVal", fontName="Helvetica-Bold", fontSize=8.5, textColor=INK, leading=11))
    styles.add(ParagraphStyle(name="FeatBullet", fontName="Helvetica", fontSize=9.5, textColor=INK, leading=13, leftIndent=2 * mm))

    doc = SimpleDocTemplate(
        str(OUT),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=26 * mm,
        bottomMargin=20 * mm,
        title="SDC ONE Datasheet — Stardust Controls",
        author="Stardust Controls",
    )

    temps = []
    story = []
    story.append(Paragraph("SDC ONE", styles["DocTitle"]))
    story.append(
        Paragraph(
            "Modular fully integrated stepper axis controller &amp; driver<br/>"
            "CAN-native · NEMA rear-mount · Onboard trajectory",
            styles["DocSub"],
        )
    )

    blurb = [
        Paragraph(
            "SDC ONE is a compact, fully integrated motor controller and driver board "
            "for a single axis. Mount it behind a NEMA stepper, connect power and CAN, "
            "and command motion from your host — trajectory, current control, and "
            "protection run on the board.",
            styles["Body"],
        ),
        Spacer(1, 2 * mm),
        Paragraph(
            "<b>Typical uses:</b> mobile robotics, linear stages, multi-axis automation cells, "
            "and distributed motion over a shared CAN backbone.",
            styles["Body"],
        ),
    ]
    hero_img, tmp = product_image(IMG, 70 * mm, 55 * mm)
    if tmp:
        temps.append(tmp)
    if hero_img:
        hero = Table([[blurb, hero_img]], colWidths=[105 * mm, 70 * mm])
    else:
        hero = Table([[blurb]], colWidths=[175 * mm])
    hero.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    story.append(hero)
    story.append(Spacer(1, 4 * mm))
    story.append(HRFlowable(width="100%", thickness=0.6, color=LINE, spaceAfter=2 * mm))

    story.append(Paragraph("1. Key specifications", styles["H2"]))
    story.append(Paragraph("Power", styles["Body"]))
    story.append(
        spec_table(
            styles,
            [
                ("Input voltage", "10 – 24 V DC"),
                ("Motor current (per phase)", "Up to 1.4 A"),
                ("Logic supply", "5 V (onboard)"),
                ("Quiescent current", "≈ 35 mA"),
                ("Thermal shutdown", "120 °C"),
            ],
        )
    )
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph("CAN interface", styles["Body"]))
    story.append(
        spec_table(
            styles,
            [
                ("Protocol", "CAN 2.0A / 2.0B"),
                ("Bit rate", "125 kbit/s – 1 Mbit/s"),
                ("Max nodes", "Up to 64 on one bus"),
                ("Transceiver", "ISO 11898 compatible"),
                ("Bus protection", "±58 V common-mode class"),
                ("Termination", "120 Ω (application dependent)"),
            ],
        )
    )
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph("Motor drive", styles["Body"]))
    story.append(
        spec_table(
            styles,
            [
                ("Drive topology", "Bipolar stepper driver"),
                ("Microstepping", "Full step → 1/256"),
                ("Max step rate", "Up to 200 kHz"),
                ("Current sensing", "Shunt + ADC"),
                ("Decay mode", "Mixed (auto-select)"),
                ("Motion profile", "Jerk-limited / 6-point style ramps onboard"),
            ],
        )
    )
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph("Mechanical &amp; environmental", styles["Body"]))
    story.append(
        spec_table(
            styles,
            [
                ("Dimensions", f"{BOARD_W:.0f} × {BOARD_H:.0f} × {BOARD_T:.0f} mm"),
                ("Weight", "28 g"),
                ("Mount pattern", f"NEMA 17 / 23 rear face · {HOLE_PITCH:.0f} mm pitch"),
                ("Mounting holes", f"4× Ø {HOLE_D:.1f} mm"),
                ("Connectors", "JST-style power/CAN/I/O; motor phase outputs"),
                ("Operating temperature", "−40 to +85 °C (board ambient target)"),
                ("Protection features", "Overcurrent · overtemperature · stall detect"),
            ],
        )
    )

    # Dimensions section
    story.append(Paragraph("2. Dimensions", styles["H2"]))
    story.append(
        Paragraph(
            "Mechanical outline for panel / motor rear-face integration. "
            f"Board envelope is <b>{BOARD_W:.0f} × {BOARD_H:.0f} × {BOARD_T:.0f} mm</b>. "
            f"Four plated mounting holes, <b>Ø {HOLE_D:.1f} mm</b>, are arranged on a "
            f"<b>{HOLE_PITCH:.0f} × {HOLE_PITCH:.0f} mm</b> square pitch (NEMA 17), centered on the board.",
            styles["Body"],
        )
    )

    board_photo, tmp2 = product_image(BOARD_IMG, 55 * mm, 55 * mm)
    if tmp2:
        temps.append(tmp2)
    if board_photo:
        photo_block = [
            board_photo,
            Spacer(1, 2 * mm),
            Paragraph("Reference photo — board top side", styles["Small"]),
        ]
        story.append(
            Table(
                [[BoardTopView(), photo_block]],
                colWidths=[120 * mm, 55 * mm],
            )
        )
    else:
        story.append(BoardTopView())

    story.append(Spacer(1, 3 * mm))
    story.append(BoardSideView())
    story.append(Spacer(1, 2 * mm))
    story.append(
        spec_table(
            styles,
            [
                ("Overall length (L)", f"{BOARD_W:.0f} mm"),
                ("Overall width (W)", f"{BOARD_H:.0f} mm"),
                ("Thickness (T)", f"{BOARD_T:.0f} mm"),
                ("Mounting hole diameter", f"Ø {HOLE_D:.1f} mm"),
                ("Hole pitch (P × P)", f"{HOLE_PITCH:.0f} × {HOLE_PITCH:.0f} mm"),
                ("Recommended fastener", "M3 screw (clearance for Ø 3.2 mm)"),
            ],
        )
    )

    # Connectors (placeholder)
    story.append(Paragraph("3. Connectors", styles["H2"]))
    story.append(
        Paragraph(
            "Placeholder text — replace later. This section will describe each connector’s function, "
            "pinout, voltage levels, and recommended mating housings / cable harnesses. "
            "Until then, use the map below as a layout reference only.",
            styles["Body"],
        )
    )
    story.append(ConnectorMap())
    story.append(Spacer(1, 2 * mm))
    story.append(
        Paragraph(
            "Placeholder connector summary (to be replaced with final silkscreen names and pin tables):",
            styles["Body"],
        )
    )
    story.append(
        spec_table(
            styles,
            [
                ("J1 – J4 (edge)", "Placeholder — digital / analog I/O, limits, brake, encoder TBD"),
                ("J5 – J6 (top)", "Placeholder — auxiliary / programming / sense TBD"),
                ("J7 (bottom)", "Placeholder — motor phase outputs TBD"),
                ("J8 (bottom)", "Placeholder — power + CAN (CANH / CANL / VIN / GND) TBD"),
                ("P1 (side header)", "Placeholder — debug / SWD / UART TBD"),
                ("Mating parts", "Placeholder — JST-style / pin-header PN list TBD"),
            ],
        )
    )

    story.append(Paragraph("4. Features", styles["H2"]))
    for f in [
        "CAN-native control — host sends high-level commands; axis executes locally.",
        "Rear-mount form factor — sits behind the motor to minimize cabinet wiring.",
        "Onboard MCU — trajectory planning, current control, and CAN framing without host PWM.",
        "Fault awareness — fault events can be reported on the bus for system-wide handling.",
        "Config path — web-based axis configuration GUI; production use via SDC-SDK / CAN frames.",
    ]:
        story.append(Paragraph(f"•  {f}", styles["FeatBullet"]))

    story.append(Paragraph("5. Integration overview", styles["H2"]))
    steps = [
        ("1. Mount", "Attach to the motor rear face using the Ø 3.2 mm holes (M3). Wire limits, brake, or encoder as required."),
        ("2. Connect", "Bring up power and CAN on the shared harness."),
        ("3. Configure", "Set current, microstepping, and node ID in the config GUI."),
        ("4. Move", "Command the axis from the host with the SDC-SDK or raw CAN frames."),
    ]
    step_data = [[Paragraph(f"<b>{t}</b>", styles["CellVal"]), Paragraph(d, styles["CellKey"])] for t, d in steps]
    st = Table(step_data, colWidths=[28 * mm, 147 * mm])
    st.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.4, LINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, LINE),
                ("BACKGROUND", (0, 0), (0, -1), PANEL),
                ("LEFTPADDING", (0, 0), (-1, -1), 3 * mm),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3 * mm),
                ("TOPPADDING", (0, 0), (-1, -1), 2.4 * mm),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4 * mm),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(st)

    story.append(Paragraph("6. Ordering &amp; contact", styles["H2"]))
    story.append(
        Paragraph(
            "Evaluation hardware and OEM / volume programs are available. "
            "For quotes, datasheet updates, and custom firmware, contact:",
            styles["Body"],
        )
    )
    story.append(
        Paragraph(
            "<b>Stardust Controls</b><br/>"
            "Email: contact@stardustcontrols.com<br/>"
            "Product: SDC ONE axis controller",
            styles["Body"],
        )
    )
    story.append(Spacer(1, 4 * mm))
    story.append(
        Paragraph(
            "Document status: Rev A draft. Mechanical figures show nominal dimensions; "
            "verify against the release CAD / Gerber package before production tooling.",
            styles["Small"],
        )
    )

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    for t in temps:
        try:
            t.unlink(missing_ok=True)
        except Exception:
            pass
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
