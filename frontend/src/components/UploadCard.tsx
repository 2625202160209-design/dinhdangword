import React, { useRef, useState } from "react";
import {
  CloudArrowUp,
  FileText,
  Sparkle,
  Table,
  ImageSquare,
  ListBullets,
  X,
} from "@phosphor-icons/react";
import { AnalyzeResponse } from "../types";

interface UploadCardProps {
  analysis: AnalyzeResponse | null;
  uploading: boolean;
  onUploadFile: (file: File) => void;
  onLoadSample: () => void;
  onClearFile: () => void;
}

export const UploadCard: React.FC<UploadCardProps> = ({
  analysis,
  uploading,
  onUploadFile,
  onLoadSample,
  onClearFile,
}) => {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);

  const handleFiles = (files: FileList | null) => {
    if (!files || files.length === 0) return;
    onUploadFile(files[0]);
  };

  return (
    <section className="rounded-xl border border-border bg-surface p-4">
      <div className="mb-3 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-md bg-primary-soft font-mono text-xs font-bold text-primary">
            1
          </span>
          <h2 className="text-sm font-bold text-ink">Tài liệu Word đầu vào (.docx)</h2>
        </div>

        <button
          type="button"
          onClick={onLoadSample}
          disabled={uploading}
          className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-orange-200 bg-accent-soft px-2.5 py-1 text-xs font-semibold text-orange-800 transition-colors hover:bg-orange-100 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Sparkle size={14} weight="bold" aria-hidden="true" />
          Dùng file thô mẫu
        </button>
      </div>

      <input
        ref={inputRef}
        id="docx-upload-input"
        type="file"
        accept=".docx"
        className="sr-only"
        onChange={(e) => {
          handleFiles(e.target.files);
          e.target.value = "";
        }}
      />

      {!analysis ? (
        <div
          role="button"
          tabIndex={0}
          onClick={() => inputRef.current?.click()}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              inputRef.current?.click();
            }
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            handleFiles(e.dataTransfer.files);
          }}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-4 py-6 text-center transition-colors ${
            dragging
              ? "border-primary bg-primary-soft"
              : "border-slate-300 bg-canvas hover:border-primary/70 hover:bg-primary-soft/40"
          }`}
        >
          <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-full bg-surface text-primary border border-border">
            <CloudArrowUp size={22} weight="duotone" aria-hidden="true" />
          </div>
          <p className="text-sm font-semibold text-ink">
            {uploading ? "Đang phân tích cấu trúc tài liệu..." : "Kéo thả file .docx thô vào đây hoặc bấm để chọn"}
          </p>
          <p className="mt-1 text-xs text-ink-muted">
            Hỗ trợ file Word đến 20 MB · Tự nhận diện đề mục, trang bìa &amp; bảng biểu
          </p>
        </div>
      ) : (
        <div className="rounded-lg border border-teal-200 bg-primary-soft/50 p-3">
          <div className="flex items-start justify-between gap-2">
            <div className="flex min-w-0 items-center gap-2.5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary text-white">
                <FileText size={18} weight="bold" aria-hidden="true" />
              </div>
              <div className="min-w-0">
                <p className="truncate text-sm font-bold text-ink" title={analysis.filename}>
                  {analysis.filename}
                </p>
                <div className="mt-0.5 flex flex-wrap items-center gap-2.5 text-xs text-ink-body">
                  <span className="inline-flex items-center gap-1 font-mono tabular-nums">
                    <ListBullets size={13} aria-hidden="true" />
                    {analysis.paragraph_count} đoạn
                  </span>
                  <span className="inline-flex items-center gap-1 font-mono tabular-nums">
                    <Table size={13} aria-hidden="true" />
                    {analysis.table_count} bảng
                  </span>
                  <span className="inline-flex items-center gap-1 font-mono tabular-nums">
                    <ImageSquare size={13} aria-hidden="true" />
                    {analysis.image_count} ảnh
                  </span>
                </div>
              </div>
            </div>

            <div className="flex shrink-0 items-center gap-1">
              <button
                type="button"
                onClick={() => inputRef.current?.click()}
                className="cursor-pointer rounded-md border border-border bg-surface px-2 py-1 text-xs font-medium text-ink-body hover:bg-surface-muted"
              >
                Đổi file
              </button>
              <button
                type="button"
                onClick={onClearFile}
                aria-label="Xóa file khỏi phiên"
                className="cursor-pointer rounded-md border border-border bg-surface p-1 text-ink-muted hover:border-red-200 hover:bg-red-50 hover:text-red-600"
              >
                <X size={14} aria-hidden="true" />
              </button>
            </div>
          </div>

          {analysis.has_cover_detected && (
            <div className="mt-2.5 rounded-md border border-teal-200/80 bg-surface px-2.5 py-1.5 text-xs text-ink-body">
              <span className="font-semibold text-primary">Phát hiện Trang bìa: </span>
              <span className="text-ink-muted">
                {analysis.cover_preview_snippet || "Trang đầu có bố cục bìa riêng"}
              </span>
            </div>
          )}
        </div>
      )}
    </section>
  );
};
