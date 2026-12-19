from fpdf import FPDF

from ..schemas.summary import Fiche

ACCENT = (67, 56, 202)
ACCENT_SOFT = (236, 235, 253)
WARN_BG = (255, 244, 214)
WARN_BORDER = (217, 170, 30)
TEXT = (27, 36, 48)
MUTED = (90, 100, 114)
LINE = (230, 227, 217)


class SummaryPDF(FPDF):
    def __init__(self, fiche: Fiche):
        super().__init__(format="A4")
        self.fiche = fiche
        self.set_auto_page_break(auto=True, margin=20)
        self.set_margins(20, 20, 20)

    def header(self):
        if self.page_no() == 1:
            return
        left = " • ".join(
            part
            for part in [
                self.fiche.matiere or "Fiche",
                "Fiche de révision",
                ", ".join(self.fiche.chapitres[:2]),
            ]
            if part
        )
        self.set_font("Helvetica", size=8)
        self.set_text_color(*MUTED)
        self.set_xy(self.l_margin, 10)
        self.cell(0, 5, _latin(left[:110]), align="L")
        self.cell(0, 5, f"page {self.page_no() - 1}", align="R")
        self.set_draw_color(*LINE)
        self.line(self.l_margin, 16, self.w - self.r_margin, 16)
        self.set_y(22)

    def footer(self):
        if self.page_no() == 1:
            return
        self.set_y(-14)
        self.set_font("Helvetica", size=8)
        self.set_text_color(*MUTED)
        self.cell(0, 8, "Rivesli", align="C")


def _latin(text: str) -> str:
    replacements = {
        "\u2013": "-",
        "\u2014": "-",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00a0": " ",
        "\u2022": "-",
        "\u2026": "...",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", "replace").decode("latin-1")


def _write(pdf: FPDF, text: str, size: int = 10, style: str = "", h: int = 6, color=TEXT, x=None):
    pdf.set_text_color(*color)
    pdf.set_font("Helvetica", style=style, size=size)
    pdf.set_x(x if x is not None else pdf.l_margin)
    pdf.multi_cell(0, h, _latin(text))


def _section_banner(pdf: FPDF, title: str):
    if pdf.get_y() > 250:
        pdf.add_page()
    y = pdf.get_y()
    pdf.set_fill_color(*ACCENT)
    pdf.rect(pdf.l_margin, y, pdf.w - pdf.l_margin - pdf.r_margin, 10, "F")
    pdf.set_xy(pdf.l_margin + 3, y + 2)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", style="B", size=12)
    pdf.cell(0, 6, _latin(title[:140]))
    pdf.ln(13)


def _astuce(pdf: FPDF, text: str):
    pdf.ln(1)
    y = pdf.get_y()
    lines = max(1, len(text) // 95 + 1)
    box_h = 7 + lines * 5
    if y + box_h > pdf.h - pdf.b_margin:
        pdf.add_page()
        y = pdf.get_y()
    pdf.set_fill_color(*WARN_BG)
    pdf.rect(pdf.l_margin, y, pdf.w - pdf.l_margin - pdf.r_margin, box_h, "F")
    pdf.set_fill_color(*WARN_BORDER)
    pdf.rect(pdf.l_margin, y, 1.8, box_h, "F")
    pdf.set_xy(pdf.l_margin + 4, y + 2)
    pdf.set_text_color(*TEXT)
    pdf.set_font("Helvetica", style="B", size=9)
    pdf.cell(16, 5, "Astuce :")
    pdf.set_font("Helvetica", size=9)
    pdf.multi_cell(0, 5, _latin(text))
    pdf.ln(2)


def render_summary_pdf(fiche: Fiche) -> bytes:
    pdf = SummaryPDF(fiche)
    pdf.add_page()

    pdf.ln(18)
    pdf.set_text_color(*ACCENT)
    pdf.set_font("Helvetica", style="B", size=22)
    pdf.multi_cell(0, 10, _latin(fiche.matiere or fiche.titre or "Fiche de révision"))
    pdf.ln(2)
    pdf.set_text_color(*TEXT)
    pdf.set_font("Helvetica", style="B", size=14)
    pdf.multi_cell(0, 8, _latin(f"Fiche de révision complète – {fiche.titre or 'Cours'}"))
    if fiche.chapitres:
        pdf.ln(2)
        _write(pdf, "Chapitres : " + ", ".join(fiche.chapitres), size=10, color=MUTED, h=5)
    pdf.ln(6)
    pdf.set_draw_color(*LINE)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(8)

    if fiche.sections:
        _write(pdf, "Sommaire", size=13, style="B", color=ACCENT, h=8)
        for i, section in enumerate(fiche.sections, start=1):
            _write(pdf, f"{i}. {section.titre}", size=10, style="B", color=TEXT, h=6, x=pdf.l_margin + 1)
            for notion in section.notions:
                _write(pdf, f"- {notion.titre}", size=9, color=MUTED, h=5, x=pdf.l_margin + 6)
        pdf.ln(4)
        pdf.set_fill_color(*ACCENT_SOFT)
        y = pdf.get_y()
        box_h = 18
        pdf.rect(pdf.l_margin, y, pdf.w - pdf.l_margin - pdf.r_margin, box_h, "F")
        pdf.set_xy(pdf.l_margin + 3, y + 2)
        pdf.set_text_color(*ACCENT)
        pdf.set_font("Helvetica", style="B", size=9)
        pdf.cell(0, 5, "Comment utiliser cette fiche :")
        pdf.set_xy(pdf.l_margin + 3, y + 8)
        pdf.set_text_color(*TEXT)
        pdf.set_font("Helvetica", size=9)
        pdf.multi_cell(
            0,
            4.5,
            _latin("Lis l'explication, retiens les points clés, puis vérifie avec la check-list finale."),
        )
        pdf.ln(4)

    for i, section in enumerate(fiche.sections, start=1):
        pdf.add_page()
        _section_banner(pdf, f"Chapitre {i} — {section.titre}")
        for j, notion in enumerate(section.notions, start=1):
            _write(pdf, f"{i}.{j} {notion.titre}", size=11, style="B", color=ACCENT, h=6)
            if notion.explication:
                _write(pdf, notion.explication, size=10, h=5.5, color=TEXT)
            for point in notion.points:
                _write(pdf, f"- {point}", size=10, h=5.5, color=TEXT, x=pdf.l_margin + 2)
            if notion.astuce:
                _astuce(pdf, notion.astuce)
            pdf.ln(1)

    if fiche.pieges_frequents:
        pdf.add_page()
        _section_banner(pdf, "Pièges fréquents")
        for idx, item in enumerate(fiche.pieges_frequents[:12], start=1):
            _write(pdf, f"{idx}. {item}", size=10, h=5.8, color=TEXT)

    if fiche.checklist:
        pdf.add_page()
        _section_banner(pdf, "Check-list avant le devoir")
        for item in fiche.checklist:
            _write(pdf, f"[ ] {item}", size=10, h=6.2, color=TEXT)

    return bytes(pdf.output())
