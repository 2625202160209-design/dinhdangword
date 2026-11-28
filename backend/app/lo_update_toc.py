# -*- coding: utf-8 -*-
"""
Update Table of Contents page numbers inside a .docx and export PDF
using LibreOffice Headless + UNO API (isolated profile per invocation).
"""
import os
import shutil
import socket
import subprocess
import sys
import time
import uuid

import uno
from com.sun.star.beans import PropertyValue


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _prop(name: str, value) -> PropertyValue:
    p = PropertyValue()
    p.Name = name
    p.Value = value
    return p


def main() -> int:
    if len(sys.argv) < 3:
        print("Usage: lo_update_toc.py <docx_path> <pdf_path>", file=sys.stderr)
        return 2

    docx_path = os.path.abspath(sys.argv[1])
    pdf_path = os.path.abspath(sys.argv[2])
    port = _find_free_port()
    profile_dir = f"/tmp/lo_profile_{uuid.uuid4().hex[:10]}"
    os.makedirs(profile_dir, exist_ok=True)

    cmd = [
        "soffice",
        "--headless",
        "--norestore",
        "--invisible",
        "--nodefault",
        "--nofirststartwizard",
        f"-env:UserInstallation=file://{profile_dir}",
        f"--accept=socket,host=127.0.0.1,port={port};urp;StarOffice.ServiceManager",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    desktop = None
    doc = None

    try:
        local_ctx = uno.getComponentContext()
        resolver = local_ctx.ServiceManager.createInstanceWithContext(
            "com.sun.star.bridge.UnoUrlResolver", local_ctx
        )

        ctx = None
        deadline = time.time() + 20.0
        while time.time() < deadline:
            try:
                ctx = resolver.resolve(
                    f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext"
                )
                break
            except Exception:
                time.sleep(0.25)

        if ctx is None:
            raise RuntimeError("Timed out connecting to LibreOffice UNO socket")

        smgr = ctx.ServiceManager
        desktop = smgr.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)

        doc_url = uno.systemPathToFileUrl(docx_path)
        pdf_url = uno.systemPathToFileUrl(pdf_path)

        doc = desktop.loadComponentFromURL(
            doc_url, "_blank", 0, (_prop("Hidden", True),)
        )
        if doc is None:
            raise RuntimeError("Failed to open document in LibreOffice")

        # Update TOC indexes & text fields
        try:
            indexes = doc.getDocumentIndexes()
            for i in range(indexes.getCount()):
                indexes.getByIndex(i).update()
        except Exception:
            pass

        try:
            doc.getTextFields().refresh()
        except Exception:
            pass

        try:
            doc.reformat()
        except Exception:
            pass

        doc.store()
        doc.storeToURL(pdf_url, (_prop("FilterName", "writer_pdf_Export"),))
        doc.close(True)
        doc = None
        print("LO_UNO_OK")
        return 0
    finally:
        if doc is not None:
            try:
                doc.close(True)
            except Exception:
                pass
        if desktop is not None:
            try:
                desktop.terminate()
            except Exception:
                pass
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except Exception:
            proc.kill()
        shutil.rmtree(profile_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
