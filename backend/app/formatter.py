# -*- coding: utf-8 -*-
from __future__ import annotations

import re
import zipfile
import shutil
from copy import deepcopy
from pathlib import Path
from typing import Dict, Optional, Set, Tuple

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

from .analyzer import detect_cover_boundary, find_existing_toc_para_indices, classify_heading
from .models import CleanupStats, FormatConfig, HeadingStyleConfig

TWIPS_PER_CM = 566.929133858

PAPER_DIMENSIONS_TWIPS = {
    "A4": (11906, 16838),
    "Letter": (12240, 15840),
}

ALIGN_MAP = {
    "justify": ("both", WD_ALIGN_PARAGRAPH.JUSTIFY),
    "left": ("left", WD_ALIGN_PARAGRAPH.LEFT),
    "center": ("center", WD_ALIGN_PARAGRAPH.CENTER),
    "right": ("right", WD_ALIGN_PARAGRAPH.RIGHT),
}

RE_CAPTION = re.compile(r"^(?:Hình|Bảng|Biểu\s+đồ|Sơ\s+đồ|Figure|Table)\s+\d+", re.IGNORECASE)
RE_TABLE_CAPTION = re.compile(r"^(?:Bảng|Table)\s+\d+", re.IGNORECASE)
RE_REFERENCE_LINE = re.compile(r"^(?:\[\d+\]|\d+\.\s+[A-ZÀ-ỸĐA-Z])")
CODE_FONTS = {"consolas", "courier new", "monaco", "menlo", "fira code", "jetbrains mono", "source code pro"}


def cm_to_twips(cm_val: float) -> int:
    return int(round(cm_val * TWIPS_PER_CM))


def get_style_safe(doc: Document, name_candidates: tuple[str, ...]):
    for s in doc.styles:
        if s.style_id in name_candidates or (s.name and s.name.lower() in [c.lower() for c in name_candidates]):
            return s
    return None


def set_rpr_fonts(rPr, font_name: str):
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font_name)


def set_run_appearance(run, font_name: str, size_pt: float, bold=None, italic=None,
                       all_caps=None, color_hex: Optional[str] = "000000", strip_highlight: bool = False):
    rPr = run._r.get_or_add_rPr()
    set_rpr_fonts(rPr, font_name)

    sz_val = str(int(round(size_pt * 2)))
    for tag in ("w:sz", "w:szCs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rPr.append(el)
        el.set(qn("w:val"), sz_val)

    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if all_caps is not None:
        run.font.all_caps = all_caps

    if color_hex is not None:
        run.font.color.rgb = RGBColor.from_string(color_hex)

    if strip_highlight:
        for hl in list(rPr.findall(qn("w:highlight"))):
            rPr.remove(hl)


def configure_normal_style(doc: Document, cfg: FormatConfig):
    st = get_style_safe(doc, ("Normal",))
    if st is None:
        return
    st.font.name = cfg.font_name
    st.font.size = Pt(cfg.font_size_pt)
    st.font.color.rgb = RGBColor(0, 0, 0)

    rPr = st._element.get_or_add_rPr()
    set_rpr_fonts(rPr, cfg.font_name)
    for tag in ("w:sz", "w:szCs"):
        old = rPr.find(qn(tag))
        if old is not None:
            rPr.remove(old)
        el = OxmlElement(tag)
        el.set(qn("w:val"), str(int(round(cfg.font_size_pt * 2))))
        rPr.append(el)

    pPr = st._element.get_or_add_pPr()
    for tag in ("w:spacing", "w:ind", "w:jc"):
        old = pPr.find(qn(tag))
        if old is not None:
            pPr.remove(old)

    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), str(int(round(cfg.space_before_pt * 20))))
    sp.set(qn("w:after"), str(int(round(cfg.space_after_pt * 20))))
    sp.set(qn("w:line"), str(int(round(cfg.line_spacing * 240))))
    sp.set(qn("w:lineRule"), "auto")
    pPr.append(sp)

    ind = OxmlElement("w:ind")
    ind.set(qn("w:firstLine"), str(cm_to_twips(cfg.first_line_indent_cm)))
    pPr.append(ind)

    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), ALIGN_MAP[cfg.alignment][0])
    pPr.append(jc)


