import React, { useState } from "react";
import {
  FileDoc,
  ShieldCheck,
  BookmarkSimple,
  Plus,
  Trash,
  Check,
} from "@phosphor-icons/react";
import { PresetItem } from "../types";

interface TopBarProps {
  presets: PresetItem[];
  activePresetId: string | null;
  onSelectPreset: (preset: PresetItem) => void;
  onSaveCustomPreset: (name: string) => void;
  onDeleteCustomPreset: (id: string) => void;
  engineLabel: string;
}

export const TopBar: React.FC<TopBarProps> = ({
  presets,
  activePresetId,
  onSelectPreset,
  onSaveCustomPreset,
  onDeleteCustomPreset,
  engineLabel,
}) => {
  const [savingOpen, setSavingOpen] = useState(false);
  const [presetName, setPresetName] = useState("");

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = presetName.trim();
    if (!trimmed) return;
    onSaveCustomPreset(trimmed);
    setPresetName("");
    setSavingOpen(false);
  };

  return (
    <header className="z-30 border-b border-border bg-surface lg:sticky lg:top-0">
      <div className="mx-auto flex max-w-[1480px] flex-wrap items-center justify-between gap-3 px-4 py-2.5 sm:px-6">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-white">
            <FileDoc size={20} weight="bold" aria-hidden="true" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-base font-bold tracking-tight text-ink">DocForm Studio</span>
              <span className="hidden rounded border border-border bg-surface-muted px-1.5 py-0.5 font-mono text-[11px] font-medium text-ink-body sm:inline-block">
                {engineLabel}
              </span>
            </div>
            <p className="text-xs text-ink-muted">
              Chuẩn hóa bố cục, giãn dòng, Justify &amp; Mục lục Word tự động
            </p>
          </div>
        </div>

        {/* Presets + Privacy Badge */}
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Bộ thông số mẫu">
            <span className="mr-1 hidden items-center gap-1 text-xs font-semibold text-ink-muted md:inline-flex">
              <BookmarkSimple size={14} weight="bold" aria-hidden="true" />
              Mẫu nhanh:
            </span>
            {presets.map((p) => {
              const active = activePresetId === p.id;
              return (
                <div key={p.id} className="group relative inline-flex items-center">
                  <button
                    type="button"
                    onClick={() => onSelectPreset(p)}
                    title={p.subtitle}
                    className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition-colors ${
                      active
                        ? "border-primary bg-primary-soft text-primary"
                        : "border-border bg-surface text-ink-body hover:border-slate-300 hover:bg-surface-muted"
                    }`}
                  >
                    {active && <Check size={13} weight="bold" aria-hidden="true" />}
                    <span>{p.name}</span>
                  </button>
                  {p.isCustom && (
                    <button
                      type="button"
                      onClick={() => onDeleteCustomPreset(p.id)}
                      aria-label={`Xóa mẫu ${p.name}`}
                      className="ml-0.5 rounded p-1 text-ink-muted hover:bg-red-50 hover:text-red-600"
                    >
                      <Trash size={12} aria-hidden="true" />
                    </button>
                  )}
                </div>
              );
            })}

            {!savingOpen ? (
              <button
                type="button"
                onClick={() => setSavingOpen(true)}
                className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-dashed border-slate-300 px-2.5 py-1.5 text-xs font-medium text-ink-body transition-colors hover:border-primary hover:text-primary"
              >
                <Plus size={13} weight="bold" aria-hidden="true" />
                Lưu cấu hình
              </button>
            ) : (
              <form onSubmit={handleSave} className="inline-flex items-center gap-1">
                <label htmlFor="custom-preset-name" className="sr-only">
                  Tên bộ cấu hình mới
                </label>
                <input
                  id="custom-preset-name"
                  type="text"
                  value={presetName}
                  onChange={(e) => setPresetName(e.target.value)}
                  placeholder="Tên mẫu..."
                  maxLength={24}
                  autoFocus
                  className="w-28 rounded-md border border-primary bg-surface px-2 py-1 text-xs text-ink"
                />
                <button
                  type="submit"
                  className="cursor-pointer rounded-md bg-primary px-2 py-1 text-xs font-semibold text-white hover:bg-primary-hover"
                >
                  Lưu
                </button>
                <button
                  type="button"
                  onClick={() => setSavingOpen(false)}
                  className="cursor-pointer rounded-md border border-border px-2 py-1 text-xs text-ink-muted hover:bg-surface-muted"
                >
                  Hủy
                </button>
              </form>
            )}
          </div>

          <div
            className="hidden items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[11px] font-medium text-emerald-800 xl:inline-flex"
            title="File tải lên chỉ lưu tạm trong bộ nhớ tạm thời và tự động xóa sạch sau 15 phút"
          >
            <ShieldCheck size={14} weight="bold" aria-hidden="true" />
            Tự xóa file sau 15 phút
          </div>
        </div>
      </div>
    </header>
  );
};
