import React, { useState } from "react";
import { CaretDown, SlidersHorizontal } from "@phosphor-icons/react";
import { AlignmentType, FormatConfig, HeadingStyleConfig } from "../types";

interface AdvancedSettingsProps {
  config: FormatConfig;
  hasCoverDetected: boolean;
  onUpdate: <K extends keyof FormatConfig>(key: K, val: FormatConfig[K]) => void;
  onUpdateHeading: (key: "h1" | "h2" | "h3", val: HeadingStyleConfig) => void;
}

export const AdvancedSettings: React.FC<AdvancedSettingsProps> = ({
  config,
  hasCoverDetected,
  onUpdate,
  onUpdateHeading,
}) => {
  const [open, setOpen] = useState(false);

  const renderHeadingRow = (key: "h1" | "h2" | "h3", label: string) => {
    const h = config[key];
    return (
      <div key={key} className="rounded-lg border border-border bg-canvas p-2.5 space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="font-mono text-xs font-bold text-primary">{label}</span>
          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <label className="inline-flex cursor-pointer items-center gap-1">
              <input
                type="checkbox"
                checked={h.bold}
                onChange={(e) => onUpdateHeading(key, { ...h, bold: e.target.checked })}
                className="accent-teal-700"
              />
              Đậm
            </label>
            <label className="inline-flex cursor-pointer items-center gap-1">
              <input
                type="checkbox"
                checked={h.italic}
                onChange={(e) => onUpdateHeading(key, { ...h, italic: e.target.checked })}
                className="accent-teal-700"
              />
              Nghiêng
            </label>
            <label className="inline-flex cursor-pointer items-center gap-1">
              <input
                type="checkbox"
                checked={h.all_caps}
                onChange={(e) => onUpdateHeading(key, { ...h, all_caps: e.target.checked })}
                className="accent-teal-700"
              />
              IN HOA
            </label>
            {key === "h1" && (
              <label className="inline-flex cursor-pointer items-center gap-1">
                <input
                  type="checkbox"
                  checked={h.page_break_before}
                  onChange={(e) => onUpdateHeading(key, { ...h, page_break_before: e.target.checked })}
                  className="accent-teal-700"
                />
                Sang trang mới
              </label>
            )}
          </div>
        </div>

        <div className="grid grid-cols-4 gap-2">
          <div>
            <label htmlFor={`${key}-size`} className="mb-0.5 block text-[10px] text-ink-muted">
              Cỡ (pt)
            </label>
            <input
              id={`${key}-size`}
              type="number"
              min="10"
              max="28"
              step="0.5"
              value={h.font_size_pt}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (!Number.isNaN(v)) onUpdateHeading(key, { ...h, font_size_pt: Math.min(28, Math.max(10, v)) });
              }}
              className="w-full rounded border border-border bg-surface px-1.5 py-1 font-mono text-xs font-semibold tabular-nums"
            />
          </div>
          <div>
            <label htmlFor={`${key}-align`} className="mb-0.5 block text-[10px] text-ink-muted">
              Căn lề
            </label>
            <select
              id={`${key}-align`}
              value={h.align}
              onChange={(e) => onUpdateHeading(key, { ...h, align: e.target.value as AlignmentType })}
              className="w-full cursor-pointer rounded border border-border bg-surface px-1 py-1 text-xs"
            >
              <option value="left">Trái</option>
              <option value="center">Giữa</option>
              <option value="right">Phải</option>
              <option value="justify">Đều</option>
            </select>
          </div>
          <div>
            <label htmlFor={`${key}-sb`} className="mb-0.5 block text-[10px] text-ink-muted">
              Trước (pt)
            </label>
            <input
              id={`${key}-sb`}
              type="number"
              min="0"
              max="48"
              step="1"
              value={h.space_before_pt}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (!Number.isNaN(v)) onUpdateHeading(key, { ...h, space_before_pt: Math.max(0, v) });
              }}
              className="w-full rounded border border-border bg-surface px-1.5 py-1 font-mono text-xs tabular-nums"
            />
          </div>
          <div>
            <label htmlFor={`${key}-sa`} className="mb-0.5 block text-[10px] text-ink-muted">
              Sau (pt)
            </label>
            <input
              id={`${key}-sa`}
              type="number"
              min="0"
              max="48"
              step="1"
              value={h.space_after_pt}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (!Number.isNaN(v)) onUpdateHeading(key, { ...h, space_after_pt: Math.max(0, v) });
              }}
              className="w-full rounded border border-border bg-surface px-1.5 py-1 font-mono text-xs tabular-nums"
            />
          </div>
        </div>
      </div>
    );
  };

  return (
    <section className="rounded-xl border border-border bg-surface">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        className="flex w-full cursor-pointer items-center justify-between px-4 py-3 text-left transition-colors hover:bg-canvas rounded-xl"
      >
        <div className="flex items-center gap-2">
          <SlidersHorizontal size={16} weight="bold" className="text-primary" aria-hidden="true" />
          <span className="text-sm font-bold text-ink">Tùy chỉnh nâng cao (Bìa, La Mã, H1–H3)</span>
        </div>
        <CaretDown
          size={16}
          weight="bold"
          className={`text-ink-muted transition-transform ${open ? "rotate-180" : ""}`}
          aria-hidden="true"
        />
      </button>

      {open && (
        <div className="border-t border-border p-4 space-y-3">
          {/* Cover & Section Pagination */}
          <div className="space-y-2 rounded-lg border border-border bg-canvas p-3">
            <div className="flex items-center justify-between">
              <label htmlFor="keep-cover" className="cursor-pointer text-xs font-semibold text-ink">
                Giữ nguyên trang bìa có sẵn {hasCoverDetected ? "(Đã phát hiện)" : ""}
              </label>
              <input
                id="keep-cover"
                type="checkbox"
                checked={config.keep_cover_page}
                onChange={(e) => onUpdate("keep_cover_page", e.target.checked)}
                className="h-4 w-4 cursor-pointer accent-teal-700"
              />
            </div>

            {config.keep_cover_page && (
              <div className="flex items-center justify-between pl-2">
                <label htmlFor="no-pg-cover" className="cursor-pointer text-xs text-ink-body">
                  Không đánh số trên trang bìa
                </label>
                <input
                  id="no-pg-cover"
                  type="checkbox"
                  checked={config.no_page_number_on_cover}
                  onChange={(e) => onUpdate("no_page_number_on_cover", e.target.checked)}
                  className="h-4 w-4 cursor-pointer accent-teal-700"
                />
              </div>
            )}

            <div className="flex items-center justify-between">
              <label htmlFor="roman-front" className="cursor-pointer text-xs font-semibold text-ink">
                Đánh số La Mã (i, ii) cho Mục lục → Ả-rập (1, 2) từ Chương 1
              </label>
              <input
                id="roman-front"
                type="checkbox"
                checked={config.roman_front_matter}
                onChange={(e) => onUpdate("roman_front_matter", e.target.checked)}
                className="h-4 w-4 cursor-pointer accent-teal-700"
              />
            </div>

            <div className="flex items-center justify-between">
              <label htmlFor="replace-toc" className="cursor-pointer text-xs font-semibold text-ink">
                Tự thay thế Mục lục cũ (nếu file đã có)
              </label>
              <input
                id="replace-toc"
                type="checkbox"
                checked={config.replace_existing_toc}
                onChange={(e) => onUpdate("replace_existing_toc", e.target.checked)}
                className="h-4 w-4 cursor-pointer accent-teal-700"
              />
            </div>

            <div className="flex items-center justify-between gap-3 pt-1">
              <label htmlFor="toc-title-input" className="text-xs font-semibold text-ink-body shrink-0">
                Tiêu đề Mục lục:
              </label>
              <input
                id="toc-title-input"
                type="text"
                value={config.toc_title}
                onChange={(e) => onUpdate("toc_title", e.target.value)}
                className="w-44 rounded border border-border bg-surface px-2 py-1 text-xs font-semibold text-ink"
              />
            </div>
          </div>

          {/* Detailed H1 / H2 / H3 styles */}
          <div className="space-y-2">
            {renderHeadingRow("h1", "Heading 1 (Chương)")}
            {renderHeadingRow("h2", "Heading 2 (Mục lớn)")}
            {renderHeadingRow("h3", "Heading 3 (Tiểu mục)")}
          </div>
        </div>
      )}
    </section>
  );
};