def configure_heading_style(doc: Document, level: int, hcfg: HeadingStyleConfig,
                            font_name: str, line_spacing: float):
    style_name = f"Heading {level}"
    style_id = f"Heading{level}"
    st = get_style_safe(doc, (style_id, style_name))
    if st is None:
        st = doc.styles.add_style(style_name, 1)  # WD_STYLE_TYPE.PARAGRAPH

    st.font.name = font_name
    st.font.size = Pt(hcfg.font_size_pt)
    st.font.bold = hcfg.bold
    st.font.italic = hcfg.italic
    st.font.all_caps = hcfg.all_caps
    st.font.color.rgb = RGBColor(0, 0, 0)

    pPr = st._element.get_or_add_pPr()
    for tag in ("w:numPr", "w:spacing", "w:ind", "w:jc", "w:outlineLvl", "w:keepNext", "w:keepLines"):
        old = pPr.find(qn(tag))
        if old is not None:
            pPr.remove(old)

    pPr.append(OxmlElement("w:keepNext"))
    pPr.append(OxmlElement("w:keepLines"))

    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), str(int(round(hcfg.space_before_pt * 20))))
    sp.set(qn("w:after"), str(int(round(hcfg.space_after_pt * 20))))
    sp.set(qn("w:line"), str(int(round(line_spacing * 240))))
    sp.set(qn("w:lineRule"), "auto")
    pPr.append(sp)

    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), "0")
    ind.set(qn("w:firstLine"), "0")
    pPr.append(ind)

    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), ALIGN_MAP[hcfg.align][0])
    pPr.append(jc)

    ol = OxmlElement("w:outlineLvl")
    ol.set(qn("w:val"), str(level - 1))
    pPr.append(ol)

    rPr = st._element.get_or_add_rPr()
    for tag in ("w:caps", "w:smallCaps", "w:i", "w:iCs", "w:b", "w:bCs", "w:sz", "w:szCs", "w:rFonts", "w:color"):
        old = rPr.find(qn(tag))
        if old is not None:
            rPr.remove(old)

    set_rpr_fonts(rPr, font_name)
    if hcfg.bold:
        rPr.append(OxmlElement("w:b"))
        rPr.append(OxmlElement("w:bCs"))
    if hcfg.italic:
        rPr.append(OxmlElement("w:i"))
        rPr.append(OxmlElement("w:iCs"))
    if hcfg.all_caps:
        rPr.append(OxmlElement("w:caps"))
    col = OxmlElement("w:color")
    col.set(qn("w:val"), "000000")
    rPr.append(col)
    sz_val = str(int(round(hcfg.font_size_pt * 2)))
    for tag in ("w:sz", "w:szCs"):
        el = OxmlElement(tag)
        el.set(qn("w:val"), sz_val)
        rPr.append(el)


def configure_toc_and_footer_styles(doc: Document, cfg: FormatConfig, printable_twips: int):
    toc_size = max(11.0, min(12.5, cfg.font_size_pt - 1.0))
    for level, (is_bold, is_italic, left_twips) in enumerate([(True, False, 0), (False, False, 360), (False, True, 720)], 1):
        st = get_style_safe(doc, (f"TOC{level}", f"toc {level}"))
        if st is None:
            st = doc.styles.add_style(f"toc {level}", 1)
            st.style_id = f"TOC{level}"
        pPr = st._element.get_or_add_pPr()
        for tag in ("w:spacing", "w:ind", "w:jc", "w:tabs"):
            old = pPr.find(qn(tag))
            if old is not None:
                pPr.remove(old)
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:before"), "20")
        sp.set(qn("w:after"), "20")
        sp.set(qn("w:line"), "276")
        sp.set(qn("w:lineRule"), "auto")
        pPr.append(sp)

        ind = OxmlElement("w:ind")
        ind.set(qn("w:left"), str(left_twips))
        ind.set(qn("w:firstLine"), "0")
        pPr.append(ind)

        jc = OxmlElement("w:jc")
        jc.set(qn("w:val"), "left")
        pPr.append(jc)

        tabs = OxmlElement("w:tabs")
        tab = OxmlElement("w:tab")
        tab.set(qn("w:val"), "right")
        tab.set(qn("w:leader"), "dot")
        tab.set(qn("w:pos"), str(printable_twips))
        tabs.append(tab)
        pPr.append(tabs)

        rPr = st._element.get_or_add_rPr()
        for tag in ("w:rFonts", "w:caps", "w:smallCaps", "w:b", "w:bCs", "w:i", "w:iCs", "w:sz", "w:szCs", "w:color"):
            old = rPr.find(qn(tag))
            if old is not None:
                rPr.remove(old)
        set_rpr_fonts(rPr, cfg.font_name)
        if is_bold:
            rPr.append(OxmlElement("w:b"))
            rPr.append(OxmlElement("w:bCs"))
        if is_italic:
            rPr.append(OxmlElement("w:i"))
            rPr.append(OxmlElement("w:iCs"))
        c = OxmlElement("w:color")
        c.set(qn("w:val"), "000000")
        rPr.append(c)
        sz_val = str(int(round(toc_size * 2)))
        for tag in ("w:sz", "w:szCs"):
            el = OxmlElement(tag)
            el.set(qn("w:val"), sz_val)
            rPr.append(el)


