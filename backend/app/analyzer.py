# -*- coding: utf-8 -*-
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional, Tuple
from docx import Document
from docx.oxml.ns import qn

from .models import AnalyzeResponse, DetectedHeading

RE_CHAPTER = re.compile(
    r"^(?:CHƯƠNG|CHUONG|PHẦN|PHAN)\s+(?:[0-9]+|[IVXLCDM]+)(?:[\s.:–-]+.*)?$",
    re.IGNORECASE,
)
RE_SPECIAL_H1 = re.compile(
    r"^(?:LỜI\s+MỞ\s+ĐẦU|LỜI\s+NÓI\s+ĐẦU|LỜI\s+CẢM\s+ƠN|LỜI\s+CAM\s+ĐOAN|"
    r"TÓM\s+TẮT|ĐẶT\s+VẤN\s+ĐỀ|MỞ\s+ĐẦU|KẾT\s+LUẬN(?:\s+VÀ\s+KIẾN\s+NGHỊ)?|"
    r"TÀI\s+LIỆU\s+THAM\s+KHẢO|DANH\s+MỤC\s+TÀI\s+LIỆU\s+THAM\s+KHẢO|"
    r"PHỤ\s+LỤC(?:\s*[:.\-–].*)?|ABSTRACT|INTRODUCTION|CONCLUSION|REFERENCES|APPENDIX(?:\s*[:.\-–].*)?)$",
    re.IGNORECASE,
)
RE_TOC_TITLE = re.compile(
    r"^(?:MỤC\s+LỤC|TABLE\s+OF\s+CONTENTS|DANH\s+MỤC\s+(?:HÌNH|BẢNG|TỪ\s+VIẾT\s+TẮT).*)$",
    re.IGNORECASE,
)
RE_ROMAN_H1 = re.compile(r"^[IVXLCDM]{1,5}\.\s+\S+")
RE_DEC_H1 = re.compile(r"^\d{1,2}\.\s+[A-ZÀ-ỸĐA-Za-z]")
RE_DEC_H2 = re.compile(r"^\d{1,2}\.\d{1,2}\.?\s+\S+")
RE_DEC_H3 = re.compile(r"^\d{1,2}\.\d{1,2}\.\d{1,2}\.?\s+\S+")
RE_COVER_HINT = re.compile(
    r"(?:TRƯỜNG\s+ĐẠI\s+HỌC|VIỆN\s+KỸ\s+THUẬT|KHOA\s+|BÁO\s+ CÁO|BÁO\s+CÁO|"
    r"TIỂU\s+LUẬN|ĐỒ\s+ÁN|KHÓA\s+LUẬN|LUẬN\s+VĂN|GIẢNG\s+VIÊN|SINH\s+VIÊN|HỌC\s+VIÊN|"
    r"ĐỀ\s+TÀI|HỌC\s+PHẦN|MÔN\s+HỌC)",
    re.IGNORECASE,
)
RE_CAPTION = re.compile(r"^(?:Hình|Bảng|Biểu\s+đồ|Sơ\s+đồ|Figure|Table)\s+\d+", re.IGNORECASE)


def _para_has_sectpr(p_el) -> bool:
    pPr = p_el.find(qn("w:pPr"))
    return pPr is not None and pPr.find(qn("w:sectPr")) is not None


def _para_has_page_break(p_el) -> bool:
    pPr = p_el.find(qn("w:pPr"))
    if pPr is not None and pPr.find(qn("w:pageBreakBefore")) is not None:
        val = pPr.find(qn("w:pageBreakBefore")).get(qn("w:val"))
        if val not in ("0", "false"):
            return True
    for br in p_el.findall(".//" + qn("w:br")):
        if br.get(qn("w:type")) == "page":
            return True
    return False


