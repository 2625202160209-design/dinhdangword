# -*- coding: utf-8 -*-
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .analyzer import analyze_docx
from .converter import detect_engine, update_toc_and_export_pdf
from .formatter import format_docx
from .models import AnalyzeResponse, FormatRequest, FormatResponse
from .sample_doc import create_sample_job
from .storage import (
    TTL_SECONDS,
    ascii_slug,
    cleanup_loop,
    create_job,
    delete_job,
    get_job_dir,
    get_job_meta,
    touch_job,
)

MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(cleanup_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="DocForm Studio API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "engine": detect_engine(),
        "ttl_seconds": TTL_SECONDS,
    }


@app.post("/api/sample", response_model=AnalyzeResponse)
def load_sample():
    job_id, raw_path = create_sample_job()
    meta = get_job_meta(job_id)
    return analyze_docx(job_id, meta["filename"], raw_path)


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def upload_and_analyze(file: UploadFile = File(...)):
    fname = file.filename or "tai_lieu.docx"
    if not fname.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Chỉ hỗ trợ định dạng file .docx (Word 2007 trở lên).")

    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="File tải lên đang rỗng.")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Dung lượng file vượt quá giới hạn 20 MB.")

    # Quick PK zip signature validation
    if not raw_bytes.startswith(b"PK"):
        raise HTTPException(status_code=400, detail="File không đúng cấu trúc .docx hợp lệ.")

    job_id, raw_path = create_job(fname, raw_bytes)
    meta = get_job_meta(job_id)
    try:
        return analyze_docx(job_id, meta["filename"], raw_path)
    except Exception as exc:
        delete_job(job_id)
        raise HTTPException(status_code=400, detail=f"Không thể đọc nội dung file Word: {exc}")


@app.post("/api/format", response_model=FormatResponse)
def format_document(req: FormatRequest):
    job_dir = get_job_dir(req.job_id)
    meta = get_job_meta(req.job_id)
    if not job_dir or not meta:
        raise HTTPException(status_code=404, detail="Phiên làm việc đã hết hạn hoặc không tồn tại. Vui lòng tải lại file.")

    raw_path = job_dir / "raw.docx"
    out_docx = job_dir / "formatted.docx"
    out_pdf = job_dir / "preview.pdf"
    pages_dir = job_dir / "pages"
    pages_dir.mkdir(exist_ok=True)

    if out_pdf.exists():
        out_pdf.unlink()

    try:
        stats = format_docx(raw_path, out_docx, req.config)
        engine, toc_updated, total_pages, page_files = update_toc_and_export_pdf(out_docx, out_pdf, pages_dir)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Lỗi khi xử lý định dạng tài liệu: {exc}")

    touch_job(req.job_id)

    base_stem = Path(meta["filename"]).stem
    page_urls = [f"/api/jobs/{req.job_id}/pages/{pf}" for pf in page_files]

    return FormatResponse(
        job_id=req.job_id,
        filename=f"{base_stem}_DaDinhDang.docx",
        total_pages=total_pages,
        engine=engine,
        toc_updated=toc_updated,
        stats=stats,
        page_urls=page_urls,
        download_docx_url=f"/api/jobs/{req.job_id}/download/docx",
        download_pdf_url=f"/api/jobs/{req.job_id}/download/pdf" if out_pdf.exists() else "",
    )


@app.get("/api/jobs/{job_id}/download/{fmt}")
def download_output(job_id: str, fmt: str):
    job_dir = get_job_dir(job_id)
    meta = get_job_meta(job_id)
    if not job_dir or not meta:
        raise HTTPException(status_code=404, detail="File đã tự động xóa sau 15 phút hoặc không tồn tại.")

    stem = Path(meta["filename"]).stem
    slug = ascii_slug(stem)

    if fmt == "docx":
        target = job_dir / "formatted.docx"
        if not target.exists():
            raise HTTPException(status_code=404, detail="Chưa có file .docx đã định dạng.")
        dl_name = f"{stem}_DaDinhDang.docx"
        dl_ascii = f"{slug}_DaDinhDang.docx"
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif fmt == "pdf":
        target = job_dir / "preview.pdf"
        if not target.exists():
            raise HTTPException(status_code=404, detail="Chưa có bản xuất PDF.")
        dl_name = f"{stem}_DaDinhDang.pdf"
        dl_ascii = f"{slug}_DaDinhDang.pdf"
        media_type = "application/pdf"
    else:
        raise HTTPException(status_code=400, detail="Định dạng tải xuống không hợp lệ.")

    headers = {
        "Content-Disposition": f'attachment; filename="{dl_ascii}"; filename*=UTF-8\'\'{quote(dl_name)}'
    }
    return FileResponse(path=str(target), media_type=media_type, headers=headers)


@app.get("/api/jobs/{job_id}/pages/{page_file}")
def get_page_image(job_id: str, page_file: str):
    job_dir = get_job_dir(job_id)
    if not job_dir:
        raise HTTPException(status_code=404, detail="Phiên làm việc đã hết hạn.")
    if "/" in page_file or "\\" in page_file or not page_file.endswith(".png"):
        raise HTTPException(status_code=400, detail="Tên trang không hợp lệ.")
    target = job_dir / "pages" / page_file
    if not target.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy ảnh trang.")
    return FileResponse(path=str(target), media_type="image/png", headers={"Cache-Control": "no-store"})


@app.delete("/api/jobs/{job_id}")
def remove_job_now(job_id: str):
    removed = delete_job(job_id)
    return JSONResponse({"deleted": removed})


# Serve built React SPA when present (both locally after npm build and in Docker)
if STATIC_DIR.is_dir():
    assets_dir = STATIC_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = STATIC_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        index_html = STATIC_DIR / "index.html"
        if index_html.is_file():
            return FileResponse(str(index_html))
        raise HTTPException(status_code=404, detail="Frontend chưa được build")
