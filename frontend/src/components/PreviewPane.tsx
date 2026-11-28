import React, { useState } from "react";
import {
  DownloadSimple,
  FilePdf,
  FileDoc,
  CheckCircle,
  MagnifyingGlassPlus,
  MagnifyingGlassMinus,
  Info,
} from "@phosphor-icons/react";
import { FormatResponse } from "../types";

interface PreviewPaneProps {
  result: FormatResponse | null;
  formatting: boolean;
}

export const PreviewPane: React.FC<PreviewPaneProps> = ({ result, formatting }) => {
  const [zoom, setZoom] = useState<number>(100);
  const [cacheBust] = useState<number>(() => Date.now());

  if (formatting) {
    return (
      <div className="flex min-h-[480px] flex-col items-center justify-center rounded-xl border border-border bg-surface p-8 text-center">
        <div className="mb-3 h-10 w-10 animate-spin rounded-full border-4 border-primary-soft border-t-primary" />
        <h3 className="text-base font-bold text-ink">Đang chuẩn hóa &amp; kết xuất trang in...</h3>
        <p className="mt-1 max-w-sm text-xs text-ink-muted">
          Hệ thống đang áp dụng lề giấy, giãn dòng, dọn bảng biểu, cập nhật số trang Mục lục và dựng bản xem trước PDF.
        </p>
      </div>
    );
  }

  if (!result) {
    return (
      <div className="flex min-h-[480px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-surface p-8 text-center">
        <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full border border-border bg-canvas text-primary">
          <FileDoc size={24} weight="duotone" aria-hidden="true" />
        </div>
        <h3 className="text-base font-bold text-ink">Bản xem trước sau định dạng sẽ hiện tại đây</h3>
        <p className="mt-1.5 max-w-md text-sm text-ink-muted">
          Sau khi chọn thông số và duyệt cây đề mục, bấm nút{" "}
          <span className="font-bold text-primary">&ldquo;Định dạng &amp; Xem trước&rdquo;</span> để kiểm tra từng trang trước khi tải về.
        </p>
      </div>
    );
  }

  const statBadges = [
    { label: "Đề mục TOC", value: result.stats.toc_headings_applied },
    { label: "Dòng trống đã xóa", value: result.stats.blank_paragraphs_removed },
    { label: "Highlight/Màu đã dọn", value: result.stats.highlights_removed + result.stats.colors_normalized },
    { label: "Bảng đã co lề", value: result.stats.tables_fitted },
  ];

  return (
    <div className="space-y-3">
      {/* Action + Summary Card */}
      <div className="rounded-xl border border-border bg-surface p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-100 text-emerald-700">
              <CheckCircle size={20} weight="bold" aria-hidden="true" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-ink">
                Hoàn tất định dạng · {result.total_pages > 0 ? `${result.total_pages} trang` : "Đã xuất .docx"}
              </h3>
              <p className="text-xs text-ink-muted">
                Bộ xử lý: <span className="font-medium text-ink-body">{result.engine}</span>
                {result.toc_updated ? " · Đã cập nhật số trang Mục lục" : ""}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <a
              href={result.download_docx_url}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 text-xs font-bold text-white transition-colors hover:bg-primary-hover"
            >
              <DownloadSimple size={16} weight="bold" aria-hidden="true" />
              Tải file Word (.docx)
            </a>
            {result.download_pdf_url && (
              <a
                href={result.download_pdf_url}
                className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-border bg-surface px-3 py-2 text-xs font-semibold text-ink-body transition-colors hover:bg-surface-muted"
              >
                <FilePdf size={16} weight="bold" className="text-red-600" aria-hidden="true" />
                Tải PDF
              </a>
            )}
          </div>
        </div>

        {/* Stat pills */}
        <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
          {statBadges.map((b) => (
            <div key={b.label} className="rounded-lg border border-border bg-canvas px-2.5 py-1.5">
              <div className="text-[11px] text-ink-muted">{b.label}</div>
              <div className="font-mono text-sm font-bold text-ink tabular-nums">{b.value}</div>
            </div>
          ))}
        </div>

        {!result.toc_updated && (
          <div className="mt-2.5 flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
            <Info size={15} weight="bold" className="mt-0.5 shrink-0" aria-hidden="true" />
            <span>
              Máy chủ hiện chưa có LibreOffice/Word để tính trước số trang. File <span className="font-mono font-semibold">.docx</span> đã gắn sẵn cờ cập nhật tự động: khi mở bằng Microsoft Word bạn chỉ cần bấm <b>Yes</b> để hiện đủ số trang Mục lục.
            </span>
          </div>
        )}
      </div>

      {/* Rendered Pages Viewer */}
      {result.page_urls.length > 0 && (
        <div className="rounded-xl border border-border bg-slate-200/70">
          <div className="flex items-center justify-between border-b border-border bg-surface px-4 py-2 rounded-t-xl">
            <span className="text-xs font-semibold text-ink-body">
              Xem trước bản in ({result.page_urls.length} trang)
            </span>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => setZoom((z) => Math.max(60, z - 15))}
                aria-label="Thu nhỏ trang xem trước"
                className="cursor-pointer rounded border border-border bg-canvas p-1 text-ink-body hover:bg-surface-muted"
              >
                <MagnifyingGlassMinus size={14} aria-hidden="true" />
              </button>
              <span className="w-12 text-center font-mono text-xs font-semibold text-ink tabular-nums">
                {zoom}%
              </span>
              <button
                type="button"
                onClick={() => setZoom((z) => Math.min(140, z + 15))}
                aria-label="Phóng to trang xem trước"
                className="cursor-pointer rounded border border-border bg-canvas p-1 text-ink-body hover:bg-surface-muted"
              >
                <MagnifyingGlassPlus size={14} aria-hidden="true" />
              </button>
            </div>
          </div>

          <div className="max-h-[680px] overflow-y-auto p-4 space-y-5 doc-scroll">
            {result.page_urls.map((url, i) => (
              <div key={`${url}-${cacheBust}`} className="flex flex-col items-center">
                <div
                  className="overflow-hidden rounded border border-slate-300 bg-white transition-all"
                  style={{ width: `${zoom}%`, maxWidth: "840px" }}
                >
                  <img
                    src={`${url}?t=${Date.now()}`}
                    alt={`Trang ${i + 1}`}
                    loading="lazy"
                    className="block w-full h-auto"
                  />
                </div>
                <span className="mt-1.5 font-mono text-[11px] font-medium text-slate-600 tabular-nums">
                  Trang {i + 1} / {result.page_urls.length}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
