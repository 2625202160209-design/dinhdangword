# DocForm Studio — Web tự động định dạng file Word (.docx)

Ứng dụng web cho phép tải lên tài liệu Word thô (`.docx`), tùy chỉnh lề 4 phía, khổ giấy, phông chữ, giãn dòng, căn đều Justify, dọn dẹp lỗi copy-paste, duyệt lại cây đề mục `H1 / H2 / H3` và xuất ra file `.docx` đã định dạng chuẩn kèm bản xem trước `.pdf` với Mục lục tự động.

---

## 1. Đẩy code lên GitHub

### Cách 1: Không cần cài Git (Upload trực tiếp)
1. Tạo repository mới trên GitHub (ví dụ `docform-studio`).
2. Giải nén file `word-auto-formatter-github.zip` (hoặc kéo toàn bộ thư mục gốc trừ `node_modules/`, `__pycache__/`, `backend/static/` vào trang **Add file → Upload files** trên GitHub).

### Cách 2: Dùng Git trên máy (nếu cài `Git` + `GitHub CLI`)
```powershell
winget install Git.Git GitHub.cli
# Mở terminal mới trong thư mục word-auto-formatter:
git init
git add .
git commit -m "Initial DocForm Studio"
gh auth login
gh repo create docform-studio --public --source=. --remote=origin --push
```

---

## 2. Deploy miễn phí lên mạng

### Phương án A: Render (Free Docker — kết nối GitHub 1 bước)
1. Vào [render.com](https://render.com) → **New +** → **Blueprint** (hoặc **Web Service**).
2. Chọn repository `docform-studio` trên GitHub.
3. Render tự đọc `render.yaml` (`plan: free`) + `Dockerfile`, build container và cấp sẵn tên miền HTTPS miễn phí dạng `https://docform-word-formatter.onrender.com`.

### Phương án B: Hugging Face Spaces (Free 16 GB RAM — chạy LibreOffice mượt)
1. Tạo Space mới trên Hugging Face chọn SDK **Docker (Blank)**, tải toàn bộ file trong gói repo lên.
2. Thêm biến môi trường `PORT=7860` trong phần *Settings → Variables and secrets* của Space.
3. Truy cập ngay qua tên miền `https://<username>-<space-name>.hf.space`.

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