def _para_has_media_or_break(p_el) -> bool:
    if p_el.find(".//" + qn("w:drawing")) is not None or p_el.find(".//" + qn("w:pict")) is not None:
        return True
    if p_el.find(".//" + qn("m:oMath")) is not None or p_el.find(".//" + qn("m:oMathPara")) is not None:
        return True
    if p_el.find(".//" + qn("w:br")) is not None:
        return True
    pPr = p_el.find(qn("w:pPr"))
    if pPr is not None and pPr.find(qn("w:sectPr")) is not None:
        return True
    return False


def _para_has_math(p_el) -> bool:
    return p_el.find(".//" + qn("m:oMath")) is not None or p_el.find(".//" + qn("m:oMathPara")) is not None


def _is_code_paragraph(p) -> bool:
    runs = [r for r in p.runs if r.text and r.text.strip()]
    if not runs:
        return False
    mono_runs = sum(1 for r in runs if r.font.name and r.font.name.lower() in CODE_FONTS)
    return mono_runs == len(runs)


def _make_field_paragraph(font_name: str, size_pt: float, instr: str, placeholder: str,
                          align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.LEFT, bold: bool = False):
    p_el = OxmlElement("w:p")
    pPr = OxmlElement("w:pPr")
    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), "center" if align == WD_ALIGN_PARAGRAPH.CENTER else ("right" if align == WD_ALIGN_PARAGRAPH.RIGHT else "left"))
    pPr.append(jc)
    ind = OxmlElement("w:ind")
    ind.set(qn("w:firstLine"), "0")
    pPr.append(ind)
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), "0")
    sp.set(qn("w:after"), "120")
    sp.set(qn("w:line"), "276")
    sp.set(qn("w:lineRule"), "auto")
    pPr.append(sp)
    p_el.append(pPr)

    def mk_run():
        r = OxmlElement("w:r")
        rPr = OxmlElement("w:rPr")
        set_rpr_fonts(rPr, font_name)
        if bold:
            rPr.append(OxmlElement("w:b"))
            rPr.append(OxmlElement("w:bCs"))
        sz_val = str(int(round(size_pt * 2)))
        for tname in ("w:sz", "w:szCs"):
            sz = OxmlElement(tname)
            sz.set(qn("w:val"), sz_val)
            rPr.append(sz)
        c = OxmlElement("w:color")
        c.set(qn("w:val"), "000000")
        rPr.append(c)
        r.append(rPr)
        return r

    r1 = mk_run()
    fc1 = OxmlElement("w:fldChar")
    fc1.set(qn("w:fldCharType"), "begin")
    fc1.set(qn("w:dirty"), "true")
    r1.append(fc1)
    p_el.append(r1)

    r2 = mk_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    r2.append(it)
    p_el.append(r2)

    r3 = mk_run()
    fc2 = OxmlElement("w:fldChar")
    fc2.set(qn("w:fldCharType"), "separate")
    r3.append(fc2)
    p_el.append(r3)

    r4 = mk_run()
    t = OxmlElement("w:t")
    t.text = placeholder
    r4.append(t)
    p_el.append(r4)

    r5 = mk_run()
    fc3 = OxmlElement("w:fldChar")
    fc3.set(qn("w:fldCharType"), "end")
    r5.append(fc3)
    p_el.append(r5)
    return p_el


def _make_title_p_el(text: str, font_name: str, size_pt: float) -> OxmlElement:
    p_el = OxmlElement("w:p")
    pPr = OxmlElement("w:pPr")
    pPr.append(OxmlElement("w:keepNext"))
    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), "center")
    pPr.append(jc)
    ind = OxmlElement("w:ind")
    ind.set(qn("w:firstLine"), "0")
    pPr.append(ind)
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), "120")
    sp.set(qn("w:after"), "200")
    sp.set(qn("w:line"), "300")
    sp.set(qn("w:lineRule"), "auto")
    pPr.append(sp)
    p_el.append(pPr)

    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    set_rpr_fonts(rPr, font_name)
    rPr.append(OxmlElement("w:b"))
    rPr.append(OxmlElement("w:bCs"))
    sz_val = str(int(round(size_pt * 2)))
    for tname in ("w:sz", "w:szCs"):
        sz = OxmlElement(tname)
        sz.set(qn("w:val"), sz_val)
        rPr.append(sz)
    c = OxmlElement("w:color")
    c.set(qn("w:val"), "000000")
    rPr.append(c)
    r.append(rPr)

    t = OxmlElement("w:t")
    t.text = text
    r.append(t)
    p_el.append(r)
    return p_el