def _is_bold_or_caps(p, text: str) -> Tuple[bool, bool]:
    letters = [c for c in text if c.isalpha()]
    is_all_caps = bool(letters) and all(c.isupper() for c in letters)
    runs = [r for r in p.runs if r.text and r.text.strip()]
    if runs:
        bold_chars = sum(len(r.text.strip()) for r in runs if r.bold)
        total_chars = sum(len(r.text.strip()) for r in runs)
        is_bold = total_chars > 0 and (bold_chars / total_chars) >= 0.7
    else:
        is_bold = bool(p.style and p.style.font and p.style.font.bold)
    return is_bold, is_all_caps


def detect_cover_boundary(doc: Document) -> Tuple[bool, Optional[int], str]:
    """
    Detect if the document starts with a cover page and return
    (has_cover, last_cover_paragraph_index, preview_snippet).
    """
    paras = doc.paragraphs
    if not paras:
        return False, None, ""

    body = doc.element.body
    para_idx_by_el = {p._element: i for i, p in enumerate(paras)}

    # Gather early cover hint lines before first real content section heading
    cover_hints = []
    first_content_heading_idx = None
    first_sect_break_idx = None
    first_page_break_idx = None
    has_early_table = False

    for child in body:
        tag = child.tag
        if tag == qn("w:tbl"):
            if first_content_heading_idx is None:
                has_early_table = True
            continue
        if tag != qn("w:p"):
            continue
        idx = para_idx_by_el.get(child)
        if idx is None or idx > 45:
            break
        txt = paras[idx].text.strip()
        if txt and RE_COVER_HINT.search(txt) and first_content_heading_idx is None:
            cover_hints.append(txt)

        if first_content_heading_idx is None and txt and not RE_COVER_HINT.search(txt):
            st_id = paras[idx].style.style_id if paras[idx].style else ""
            if (
                RE_CHAPTER.match(txt)
                or RE_SPECIAL_H1.match(txt)
                or RE_TOC_TITLE.match(txt)
                or st_id in ("Heading1", "Heading 1")
            ):
                if idx >= 2:
                    first_content_heading_idx = idx
                    break

        if _para_has_sectpr(child) and first_sect_break_idx is None:
            first_sect_break_idx = idx
            break

        if _para_has_page_break(child) and first_page_break_idx is None and idx >= 2:
            first_page_break_idx = idx

    snippet = " · ".join(cover_hints[:3])[:140]

    # Case 1: Explicit Section break early on with cover hints or early table
    if first_sect_break_idx is not None and (cover_hints or has_early_table or first_sect_break_idx >= 3):
        return True, first_sect_break_idx, snippet or paras[0].text.strip()[:100]

    # Case 2: Explicit page break after cover block
    if first_page_break_idx is not None and (cover_hints or has_early_table):
        return True, first_page_break_idx, snippet or paras[0].text.strip()[:100]

    # Case 3: Cover text + early content heading immediately after (cover had no break)
    if first_content_heading_idx is not None and len(cover_hints) >= 2:
        return True, max(0, first_content_heading_idx - 1), snippet

    return False, None, ""


def find_existing_toc_para_indices(doc: Document) -> set[int]:
    toc_indices: set[int] = set()
    paras = doc.paragraphs
    in_toc_block = False

    # Any paragraph inside an SDT Table of Contents isn't in doc.paragraphs anyway (python-docx skips sdt!),
    # so this scans top-level TOC paragraphs generated inline.
    for i, p in enumerate(paras):
        txt = p.text.strip()
        st_id = (p.style.style_id if p.style else "") or ""
        instr_texts = "".join(t.text or "" for t in p._element.findall(".//" + qn("w:instrText")))

        if st_id.upper().startswith("TOC") or "TOC \\O" in instr_texts.upper() or "PAGEREF" in instr_texts.upper():
            toc_indices.add(i)
            in_toc_block = True
            continue
        if RE_TOC_TITLE.match(txt) and i < 60:
            toc_indices.add(i)
            in_toc_block = True
            continue
        if in_toc_block:
            if not txt:
                toc_indices.add(i)
                continue
            # Dotted TOC lines copied as plain text: "Chương 1 ...... 3"
            if re.search(r"\.{3,}\s*\d+$", txt) or re.search(r"\t+\d+$", txt):
                toc_indices.add(i)
                continue
            in_toc_block = False

    return toc_indices


