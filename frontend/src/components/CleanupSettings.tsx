import React from "react";
import { Broom } from "@phosphor-icons/react";
import { FormatConfig } from "../types";

interface CleanupSettingsProps {
  config: FormatConfig;
  onUpdate: <K extends keyof FormatConfig>(key: K, val: FormatConfig[K]) => void;
}

const CLEANUP_ITEMS: {
  key: keyof Pick<
    FormatConfig,
    | "clean_highlight_and_color"
    | "clean_extra_blank_lines"
    | "clean_tables_fit_margins"
    | "clean_figures_and_captions"
  >;
  title: string;
  desc: string;
}[] = [
  {
    key: "clean_highlight_and_color",
    title: "Gỡ highlight & chuẩn hóa màu chữ đen",
    desc: "Xóa nền tô vàng/màu lộn xộn khi copy từ web, giữ nguyên in đậm/in nghiêng.",
  },
  {
    key: "clean_extra_blank_lines",
    title: "Xóa các dòng Enter trống thừa",
    desc: "Loại bỏ các dòng trống liên tiếp (vẫn giữ trang bìa, hình ảnh và ngắt trang).",
  },
  {
    key: "clean_tables_fit_margins",
    title: "Chuẩn hóa font & co bảng vừa lề giấy",
    desc: "Tự thu cột bảng không tràn lề, lặp tiêu đề bảng khi sang trang mới.",
  },
  {
    key: "clean_figures_and_captions",
    title: "Căn giữa hình ảnh & giữ liền chú thích",
    desc: "Căn giữa hình vẽ và gắn chặt dòng tiêu đề Hình/Bảng với nội dung đi kèm.",
  },
];

export const CleanupSettings: React.FC<CleanupSettingsProps> = ({ config, onUpdate }) => {
  return (
    <section className="rounded-xl border border-border bg-surface p-4">
      <div className="mb-3 flex items-center gap-2">
        <span className="flex h-6 w-6 items-center justify-center rounded-md bg-primary-soft text-primary">
          <Broom size={14} weight="bold" aria-hidden="true" />
        </span>
        <div>
          <h2 className="text-sm font-bold text-ink">Làm sạch tài liệu thông minh</h2>
        </div>
      </div>

      <div className="space-y-2">
        {CLEANUP_ITEMS.map(({ key, title, desc }) => (
          <label
            key={key}
            htmlFor={`chk-${key}`}
            className="flex cursor-pointer items-start gap-2.5 rounded-lg border border-transparent px-2 py-1.5 transition-colors hover:border-border hover:bg-canvas"
          >
            <input
              id={`chk-${key}`}
              type="checkbox"
              checked={Boolean(config[key])}
              onChange={(e) => onUpdate(key, e.target.checked)}
              className="mt-0.5 h-4 w-4 shrink-0 cursor-pointer accent-teal-700"
            />
            <div>
              <div className="text-xs font-semibold text-ink">{title}</div>
              <div className="text-[11px] leading-snug text-ink-muted">{desc}</div>
            </div>
          </label>
        ))}
      </div>
    </section>
  );
};