def _make_toc_block_paragraphs(
    font_name: str,
    size_pt: float,
    toc_depth: int,
    entries: list[tuple[int, str]],
) -> list[OxmlElement]:
    """
    Build a valid multi-paragraph OOXML TOC field (begin -> instr -> separate ->
    pre-populated heading entries -> end) so low-RAM PDF previews display the full
    heading tree while Word/UNO auto-fills exact page numbers via dirty=true.
    """
    instr = f' TOC \\o "1-{toc_depth}" \\h \\z \\u '

    def mk_run(bold: bool = False, italic: bool = False):
        r = OxmlElement("w:r")
        rPr = OxmlElement("w:rPr")
        set_rpr_fonts(rPr, font_name)
        if bold:
            rPr.append(OxmlElement("w:b"))
            rPr.append(OxmlElement("w:bCs"))
        if italic:
            rPr.append(OxmlElement("w:i"))
            rPr.append(OxmlElement("w:iCs"))
        sz_val = str(int(round(size_pt * 2)))
        for tname in ("w:sz", "w:szCs"):
            sz = OxmlElement(tname)
            sz.set(qn("w:val"), sz_val)
            rPr.append(sz)
        c = OxmlElement("w:color")
        c.set(qn("w:val"), "000000")
        rPr.append(c)
        r.append(rPr)
        return r

    def mk_fld(ftype: str, dirty: bool = False):
        r = mk_run()
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), ftype)
        if dirty:
            fc.set(qn("w:dirty"), "true")
        r.append(fc)
        return r

    def mk_toc_p(level: int):
        p_el = OxmlElement("w:p")
        pPr = OxmlElement("w:pPr")
        pSt = OxmlElement("w:pStyle")
        pSt.set(qn("w:val"), f"TOC{level}")
        pPr.append(pSt)
        ind = OxmlElement("w:ind")
        ind.set(qn("w:left"), str((level - 1) * 360))
        ind.set(qn("w:firstLine"), "0")
        pPr.append(ind)
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:before"), "20")
        sp.set(qn("w:after"), "20")
        sp.set(qn("w:line"), "276")
        sp.set(qn("w:lineRule"), "auto")
        pPr.append(sp)
        p_el.append(pPr)
        return p_el

    if not entries:
        return [
            _make_field_paragraph(
                font_name,
                size_pt,
                instr,
                "Mục lục sẽ được cập nhật tự động sau khi kết xuất trang...",
                align=WD_ALIGN_PARAGRAPH.LEFT,
            )
        ]

    paras: list[OxmlElement] = []
    for idx, (lvl, txt) in enumerate(entries):
        p_el = mk_toc_p(lvl)
        if idx == 0:
            p_el.append(mk_fld("begin", dirty=True))
            r_instr = mk_run()
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = instr
            r_instr.append(it)
            p_el.append(r_instr)
            p_el.append(mk_fld("separate"))

        r_txt = mk_run(bold=(lvl == 1), italic=(lvl == 3))
        t = OxmlElement("w:t")
        t.text = txt
        r_txt.append(t)
        p_el.append(r_txt)

        if idx == len(entries) - 1:
            p_el.append(mk_fld("end"))
        paras.append(p_el)

    return paras


def _set_sectpr_page_and_margins(sectPr, cfg: FormatConfig):
    pw, ph = PAPER_DIMENSIONS_TWIPS[cfg.paper_size]
    pgSz = sectPr.find(qn("w:pgSz"))
    if pgSz is None:
        pgSz = OxmlElement("w:pgSz")
        sectPr.insert(0, pgSz)
    pgSz.set(qn("w:w"), str(pw))
    pgSz.set(qn("w:h"), str(ph))

    pgMar = sectPr.find(qn("w:pgMar"))
    if pgMar is None:
        pgMar = OxmlElement("w:pgMar")
        sectPr.append(pgMar)
    pgMar.set(qn("w:top"), str(cm_to_twips(cfg.margin_top_cm)))
    pgMar.set(qn("w:bottom"), str(cm_to_twips(cfg.margin_bottom_cm)))
    pgMar.set(qn("w:left"), str(cm_to_twips(cfg.margin_left_cm)))
    pgMar.set(qn("w:right"), str(cm_to_twips(cfg.margin_right_cm)))
    pgMar.set(qn("w:header"), "720")
    pgMar.set(qn("w:footer"), "720")
    pgMar.set(qn("w:gutter"), "0")


def _set_sectpr_pgnum_format(sectPr, fmt: Optional[str], start: Optional[int] = None):
    old = sectPr.find(qn("w:pgNumType"))
    if old is not None:
        sectPr.remove(old)
    if fmt is None:
        return
    el = OxmlElement("w:pgNumType")
    el.set(qn("w:fmt"), fmt)
    if start is not None:
        el.set(qn("w:start"), str(start))
    sectPr.append(el)