def has_sdt_toc(doc: Document) -> bool:
    for sdt in doc.element.body.findall(".//" + qn("w:sdt")):
        xml_txt = sdt.xml if hasattr(sdt, "xml") else ""
        if "Table of Contents" in xml_txt or "TOC " in xml_txt:
            return True
    return bool(find_existing_toc_para_indices(doc))


def classify_heading(p, idx: int) -> Optional[DetectedHeading]:
    txt = re.sub(r"\s+", " ", p.text or "").strip()
    if not txt or len(txt) > 135:
        return None
    if RE_CAPTION.match(txt):
        return None
    if RE_TOC_TITLE.match(txt):
        return None

    st_id = (p.style.style_id if p.style else "") or ""
    st_name = (p.style.name if p.style else "") or ""

    # Respect existing Word Heading styles
    for lvl in (1, 2, 3):
        if st_id == f"Heading{lvl}" or st_name.lower() == f"heading {lvl}":
            return DetectedHeading(para_index=idx, text=txt, level=lvl, source="existing", confidence="high")

    # Heuristic detection for raw unstyled text
    is_bold, is_caps = _is_bold_or_caps(p, txt)
    words = txt.split()

    if RE_CHAPTER.match(txt):
        return DetectedHeading(para_index=idx, text=txt, level=1, source="detected", confidence="high")

    if RE_SPECIAL_H1.match(txt) and len(words) <= 10 and (is_bold or is_caps or len(words) <= 5):
        return DetectedHeading(para_index=idx, text=txt, level=1, source="detected", confidence="high")

    if RE_DEC_H3.match(txt) and len(words) <= 18 and not txt.endswith(","):
        return DetectedHeading(para_index=idx, text=txt, level=3, source="detected", confidence="high" if is_bold else "medium")

    if RE_DEC_H2.match(txt) and len(words) <= 18 and not txt.endswith(","):
        return DetectedHeading(para_index=idx, text=txt, level=2, source="detected", confidence="high" if is_bold else "medium")

    if RE_ROMAN_H1.match(txt) and len(words) <= 14 and (is_bold or is_caps):
        return DetectedHeading(para_index=idx, text=txt, level=1, source="detected", confidence="high")

    if RE_DEC_H1.match(txt) and len(words) <= 12 and (is_bold or is_caps) and "," not in txt and not txt.endswith("."):
        return DetectedHeading(para_index=idx, text=txt, level=1, source="detected", confidence="medium")

    return None


def analyze_docx(job_id: str, filename: str, raw_path: Path) -> AnalyzeResponse:
    doc = Document(str(raw_path))
    has_cover, cover_end_idx, snippet = detect_cover_boundary(doc)
    toc_indices = find_existing_toc_para_indices(doc)
    existing_toc = has_sdt_toc(doc)

    headings: List[DetectedHeading] = []
    for idx, p in enumerate(doc.paragraphs):
        if has_cover and cover_end_idx is not None and idx <= cover_end_idx:
            continue
        if idx in toc_indices:
            continue
        cand = classify_heading(p, idx)
        if cand is not None:
            headings.append(cand)

    body = doc.element.body
    image_count = len(body.findall(".//" + qn("w:drawing"))) + len(body.findall(".//" + qn("w:pict")))

    return AnalyzeResponse(
        job_id=job_id,
        filename=filename,
        paragraph_count=len(doc.paragraphs),
        table_count=len(doc.tables),
        image_count=image_count,
        has_cover_detected=has_cover,
        suggested_cover_end_idx=cover_end_idx,
        cover_preview_snippet=snippet,
        has_existing_toc=existing_toc,
        headings=headings,
        expires_in_seconds=900,
    )
