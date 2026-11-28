# -*- coding: utf-8 -*-
from __future__ import annotations

import io
import zipfile
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls
from PIL import Image, ImageDraw

from .storage import create_job


def _make_sample_diagram_png() -> bytes:
    img = Image.new("RGB", (900, 320), (248, 250, 252))
    draw = ImageDraw.Draw(img)
    boxes = [
        (40, 100, 240, 220, (236, 253, 245), (5, 150, 105), "Cam bien\nXH1J + MQ-2"),
        (330, 100, 560, 220, (239, 246, 255), (37, 99, 235), "Bo xu ly trung tam\nArduino Uno R3"),
        (650, 100, 860, 220, (255, 247, 237), (234, 88, 12), "Co cau chap hanh\nQuat hut + Coi + LED"),
    ]
    for x1, y1, x2, y2, fc, ec, lbl in boxes:
        draw.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=fc, outline=ec, width=3)
        draw.text((x1 + 22, y1 + 42), lbl, fill=(15, 23, 42))
    draw.line([(240, 160), (330, 160)], fill=(51, 65, 85), width=3)
    draw.line([(560, 160), (650, 160)], fill=(51, 65, 85), width=3)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def build_sample_raw_docx() -> bytes:
    """
    Create a realistic messy 'raw' essay .docx:
    - Cover page followed by a section break
    - Inconsistent fonts (Calibri, Arial, Verdana), stray yellow highlights, red/blue text
    - Extra blank lines, unstyled plain-text headings (CHƯƠNG 1, 1.1., 1.1.1.)
    - Wide table overflowing A4 margins, left-aligned image + unlinked caption
    """
    doc = Document()

    sec0 = doc.sections[0]
    sec0.page_width = Cm(21.0)
    sec0.page_height = Cm(29.7)
    sec0.top_margin = Cm(2.5)
    sec0.bottom_margin = Cm(2.5)
    sec0.left_margin = Cm(3.0)
    sec0.right_margin = Cm(2.0)

    # Cover Page
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("TRƯỜNG ĐẠI HỌC THỦ DẦU MỘT\nVIỆN KỸ THUẬT CÔNG NGHỆ")
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)

    doc.add_paragraph("")
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rt = p_title.add_run("BÁO CÁO TIỂU LUẬN THỬ NGHIỆM (BẢN THÔ CHƯA ĐỊNH DẠNG)")
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(16)

    p_topic = doc.add_paragraph()
    p_topic.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rtop = p_topic.add_run("ĐỀ TÀI: MÔ HÌNH CẢNH BÁO CHÁY, RÒ RỈ KHÍ GAS VÀ TỰ ĐỘNG HÚT KHÓI")
    rtop.bold = True
    rtop.font.name = "Times New Roman"
    rtop.font.size = Pt(14)

    doc.add_paragraph("")
    tbl_cov = doc.add_table(rows=4, cols=2)
    tbl_cov.style = "Table Grid"
    tbl_cov.alignment = WD_TABLE_ALIGNMENT.CENTER
    cov_data = [
        ("Nhóm thực hiện", "Nhóm 17 - Lớp D26DKTD04"),
        ("Sinh viên đại diện", "Vũ Đức Thái - 2625202160209"),
        ("Giảng viên hướng dẫn", "TS. Hồ Đức Chung"),
        ("Thời gian", "TP. Hồ Chí Minh, tháng 11/2026"),
    ]
    for idx, (k, v) in enumerate(cov_data):
        tbl_cov.rows[idx].cells[0].text = k
        tbl_cov.rows[idx].cells[1].text = v

    doc.add_section()  # End of cover section

    # Messy Front Matter & Body (all Normal, no Heading 1/2/3 assigned!)
    def add_messy(text, font="Calibri", size=11, bold=False, color=None, highlight=False, align=WD_ALIGN_PARAGRAPH.LEFT):
        para = doc.add_paragraph()
        para.alignment = align
        para.paragraph_format.line_spacing = 1.0
        para.paragraph_format.space_after = Pt(0)
        run = para.add_run(text)
        run.font.name = font
        run.font.size = Pt(size)
        run.bold = bold
        if color:
            run.font.color.rgb = RGBColor(*color)
        if highlight:
            rPr = run._r.get_or_add_rPr()
            hl = OxmlElement("w:highlight")
            hl.set(qn("w:val"), "yellow")
            rPr.append(hl)
        return para

    add_messy("TÓM TẮT", font="Arial", size=13, bold=True)
    add_messy("")
    add_messy(
        "Sự cố cháy nổ dân dụng thường phát sinh bất ngờ từ sơ suất sinh hoạt như quên khóa van gas hoặc chập điện trong không gian kín. "
        "Bản nháp này tổng hợp nhanh mô hình cảnh báo cháy, rò rỉ khí gas và tự động hút khói dùng Arduino Uno R3 để minh họa khả năng "
        "tự động chuẩn hóa định dạng Word, gỡ màu thừa, co bảng biểu và sinh mục lục tự động.",
        font="Calibri", size=11, color=(30, 64, 175), highlight=True,
    )
    add_messy("")
    add_messy("")

    add_messy("CHƯƠNG 1. GIỚI THIỆU", font="Arial", size=14, bold=True, color=(185, 28, 28))
    add_messy("")
    add_messy("1.1. Thực trạng cháy nổ dân dụng", font="Verdana", size=12, bold=True)
    add_messy(
        "Trong sinh hoạt hằng ngày tại hộ gia đình và phòng trọ, việc tích tụ khói độc diễn ra rất nhanh trước khi ngọn lửa bùng lớn. "
        "Những phương pháp thủ công phụ thuộc hoàn toàn vào con người nên phát hiện trễ, thiếu còi cảnh báo đủ lớn và không có cơ cấu hút khói kịp thời.",
        font="Calibri", size=11,
    )
    add_messy("")
    add_messy("1.2. Mục tiêu của mô hình thử nghiệm", font="Calibri", size=12, bold=True, highlight=True)
    add_messy(
        "Hệ thống giám sát liên tục dấu hiệu ngọn lửa qua cảm biến hồng ngoại và nồng độ khí dễ cháy qua cảm biến MQ-2. "
        "Khi vượt ngưỡng cài đặt, rơ-le kích hoạt quạt hút dùng nguồn riêng đồng thời bật đèn đỏ và còi báo động.",
        font="Arial", size=12, color=(55, 65, 81),
    )

    add_messy("")
    add_messy("CHƯƠNG 2. THIẾT KẾ VÀ KẾT QUẢ THỬ NGHIỆM", font="Calibri", size=14, bold=True)
    add_messy("2.1. Kiến trúc khối phần cứng", font="Calibri", size=12, bold=True)
    add_messy(
        "Phần cứng chia làm ba khối gồm khối cảm biến đầu vào, khối xử lý trung tâm Arduino Uno R3 và khối chấp hành. "
        "Cách tách riêng nguồn cho quạt hút giúp vi điều khiển hoạt động ổn định, không bị sụt áp khi đóng ngắt tải.",
        font="Calibri", size=11,
    )
    add_messy("2.1.1. Danh mục các linh kiện chính", font="Calibri", size=11, bold=True)

    # Deliberately oversized table (> 16 cm width) to prove auto-fit
    tbl = doc.add_table(rows=4, cols=3)
    tbl.style = "Table Grid"
    wide_widths = [Cm(2.5), Cm(7.5), Cm(10.0)]  # 20 cm > 16 cm printable A4!
    rows_txt = [
        ("STT", "Tên linh kiện", "Vai trò trong mô hình"),
        ("01", "Arduino Uno R3", "Thu thập tín hiệu cảm biến và điều khiển theo mức ưu tiên."),
        ("02", "Cảm biến lửa & MQ-2", "Phát hiện bức xạ ngọn lửa và nồng độ khói, khí gas."),
        ("03", "Module Relay & Quạt hút", "Đóng ngắt nguồn riêng cho quạt hút khói hoạt động ổn định."),
    ]
    for r_i, row in enumerate(rows_txt):
        for c_i, val in enumerate(row):
            cell = tbl.rows[r_i].cells[c_i]
            cell.width = wide_widths[c_i]
            cell.paragraphs[0].text = val
            for run in cell.paragraphs[0].runs:
                run.font.name = "Calibri"
                run.font.size = Pt(10.5)

    add_messy("")
    add_messy("Hình 2.1. Sơ đồ khối kiến trúc tổng quan (dữ liệu thô lệch trái).", font="Calibri", size=11)
    pic_p = doc.add_paragraph()
    pic_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pic_p.add_run().add_picture(io.BytesIO(_make_sample_diagram_png()), width=Inches(5.6))

    add_messy("")
    add_messy("CHƯƠNG 3. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", font="Arial", size=14, bold=True)
    add_messy("3.1. Kết luận", font="Calibri", size=12, bold=True)
    add_messy(
        "Mô hình đáp ứng tốt yêu cầu báo động sớm và hút khói tự động kèm khoảng chờ ổn định 4 giây sau khi hết nguy hiểm, "
        "tạo nền tảng để nâng cấp sang mạch in PCB cố định và giám sát từ xa.",
        font="Calibri", size=11,
    )
    add_messy("")
    add_messy("TÀI LIỆU THAM KHẢO", font="Arial", size=14, bold=True)
    add_messy("1. Nguyễn Thị Phương Hà và Huỳnh Thái Hoàng, Lý thuyết Điều khiển tự động, NXB ĐHQG TP.HCM, 2018.", font="Calibri", size=11)
    add_messy("2. Arduino S.r.l., Arduino Uno R3 Technical Specifications, 2024.", font="Calibri", size=11)

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def create_sample_job():
    raw_bytes = build_sample_raw_docx()
    return create_job("BaoCao_BanTho_Mau.docx", raw_bytes)
