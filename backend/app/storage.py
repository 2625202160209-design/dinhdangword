# -*- coding: utf-8 -*-
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import tempfile
import time
import unicodedata
import uuid
from pathlib import Path
from typing import Optional

TTL_SECONDS = 900  # 15 minutes
BASE_DIR = Path(tempfile.gettempdir()) / "docform_jobs"
BASE_DIR.mkdir(parents=True, exist_ok=True)


def sanitize_filename(name: str) -> str:
    stem = Path(name or "tai_lieu").stem
    # Keep Unicode Vietnamese safe for internal storage while avoiding path traversal
    cleaned = re.sub(r'[\\/:*?"<>|\r\n]+', "_", stem).strip(" .")
    return cleaned or "tai_lieu"


def ascii_slug(name: str) -> str:
    stem = sanitize_filename(name)
    norm = unicodedata.normalize("NFKD", stem)
    ascii_only = "".join(c for c in norm if not unicodedata.combining(c))
    ascii_only = ascii_only.replace("đ", "d").replace("Đ", "D")
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", ascii_only).strip("_")
    return slug or "tai_lieu"


def create_job(original_filename: str, raw_bytes: bytes) -> tuple[str, Path]:
    job_id = uuid.uuid4().hex[:16]
    job_dir = BASE_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    (job_dir / "pages").mkdir(exist_ok=True)

    safe_name = sanitize_filename(original_filename) + ".docx"
    raw_path = job_dir / "raw.docx"
    raw_path.write_bytes(raw_bytes)

    meta = {
        "job_id": job_id,
        "filename": safe_name,
        "created_at": time.time(),
    }
    (job_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return job_id, raw_path


def get_job_dir(job_id: str) -> Optional[Path]:
    if not re.fullmatch(r"[a-f0-9]{16}", job_id or ""):
        return None
    job_dir = BASE_DIR / job_id
    if not job_dir.is_dir():
        return None
    meta_file = job_dir / "meta.json"
    if meta_file.exists():
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            if time.time() - float(meta.get("created_at", 0)) > TTL_SECONDS:
                shutil.rmtree(job_dir, ignore_errors=True)
                return None
            # Touch activity timestamp slightly only on read? Better keep strict 15m TTL or refresh on format
        except Exception:
            pass
    return job_dir


def get_job_meta(job_id: str) -> Optional[dict]:
    job_dir = get_job_dir(job_id)
    if not job_dir:
        return None
    meta_file = job_dir / "meta.json"
    if not meta_file.exists():
        return None
    return json.loads(meta_file.read_text(encoding="utf-8"))


def touch_job(job_id: str) -> None:
    job_dir = get_job_dir(job_id)
    if not job_dir:
        return
    meta_file = job_dir / "meta.json"
    if meta_file.exists():
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        meta["created_at"] = time.time()
        meta_file.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")


def delete_job(job_id: str) -> bool:
    if not re.fullmatch(r"[a-f0-9]{16}", job_id or ""):
        return False
    job_dir = BASE_DIR / job_id
    if job_dir.is_dir():
        shutil.rmtree(job_dir, ignore_errors=True)
        return True
    return False


def cleanup_expired_jobs() -> int:
    removed = 0
    now = time.time()
    if not BASE_DIR.exists():
        return 0
    for child in BASE_DIR.iterdir():
        if not child.is_dir():
            continue
        meta_file = child / "meta.json"
        expired = False
        if meta_file.exists():
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
                if now - float(meta.get("created_at", 0)) > TTL_SECONDS:
                    expired = True
            except Exception:
                expired = True
        else:
            if now - child.stat().st_mtime > TTL_SECONDS:
                expired = True
        if expired:
            shutil.rmtree(child, ignore_errors=True)
            removed += 1
    return removed


async def cleanup_loop() -> None:
    while True:
        try:
            cleanup_expired_jobs()
        except Exception:
            pass
        await asyncio.sleep(60)