def _apply_section_page_numbers(doc: Document, cfg: FormatConfig, has_cover_sec: bool):
    """
    Configure headers/footers cleanly on each doc.sections[i]:
    - If has_cover_sec and cfg.no_page_number_on_cover: Section 0 has empty header & footer.
    - All subsequent sections get PAGE field in chosen position if cfg.enable_page_numbers.
    """
    num_size = max(10.5, min(12.5, cfg.font_size_pt - 1.0))
    align = WD_ALIGN_PARAGRAPH.CENTER if cfg.page_number_position == "footer_center" else WD_ALIGN_PARAGRAPH.RIGHT
    use_header = (cfg.page_number_position == "header_right")

    for idx, sec in enumerate(doc.sections):
        sec.header.is_linked_to_previous = False
        sec.footer.is_linked_to_previous = False

        # Clear existing header & footer content cleanly
        for hf in (sec.header, sec.footer):
            for p in list(hf.paragraphs):
                p._element.getparent().remove(p._element)
            for t in list(hf.tables):
                t._element.getparent().remove(t._element)

        if has_cover_sec and idx == 0 and cfg.no_page_number_on_cover:
            continue
        if not cfg.enable_page_numbers:
            continue

        target_hf = sec.header if use_header else sec.footer
        p_el = _make_field_paragraph(cfg.font_name, num_size, " PAGE ", "1", align=align)
        target_hf._element.append(p_el)


def _fit_table_to_width(table, printable_twips: int, cfg: FormatConfig):
    tbl = table._tbl
    tblPr = tbl.tblPr
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tbl.insert(0, tblPr)

    for tag in ("w:tblW", "w:tblLayout", "w:jc"):
        old = tblPr.find(qn(tag))
        if old is not None:
            tblPr.remove(old)

    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(printable_twips))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)

    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), "center")
    tblPr.append(jc)

    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)

    # Ensure crisp borders if table has none
    if tblPr.find(qn("w:tblBorders")) is None and not (table.style and "Grid" in (table.style.name or "")):
        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="334155"/>'
            '<w:left w:val="single" w:sz="4" w:space="0" w:color="334155"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="334155"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="334155"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            '</w:tblBorders>'
        )
        tblPr.append(borders)

    # Scale grid columns proportionally so total equals printable_twips
    tblGrid = tbl.find(qn("w:tblGrid"))
    col_widths = []
    if tblGrid is not None:
        cols = tblGrid.findall(qn("w:gridCol"))
        raw_ws = [int(c.get(qn("w:w")) or 1500) for c in cols]
        total_raw = sum(raw_ws) or 1
        col_widths = [max(550, int(round(w * printable_twips / total_raw))) for w in raw_ws]
        # Fix rounding diff on last col
        if col_widths:
            col_widths[-1] += printable_twips - sum(col_widths)
        for col_el, new_w in zip(cols, col_widths):
            col_el.set(qn("w:w"), str(new_w))

    cell_size = max(10.0, min(11.5, cfg.font_size_pt - 1.5))
    for r_idx, row in enumerate(table.rows):
        trPr = row._tr.get_or_add_trPr()
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(OxmlElement("w:cantSplit"))
        if r_idx == 0 and trPr.find(qn("w:tblHeader")) is None:
            trPr.append(OxmlElement("w:tblHeader"))

        for c_idx, cell in enumerate(row.cells):
            tcPr = cell._tc.get_or_add_tcPr()
            if col_widths and c_idx < len(col_widths) and tcPr.find(qn("w:gridSpan")) is None:
                tcW = tcPr.find(qn("w:tcW"))
                if tcW is None:
                    tcW = OxmlElement("w:tcW")
                    tcPr.insert(0, tcW)
                tcW.set(qn("w:w"), str(col_widths[c_idx]))
                tcW.set(qn("w:type"), "dxa")

            for p in cell.paragraphs:
                pf = p.paragraph_format
                pf.first_line_indent = Cm(0)
                pf.space_before = Pt(1)
                pf.space_after = Pt(1)
                pf.line_spacing = 1.15
                if r_idx == 0:
                    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    set_run_appearance(
                        run,
                        font_name=cfg.font_name,
                        size_pt=cell_size,
                        bold=(True if r_idx == 0 else run.bold),
                        color_hex="000000" if cfg.clean_highlight_and_color else None,
                        strip_highlight=cfg.clean_highlight_and_color,
                    )


