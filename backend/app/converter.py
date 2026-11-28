# -*- coding: utf-8 -*-
from __future__ import annotations

import gc
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import threading
import uuid
from pathlib import Path
from typing import List, Optional, Tuple

import pymupdf

APP_DIR = Path(__file__).resolve().parent


def _container_memory_limit_mb() -> Optional[int]:
    """Detect container RAM cap in MB (cgroup v2 / v1) on Linux; returns None if unlimited/Windows."""
    if platform.system() != "Linux":
        return None
    for p in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            raw = Path(p).read_text(encoding="utf-8").strip()
            if raw.isdigit():
                val = int(raw)
                if 0 < val < 64 * 1024 * 1024 * 1024:
                    return max(128, val // (1024 * 1024))
        except Exception:
            continue
    return None


def _is_low_ram_env() -> bool:
    limit_mb = _container_memory_limit_mb()
    return limit_mb is not None and limit_mb < 1200


# Adaptive concurrency semaphore: 1 slot on 512MB Render Free, 3 parallel slots on 16GB HF Spaces / VPS
_SOFFICE_SEM = threading.Semaphore(1 if _is_low_ram_env() else 3)


def detect_engine() -> str:
    if shutil.which("soffice"):
        if _is_low_ram_env():
            return "LibreOffice (Tiết kiệm RAM · 1 luồng)"
        return "LibreOffice Headless (3 luồng)"
    if platform.system() == "Windows":
        return "Microsoft Word COM"
    return "Pure Python"


def _render_pdf_pages(pdf_path: Path, pages_dir: Path, dpi: int = 130) -> List[str]:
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
    Updates TOC page numbers in docx_path whenever Word COM or full-RAM LibreOffice UNO
    is available, exports pdf_path, and renders page PNGs into pages_dir.
    """
    soffice = shutil.which("soffice")
    toc_updated = False
    engine = "Pure Python"
    low_ram = _is_low_ram_env()

    if soffice:
        with _SOFFICE_SEM:
            gc.collect()
            uno_ok = False

            if not low_ram:
                lo_script = APP_DIR / "lo_update_toc.py"
                py_candidates = []
                if Path("/usr/bin/python3").exists():
                    py_candidates.append("/usr/bin/python3")
                py_candidates.append(sys.executable)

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
                prof = Path(tempfile.gettempdir()) / f"lo_cli_{uuid.uuid4().hex[:8]}"
                try:
                    env = os.environ.copy()
                    env.setdefault("SAL_USE_VCLPLUGIN", "svp")
                    env.setdefault("MALLOC_ARENA_MAX", "2")
                    res = subprocess.run(
                        [
                            soffice,
                            "--headless",
                            "--norestore",
                            "--nodefault",
                            "--nofirststartwizard",
                            "--nolockcheck",
                            f"-env:UserInstallation=file://{prof.as_posix()}",
                            "--convert-to",
                            "pdf",
                            "--outdir",
                            str(pdf_path.parent),
                            str(docx_path),
                        ],
                        capture_output=True,
                        text=True,
                        env=env,
                        timeout=90,
                    )
                    generated_pdf = pdf_path.parent / (docx_path.stem + ".pdf")
                    if res.returncode == 0 and generated_pdf.exists():
                        if generated_pdf != pdf_path:
                            shutil.move(str(generated_pdf), str(pdf_path))
                        engine = "LibreOffice PDF"
                except Exception:
                    pass
                finally:
                    shutil.rmtree(prof, ignore_errors=True)

    # Windows local fallback via Microsoft Word 365 COM
    if not pdf_path.exists() and platform.system() == "Windows":
        ps_script = APP_DIR / "word_com_update.ps1"
        try:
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
        except Exception:
            pass

    if pdf_path.exists():
        try:
            dpi = 105 if low_ram else 130
            page_files = _render_pdf_pages(pdf_path, pages_dir, dpi=dpi)
            return engine, toc_updated, len(page_files), page_files
        except Exception:
            pass

    return engine, toc_updated, 0, []
