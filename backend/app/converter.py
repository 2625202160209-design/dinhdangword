# -*- coding: utf-8 -*-
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from typing import List, Tuple

import pymupdf

APP_DIR = Path(__file__).resolve().parent


def detect_engine() -> str:
    if shutil.which("soffice"):
        return "LibreOffice Headless"
    if platform.system() == "Windows":
        return "Microsoft Word COM"
    return "Pure Python"


def _render_pdf_pages(pdf_path: Path, pages_dir: Path, dpi: int = 135) -> List[str]:
    for old in pages_dir.glob("p*.png"):
        old.unlink(missing_ok=True)

    pdf_doc = pymupdf.open(str(pdf_path))
    urls: List[str] = []
    try:
        for i, page in enumerate(pdf_doc):
            pix = page.get_pixmap(dpi=dpi)
            out_png = pages_dir / f"p{i + 1:03d}.png"
            pix.save(str(out_png))
            urls.append(f"p{i + 1:03d}.png")
    finally:
        pdf_doc.close()
    return urls


def update_toc_and_export_pdf(docx_path: Path, pdf_path: Path, pages_dir: Path) -> Tuple[str, bool, int, List[str]]:
    """
    Updates TOC page numbers in docx_path (whenever Word COM or LibreOffice UNO is available),
    exports pdf_path, and renders page PNGs into pages_dir.
    Returns: (engine_name, toc_updated, total_pages, page_filenames)
    """
    soffice = shutil.which("soffice")
    toc_updated = False
    engine = "Pure Python"

    # 1. Try LibreOffice UNO (Linux / Cloud Docker / Windows if installed)
    if soffice:
        lo_script = APP_DIR / "lo_update_toc.py"
        # On Debian/Ubuntu Docker images, /usr/bin/python3 carries python3-uno
        py_candidates = []
        if Path("/usr/bin/python3").exists():
            py_candidates.append("/usr/bin/python3")
        py_candidates.append(sys.executable)

        uno_ok = False
        for py_exec in py_candidates:
            try:
                res = subprocess.run(
                    [py_exec, str(lo_script), str(docx_path), str(pdf_path)],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                if res.returncode == 0 and "LO_UNO_OK" in res.stdout and pdf_path.exists():
                    uno_ok = True
                    toc_updated = True
                    engine = "LibreOffice + UNO"
                    break
            except Exception:
                continue

        if not uno_ok:
            # Fallback to direct soffice CLI PDF export
            prof = Path(tempfile.gettempdir()) / f"lo_cli_{uuid.uuid4().hex[:8]}"
            try:
                res = subprocess.run(
                    [
                        soffice,
                        "--headless",
                        f"-env:UserInstallation=file://{prof.as_posix()}",
                        "--convert-to",
                        "pdf",
                        "--outdir",
                        str(pdf_path.parent),
                        str(docx_path),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                generated_pdf = pdf_path.parent / (docx_path.stem + ".pdf")
                if res.returncode == 0 and generated_pdf.exists():
                    if generated_pdf != pdf_path:
                        shutil.move(str(generated_pdf), str(pdf_path))
                    engine = "LibreOffice PDF"
            finally:
                shutil.rmtree(prof, ignore_errors=True)

    # 2. Windows local fallback via Microsoft Word 365 COM
    if not pdf_path.exists() and platform.system() == "Windows":
        ps_script = APP_DIR / "word_com_update.ps1"
        res = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ps_script),
                "-DocPath",
                str(docx_path),
                "-PdfPath",
                str(pdf_path),
            ],
            capture_output=True,
            text=True,
            timeout=90,
        )
        if res.returncode == 0 and "WORD_COM_OK" in res.stdout and pdf_path.exists():
            engine = "Microsoft Word 365"
            toc_updated = True

    if pdf_path.exists():
        page_files = _render_pdf_pages(pdf_path, pages_dir)
        return engine, toc_updated, len(page_files), page_files

    return engine, toc_updated, 0, []