def format_docx(raw_path: Path, out_path: Path, cfg: FormatConfig) -> CleanupStats:
    doc = Document(str(raw_path))
    stats = CleanupStats()

    pw, _ = PAPER_DIMENSIONS_TWIPS[cfg.paper_size]
    printable_twips = max(3000, pw - cm_to_twips(cfg.margin_left_cm) - cm_to_twips(cfg.margin_right_cm))

    # 1. Identify cover boundary, existing TOC, and target heading levels BEFORE mutating paragraphs
    has_cover_auto, auto_cover_idx, _ = detect_cover_boundary(doc)
    cover_end_idx: Optional[int] = None
    if cfg.keep_cover_page:
        if cfg.cover_end_para_index is not None and 0 <= cfg.cover_end_para_index < len(doc.paragraphs):
            cover_end_idx = cfg.cover_end_para_index
        elif has_cover_auto:
            cover_end_idx = auto_cover_idx

    body = doc.element.body
    cover_elements: Set = set()
    cover_end_p_el = doc.paragraphs[cover_end_idx]._element if cover_end_idx is not None else None
    if cover_end_p_el is not None:
        for child in body:
            cover_elements.add(child)
            if child is cover_end_p_el:
                break

    existing_toc_para_idxs = find_existing_toc_para_indices(doc) if cfg.replace_existing_toc else set()
    elements_to_remove: Set = set()
    for idx in existing_toc_para_idxs:
        el = doc.paragraphs[idx]._element
        if el not in cover_elements:
            elements_to_remove.add(el)

    if cfg.replace_existing_toc:
        for sdt in body.findall(qn("w:sdt")):
            if sdt not in cover_elements:
                xml_str = sdt.xml if hasattr(sdt, "xml") else ""
                if "Table of Contents" in xml_str or "TOC " in xml_str:
                    elements_to_remove.add(sdt)

    # Map heading target levels directly by XML element reference
    target_heading_levels: Dict = {}
    demoted_elements: Set = set()
    for idx, p in enumerate(doc.paragraphs):
        p_el = p._element
        if p_el in cover_elements or p_el in elements_to_remove:
            continue
        if idx in cfg.heading_overrides:
            ov = cfg.heading_overrides[idx]
            if ov in (1, 2, 3):
                target_heading_levels[p_el] = ov
            else:
                demoted_elements.add(p_el)
        else:
            cand = classify_heading(p, idx)
            if cand is not None:
                target_heading_levels[p_el] = cand.level

    # 2. Configure styles globally
    configure_normal_style(doc, cfg)
    configure_heading_style(doc, 1, cfg.h1, cfg.font_name, cfg.line_spacing)
    configure_heading_style(doc, 2, cfg.h2, cfg.font_name, cfg.line_spacing)
    configure_heading_style(doc, 3, cfg.h3, cfg.font_name, cfg.line_spacing)
    configure_toc_and_footer_styles(doc, cfg, printable_twips)

    # 3. Remove old TOC blocks
    for child in list(body):
        if child in elements_to_remove:
            body.remove(child)

    # 4. Walk remaining non-cover paragraphs & cleanup
    # Remove mid-content section breaks in non-cover area so pagination stays under user's control
    if cfg.roman_front_matter or cfg.enable_page_numbers:
        for child in list(body):
            if child.tag == qn("w:p") and child not in cover_elements:
                pPr = child.find(qn("w:pPr"))
                if pPr is not None:
                    sp = pPr.find(qn("w:sectPr"))
                    if sp is not None:
                        pPr.remove(sp)

    # Determine where Main Body Chapter 1 begins (first H1 starting with Chương / Chapter / Section 1 / 1. after front-matter)
    main_body_h1_el = None
    first_h1_el = None
    for p in doc.paragraphs:
        p_el = p._element
        if p_el in cover_elements:
            continue
        if target_heading_levels.get(p_el) == 1:
            if first_h1_el is None:
                first_h1_el = p_el
            txt_up = p.text.strip().upper()
            if (
                txt_up.startswith("CHƯƠNG")
                or txt_up.startswith("CHUONG")
                or txt_up.startswith("PHẦN")
                or txt_up.startswith("1.")
                or txt_up.startswith("INTRODUCTION")
                or txt_up.startswith("CHAPTER")
            ):
                main_body_h1_el = p_el
                break
    if main_body_h1_el is None:
        main_body_h1_el = first_h1_el

    hcfg_map = {1: cfg.h1, 2: cfg.h2, 3: cfg.h3}
    normal_style = get_style_safe(doc, ("Normal",))

    first_h1_seen = False
    for p in list(doc.paragraphs):
        p_el = p._element
        if p_el in cover_elements:
            continue

        txt = p.text or ""
        stripped = txt.strip()

        # Blank line removal
        if cfg.clean_extra_blank_lines and not stripped and not _para_has_media_or_break(p_el):
            p_el.getparent().remove(p_el)
            stats.blank_paragraphs_removed += 1
            continue

        # Target headings (H1/H2/H3)
        if p_el in target_heading_levels:
            lvl = target_heading_levels[p_el]
            hcfg = hcfg_map[lvl]
            hstyle = get_style_safe(doc, (f"Heading{lvl}", f"Heading {lvl}"))
            if hstyle is not None:
                p.style = hstyle

            pPr = p_el.get_or_add_pPr()
            for tag in ("w:spacing", "w:ind", "w:jc", "w:outlineLvl", "w:pageBreakBefore", "w:keepNext", "w:keepLines"):
                old = pPr.find(qn(tag))
                if old is not None:
                    pPr.remove(old)

            if lvl == 1:
                use_pb = hcfg.page_break_before
                # Avoid blank page right after Section 2 Roman->Arabic break or right at top of doc
                if (not first_h1_seen and not cfg.enable_toc) or (cfg.roman_front_matter and p_el is main_body_h1_el):
                    use_pb = False
                if use_pb:
                    p.paragraph_format.page_break_before = True
                first_h1_seen = True

            for run in p.runs:
                if _para_has_math(p_el):
                    continue
                set_run_appearance(
                    run,
                    font_name=cfg.font_name,
                    size_pt=hcfg.font_size_pt,
                    bold=hcfg.bold,
                    italic=hcfg.italic,
                    all_caps=hcfg.all_caps,
                    color_hex="000000",
                    strip_highlight=True,
                )
            stats.toc_headings_applied += 1
            continue

        # Preserve code blocks intact
        if _is_code_paragraph(p):
            continue

        # Figures & Captions
        has_img = p_el.find(".//" + qn("w:drawing")) is not None or p_el.find(".//" + qn("w:pict")) is not None
        if cfg.clean_figures_and_captions and has_img:
            if normal_style is not None:
                p.style = normal_style
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.keep_with_next = True
            stats.figures_centered += 1
            continue

        if cfg.clean_figures_and_captions and RE_CAPTION.match(stripped) and len(stripped) <= 200:
            if normal_style is not None:
                p.style = normal_style
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.15
            if RE_TABLE_CAPTION.match(stripped):
                p.paragraph_format.keep_with_next = True
            cap_size = max(11.0, cfg.font_size_pt - 0.5)
            for run in p.runs:
                set_run_appearance(
                    run,
                    font_name=cfg.font_name,
                    size_pt=cap_size,
                    italic=True,
                    color_hex="000000" if cfg.clean_highlight_and_color else None,
                    strip_highlight=cfg.clean_highlight_and_color,
                )
            stats.captions_kept_with_next += 1
            continue

        # Standard body / list / reference paragraph
        if normal_style is not None:
            p.style = normal_style

        pPr = p_el.get_or_add_pPr()
        has_list = pPr.find(qn("w:numPr")) is not None
        for tag in ("w:spacing", "w:jc"):
            old = pPr.find(qn(tag))
            if old is not None:
                pPr.remove(old)

        if not has_list:
            old_ind = pPr.find(qn("w:ind"))
            if old_ind is not None:
                pPr.remove(old_ind)
            if RE_REFERENCE_LINE.match(stripped):
                # Hanging indent for reference lines
                p.paragraph_format.left_indent = Cm(0.85)
                p.paragraph_format.first_line_indent = Cm(-0.85)
        elif p_el in demoted_elements:
            old_ind = pPr.find(qn("w:ind"))
            if old_ind is not None:
                pPr.remove(old_ind)

        if _para_has_math(p_el):
            continue

        for run in p.runs:
            rPr = run._r.get_or_add_rPr()
            if cfg.clean_highlight_and_color:
                if rPr.find(qn("w:highlight")) is not None:
                    stats.highlights_removed += 1
                col_el = rPr.find(qn("w:color"))
                if col_el is not None and col_el.get(qn("w:val")) not in (None, "000000", "auto"):
                    stats.colors_normalized += 1
            set_run_appearance(
                run,
                font_name=cfg.font_name,
                size_pt=cfg.font_size_pt,
                color_hex="000000" if cfg.clean_highlight_and_color else None,
                strip_highlight=cfg.clean_highlight_and_color,
            )

    # 5. Clean & fit non-cover tables
    if cfg.clean_tables_fit_margins:
        for tbl in doc.tables:
            if tbl._tbl in cover_elements:
                continue
            _fit_table_to_width(tbl, printable_twips, cfg)
            stats.tables_fitted += 1

    # 6. Ensure Cover Section break + Insert TOC + Insert Roman->Arabic Section break
    # Determine exact cover boundary inside current body
    has_cover_sec = False
    if cover_end_p_el is not None and cover_end_p_el.getparent() is body:
        has_cover_sec = True
        # Ensure cover ends with its own Section 1 sectPr
        cpPr = cover_end_p_el.find(qn("w:pPr"))
        cover_sect = cpPr.find(qn("w:sectPr")) if cpPr is not None else None
        if cover_sect is None:
            # Create an empty boundary paragraph after cover_end_p_el containing sectPr
            sec_break_p = OxmlElement("w:p")
            spPr = OxmlElement("w:pPr")
            cover_sect = OxmlElement("w:sectPr")
            _set_sectpr_page_and_margins(cover_sect, cfg)
            spPr.append(cover_sect)
            sec_break_p.append(spPr)
            insert_idx = list(body).index(cover_end_p_el) + 1
            body.insert(insert_idx, sec_break_p)
            content_start_idx = insert_idx + 1
        else:
            # Keep cover's margins if it already had custom framing, just ensure A4/Letter dimensions if missing
            if cover_sect.find(qn("w:pgSz")) is None:
                pw2, ph2 = PAPER_DIMENSIONS_TWIPS[cfg.paper_size]
                pgSz = OxmlElement("w:pgSz")
                pgSz.set(qn("w:w"), str(pw2))
                pgSz.set(qn("w:h"), str(ph2))
                cover_sect.insert(0, pgSz)
            content_start_idx = list(body).index(cover_end_p_el) + 1
    else:
        content_start_idx = 0

    # Insert TOC at content_start_idx
    if cfg.enable_toc:
        toc_entries: list[tuple[int, str]] = []
        for p in doc.paragraphs:
            p_el = p._element
            lvl = target_heading_levels.get(p_el)
            if lvl is not None and 1 <= lvl <= cfg.toc_depth:
                clean_txt = re.sub(r"\s+", " ", p.text or "").strip()
                if clean_txt:
                    toc_entries.append((lvl, clean_txt))

        toc_title_el = _make_title_p_el(cfg.toc_title, cfg.font_name, cfg.h1.font_size_pt)
        toc_field_paras = _make_toc_block_paragraphs(
            cfg.font_name,
            max(11.0, min(12.5, cfg.font_size_pt - 1.0)),
            cfg.toc_depth,
            toc_entries,
        )
        body.insert(content_start_idx, toc_title_el)
        for offset, tp_el in enumerate(toc_field_paras, start=1):
            body.insert(content_start_idx + offset, tp_el)
        # If there is no Roman break immediately before main_body_h1_el and first content isn't on new page,
        # keep TOC separated cleanly when roman_front_matter is False
        if not cfg.roman_front_matter and first_h1_el is not None and first_h1_el.getparent() is body:
            pPr_h1 = first_h1_el.find(qn("w:pPr"))
            if pPr_h1 is None:
                pPr_h1 = OxmlElement("w:pPr")
                first_h1_el.insert(0, pPr_h1)
            if pPr_h1.find(qn("w:pageBreakBefore")) is None:
                pPr_h1.append(OxmlElement("w:pageBreakBefore"))

    # Roman -> Arabic section break right before main_body_h1_el
    final_sect = body.find(qn("w:sectPr"))
    if final_sect is not None:
        _set_sectpr_page_and_margins(final_sect, cfg)

    use_split_roman = (
        cfg.roman_front_matter
        and cfg.enable_page_numbers
        and main_body_h1_el is not None
        and main_body_h1_el.getparent() is body
        and (cfg.enable_toc or list(body).index(main_body_h1_el) > content_start_idx)
    )

    if use_split_roman:
        h1_body_idx = list(body).index(main_body_h1_el)
        # Insert Section 2 break right before main_body_h1_el
        sec2_p = OxmlElement("w:p")
        spPr2 = OxmlElement("w:pPr")
        # Compact zero-height spacer before section break
        sp2 = OxmlElement("w:spacing")
        sp2.set(qn("w:before"), "0")
        sp2.set(qn("w:after"), "0")
        sp2.set(qn("w:line"), "240")
        spPr2.append(sp2)
        sect2 = OxmlElement("w:sectPr")
        _set_sectpr_page_and_margins(sect2, cfg)
        _set_sectpr_pgnum_format(sect2, "lowerRoman", start=1)
        spPr2.append(sect2)
        sec2_p.append(spPr2)
        body.insert(h1_body_idx, sec2_p)

        if final_sect is not None:
            _set_sectpr_pgnum_format(final_sect, "decimal", start=1)
    else:
        if final_sect is not None:
            _set_sectpr_pgnum_format(final_sect, "decimal" if cfg.enable_page_numbers else None, start=1 if cfg.enable_page_numbers else None)

    # 7. Populate clean headers/footers across all resulting sections
    _apply_section_page_numbers(doc, cfg, has_cover_sec)

    # 8. Save & force Word updateFields=true in word/settings.xml
    doc.save(str(out_path))
    tmp_zip = str(out_path) + ".tmp.docx"
    with zipfile.ZipFile(str(out_path), "r") as zin, zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/settings.xml":
                s = data.decode("utf-8")
                if "updateFields" not in s:
                    s = s.replace("</w:settings>", '<w:updateFields w:val="true"/></w:settings>')
                data = s.encode("utf-8")
            zout.writestr(item, data)
    shutil.move(tmp_zip, str(out_path))

    return stats
