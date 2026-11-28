import React from "react";
import {
  TextAlignJustify,
  TextAlignLeft,
  TextAlignCenter,
  TextAlignRight,
} from "@phosphor-icons/react";
import { AlignmentType, FormatConfig, PageNumPosType, PaperSizeType } from "../types";
import { MarginDiagram } from "./MarginDiagram";

interface BasicSettingsProps {
  config: FormatConfig;
  onUpdate: <K extends keyof FormatConfig>(key: K, val: FormatConfig[K]) => void;
}

const FONT_OPTIONS = [
  "Times New Roman",
  "Arial",
  "Calibri",
  "Cambria",
  "Segoe UI",
  "Tahoma",
];

const LINE_SPACING_CHIPS = [1.0, 1.15, 1.3, 1.5, 2.0];

const ALIGN_OPTIONS: { value: AlignmentType; label: string; Icon: React.ElementType }[] = [
  { value: "justify", label: "Căn đều (Justify)", Icon: TextAlignJustify },
  { value: "left", label: "Căn trái", Icon: TextAlignLeft },
  { value: "center", label: "Căn giữa", Icon: TextAlignCenter },
  { value: "right", label: "Căn phải", Icon: TextAlignRight },
];

export const BasicSettings: React.FC<BasicSettingsProps> = ({ config, onUpdate }) => {
  return (
    <section className="rounded-xl border border-border bg-surface p-4 space-y-4">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-md bg-primary-soft font-mono text-xs font-bold text-primary">
            2
          </span>
          <h2 className="text-sm font-bold text-ink">Thông số trang &amp; Văn bản</h2>
        </div>

        {/* Paper Size */}
        <div className="flex items-center gap-1 rounded-lg border border-border bg-canvas p-0.5">
          {(["A4", "Letter"] as PaperSizeType[]).map((sz) => (
            <button
              key={sz}
              type="button"
              onClick={() => onUpdate("paper_size", sz)}
              className={`cursor-pointer rounded-md px-2.5 py-1 font-mono text-xs font-semibold transition-colors ${
                config.paper_size === sz
                  ? "bg-primary text-white"
                  : "text-ink-muted hover:text-ink"
              }`}
            >
              {sz}
            </button>
          ))}
        </div>
      </div>

      {/* Interactive 4-Margin Box */}
      <MarginDiagram
        top={config.margin_top_cm}
        bottom={config.margin_bottom_cm}
        left={config.margin_left_cm}
        right={config.margin_right_cm}
        paperSize={config.paper_size}
        onChange={(field, val) => onUpdate(field, val)}
      />

      {/* Font Family & Size */}
      <div className="grid grid-cols-3 gap-3">
        <div className="col-span-2">
          <label htmlFor="font-name" className="mb-1 block text-xs font-semibold text-ink-body">
            Phông chữ (Font)
          </label>
          <select
            id="font-name"
            value={config.font_name}
            onChange={(e) => onUpdate("font_name", e.target.value)}
            className="w-full cursor-pointer rounded-lg border border-border bg-surface px-2.5 py-1.5 text-sm text-ink focus:border-primary"
          >
            {FONT_OPTIONS.map((f) => (
              <option key={f} value={f}>
                {f}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="font-size" className="mb-1 block text-xs font-semibold text-ink-body">
            Cỡ chữ (pt)
          </label>
          <input
            id="font-size"
            type="number"
            min="9"
            max="20"
            step="0.5"
            value={config.font_size_pt}
            onChange={(e) => {
              const v = parseFloat(e.target.value);
              if (!Number.isNaN(v)) onUpdate("font_size_pt", Math.min(20, Math.max(9, v)));
            }}
            className="w-full rounded-lg border border-border bg-surface px-2.5 py-1.5 font-mono text-sm font-semibold text-ink tabular-nums focus:border-primary"
          />
        </div>
      </div>

      {/* Line Spacing (Chips + Custom numeric box) */}
      <div>
        <div className="mb-1.5 flex items-center justify-between">
          <label htmlFor="line-spacing-input" className="text-xs font-semibold text-ink-body">
            Giãn dòng (Line Spacing)
          </label>
          <span className="font-mono text-xs font-semibold text-primary tabular-nums">
            {config.line_spacing}x
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {LINE_SPACING_CHIPS.map((ls) => {
            const active = Math.abs(config.line_spacing - ls) < 0.01;
            return (
              <button
                key={ls}
                type="button"
                onClick={() => onUpdate("line_spacing", ls)}
                className={`cursor-pointer rounded-lg border px-2.5 py-1.5 font-mono text-xs font-semibold transition-colors ${
                  active
                    ? "border-primary bg-primary text-white"
                    : "border-border bg-canvas text-ink-body hover:bg-surface-muted"
                }`}
              >
                {ls}
              </button>
            );
          })}
          <input
            id="line-spacing-input"
            type="number"
            min="1.0"
            max="3.0"
            step="0.05"
            value={config.line_spacing}
            onChange={(e) => {
              const v = parseFloat(e.target.value);
              if (!Number.isNaN(v)) onUpdate("line_spacing", Math.min(3.0, Math.max(1.0, v)));
            }}
            aria-label="Nhập số giãn dòng tùy chỉnh"
            className="ml-auto w-20 rounded-lg border border-border bg-surface px-2 py-1.5 text-center font-mono text-xs font-semibold text-ink tabular-nums focus:border-primary"
          />
        </div>
      </div>

      {/* Alignment (Justify highlighted) + Indent + Paragraph spacing */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div>
          <span className="mb-1 block text-xs font-semibold text-ink-body">Căn lề đoạn văn</span>
          <div className="grid grid-cols-4 gap-1 rounded-lg border border-border bg-canvas p-1">
            {ALIGN_OPTIONS.map(({ value, label, Icon }) => {
              const active = config.alignment === value;
              return (
                <button
                  key={value}
                  type="button"
                  title={label}
                  aria-label={label}
                  aria-pressed={active}
                  onClick={() => onUpdate("alignment", value)}
                  className={`flex cursor-pointer items-center justify-center rounded-md py-1.5 transition-colors ${
                    active ? "bg-primary text-white" : "text-ink-body hover:bg-surface"
                  }`}
                >
                  <Icon size={16} weight={active ? "bold" : "regular"} aria-hidden="true" />
                </button>
              );
            })}
          </div>
          <p className="mt-1 text-[11px] text-ink-muted">
            Đang chọn: <span className="font-semibold text-ink">{ALIGN_OPTIONS.find((o) => o.value === config.alignment)?.label}</span>
          </p>
        </div>

        <div className="grid grid-cols-3 gap-2">
          <div>
            <label htmlFor="indent-cm" className="mb-1 block text-[11px] font-semibold text-ink-body">
              Thụt đầu (cm)
            </label>
            <input
              id="indent-cm"
              type="number"
              min="0"
              max="3.5"
              step="0.1"
              value={config.first_line_indent_cm}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (!Number.isNaN(v)) onUpdate("first_line_indent_cm", Math.min(3.5, Math.max(0, v)));
              }}
              className="w-full rounded-lg border border-border bg-surface px-2 py-1.5 font-mono text-xs font-semibold text-ink tabular-nums focus:border-primary"
            />
          </div>
          <div>
            <label htmlFor="space-before" className="mb-1 block text-[11px] font-semibold text-ink-body">
              Trước (pt)
            </label>
            <input
              id="space-before"
              type="number"
              min="0"
              max="36"
              step="1"
              value={config.space_before_pt}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (!Number.isNaN(v)) onUpdate("space_before_pt", Math.min(36, Math.max(0, v)));
              }}
              className="w-full rounded-lg border border-border bg-surface px-2 py-1.5 font-mono text-xs font-semibold text-ink tabular-nums focus:border-primary"
            />
          </div>
          <div>
            <label htmlFor="space-after" className="mb-1 block text-[11px] font-semibold text-ink-body">
              Sau (pt)
            </label>
            <input
              id="space-after"
              type="number"
              min="0"
              max="36"
              step="1"
              value={config.space_after_pt}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (!Number.isNaN(v)) onUpdate("space_after_pt", Math.min(36, Math.max(0, v)));
              }}
              className="w-full rounded-lg border border-border bg-surface px-2 py-1.5 font-mono text-xs font-semibold text-ink tabular-nums focus:border-primary"
            />
          </div>
        </div>
      </div>

      {/* Automatic TOC & Page Numbering quick controls */}
      <div className="border-t border-border pt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div className="rounded-lg border border-border bg-canvas p-2.5">
          <div className="flex items-center justify-between">
            <label htmlFor="enable-toc" className="cursor-pointer text-xs font-bold text-ink">
              Tạo Mục lục tự động
            </label>
            <input
              id="enable-toc"
              type="checkbox"
              checked={config.enable_toc}
              onChange={(e) => onUpdate("enable_toc", e.target.checked)}
              className="h-4 w-4 cursor-pointer accent-teal-700"
            />
          </div>
          {config.enable_toc && (
            <div className="mt-2 flex items-center justify-between gap-2">
              <label htmlFor="toc-depth" className="text-[11px] text-ink-muted">
                Cấp hiển thị:
              </label>
              <select
                id="toc-depth"
                value={config.toc_depth}
                onChange={(e) => onUpdate("toc_depth", Number(e.target.value))}
                className="cursor-pointer rounded border border-border bg-surface px-2 py-0.5 font-mono text-xs font-semibold text-ink"
              >
                <option value={1}>H1</option>
                <option value={2}>H1 – H2</option>
                <option value={3}>H1 – H3</option>
              </select>
            </div>
          )}
        </div>

        <div className="rounded-lg border border-border bg-canvas p-2.5">
          <div className="flex items-center justify-between">
            <label htmlFor="enable-pgnum" className="cursor-pointer text-xs font-bold text-ink">
              Đánh số trang tự động
            </label>
            <input
              id="enable-pgnum"
              type="checkbox"
              checked={config.enable_page_numbers}
              onChange={(e) => onUpdate("enable_page_numbers", e.target.checked)}
              className="h-4 w-4 cursor-pointer accent-teal-700"
            />
          </div>
          {config.enable_page_numbers && (
            <div className="mt-2 flex items-center justify-between gap-2">
              <label htmlFor="pgnum-pos" className="text-[11px] text-ink-muted">
                Vị trí:
              </label>
              <select
                id="pgnum-pos"
                value={config.page_number_position}
                onChange={(e) => onUpdate("page_number_position", e.target.value as PageNumPosType)}
                className="cursor-pointer rounded border border-border bg-surface px-2 py-0.5 text-xs font-medium text-ink"
              >
                <option value="footer_center">Chân trang (Giữa)</option>
                <option value="footer_right">Chân trang (Phải)</option>
                <option value="header_right">Đầu trang (Phải)</option>
              </select>
            </div>
          )}
        </div>
      </div>
    </section>
  );
};
