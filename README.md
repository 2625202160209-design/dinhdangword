---
title: DocForm Studio
emoji: 📄
colorFrom: green
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

# DocForm Studio — Web tự động định dạng file Word (.docx)

Ứng dụng web cho phép tải lên tài liệu Word thô (`.docx`), tùy chỉnh lề 4 phía, khổ giấy, phông chữ, giãn dòng, căn đều Justify, dọn dẹp lỗi copy-paste, duyệt lại cây đề mục `H1 / H2 / H3` và xuất ra file `.docx` đã định dạng chuẩn kèm bản xem trước `.pdf` với Mục lục tự động.

---

## 1. Deploy lên Hugging Face Spaces Free (16 GB RAM · 2 vCPU — Khuyên dùng cho nhiều người)

1. Vào [huggingface.co/new-space](https://huggingface.co/new-space), đặt tên Space (ví dụ `dinhdangword`), chọn **License: MIT**, chọn **Space SDK: Docker** (template **Blank**) rồi bấm **Create Space**.
2. Push thẳng repo từ máy lên Space hoặc cấu hình **Sync từ GitHub** `https://github.com/2625202160209-design/dinhdangword`.
3. Hugging Face Spaces tự đọc YAML ở đầu `README.md` (`sdk: docker`, `app_port: 7860`) và file `Dockerfile`, build xong tự mở web tại `https://<username>-<space-name>.hf.space` với **16 GB RAM miễn phí** hỗ trợ **3 luồng LibreOffice + UNO chạy song song**.

---

## 2. Deploy trên Render Free (512 MB RAM)

1. Nối repo `https://github.com/2625202160209-design/dinhdangword` qua Blueprint (`render.yaml`).
2. Ứng dụng tự phát hiện môi trường RAM thấp (`< 1.2 GB`) để khóa tuần tự 1 luồng LibreOffice, tránh tràn RAM 502 khi nhiều người bấm cùng lúc.

---

## 3. Chạy thử trên máy Windows / Linux
```powershell
cd frontend
npm install
npm run build
cd ..\backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Mở trình duyệt truy cập `http://127.0.0.1:8000`.
