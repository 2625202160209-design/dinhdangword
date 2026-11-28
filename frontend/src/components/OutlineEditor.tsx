import React from "react";
import { ListNumbers, MagicWand, CheckCircle, EyeSlash } from "@phosphor-icons/react";
import { AnalyzeResponse } from "../types";

interface OutlineEditorProps {
  analysis: AnalyzeResponse | null;
  overrides: Record<number, number>;
  tocDepth: number;
  onChangeLevel: (paraIndex: number, level: number) => void;
  onResetOverrides: () => void;
}

export const OutlineEditor: React.FC<OutlineEditorProps> = ({
  analysis,
  overrides,
  tocDepth,
  onChangeLevel,
  onResetOverrides,
}) => {
  if (!analysis) {
    return (
      <div className="flex h-full min-h-[420px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-surface p-8 text-center">
        <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full border border-border bg-canvas text-primary">
          <ListNumbers size={24} weight="duotone" aria-hidden="true" />
        </div>
        <h3 className="text-base font-bold text-ink">Chưa có tài liệu để phân tích Mục lục</h3>
        <p className="mt-1.5 max-w-md text-sm text-ink-muted">
          Tải file <span className="font-mono font-semibold text-ink">.docx</span> ở cột bên trái hoặc bấm{" "}
          <span className="font-semibold text-orange-700">&ldquo;Dùng file thô mẫu&rdquo;</span> để hệ thống tự bóc tách cây đề mục Chương, Mục 1.1, 1.1.1...
        </p>
      </div>
    );
  }

  const effectiveHeadings = analysis.headings.map((h) => ({
    ...h,
    effectiveLevel: overrides[h.para_index] ?? h.level,
  }));

  const activeCount = effectiveHeadings.filter((h) => h.effectiveLevel > 0 && h.effectiveLevel <= tocDepth).length;
  const overrideCount = Object.keys(overrides).length;

  return (
    <div className="rounded-xl border border-border bg-surface">
      {/* Header bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-4 py-3">
        <div>
          <h3 className="text-sm font-bold text-ink">
            Cây đề mục dự kiến ({activeCount} mục đưa vào Mục lục)
          </h3>
          <p className="text-xs text-ink-muted">
            Hệ thống giữ Heading có sẵn và tự nhận diện thêm từ văn bản thường. Bạn có thể chỉnh cấp hoặc bỏ qua nếu nhận nhầm.
          </p>
        </div>

        {overrideCount > 0 && (
          <button
            type="button"
            onClick={onResetOverrides}
            className="cursor-pointer rounded-lg border border-border bg-canvas px-2.5 py-1 text-xs font-semibold text-ink-body hover:bg-surface-muted"
          >
            Khôi phục gợi ý ({overrideCount})
          </button>
        )}
      </div>

      {/* Heading List */}
      {effectiveHeadings.length === 0 ? (
        <div className="p-8 text-center text-sm text-ink-muted">
          Không phát hiện dòng tiêu đề nào theo quy tắc chuẩn (CHƯƠNG 1, 1.1., 1.1.1., TÀI LIỆU THAM KHẢO...).
          Bạn vẫn có thể định dạng chữ, giãn dòng và căn lề bình thường.
        </div>
      ) : (
        <div className="divide-y divide-border max-h-[580px] overflow-y-auto doc-scroll">
          {effectiveHeadings.map((item) => {
            const lvl = item.effectiveLevel;
            const excluded = lvl === 0 || lvl > tocDepth;
            const indentClass = lvl === 2 ? "pl-5" : lvl === 3 ? "pl-10" : "";

            return (
              <div
                key={item.para_index}
                className={`flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 transition-colors ${
                  excluded ? "bg-surface-muted/50 opacity-65" : "hover:bg-canvas"
                }`}
              >
                <div className={`min-w-0 flex-1 ${indentClass}`}>
                  <div className="flex items-center gap-2">
                    <span
                      className={`shrink-0 rounded px-1.5 py-0.5 font-mono text-[11px] font-bold ${
                        lvl === 1
                          ? "bg-primary text-white"
                          : lvl === 2
                          ? "bg-teal-100 text-teal-900"
                          : lvl === 3
                          ? "bg-slate-200 text-slate-800"
                          : "bg-slate-200 text-slate-500 line-through"
                      }`}
                    >
                      {lvl > 0 ? `H${lvl}` : "Bỏ"}
                    </span>

                    <span className={`truncate text-sm ${lvl === 1 ? "font-bold text-ink" : "font-medium text-ink-body"}`}>
                      {item.text}
                    </span>
                  </div>

                  <div className="mt-0.5 flex items-center gap-2 text-[11px] text-ink-muted">
                    {item.source === "existing" ? (
                      <span className="inline-flex items-center gap-1 text-emerald-700 font-medium">
                        <CheckCircle size={12} weight="bold" aria-hidden="true" />
                        Heading sẵn trong file
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-amber-700 font-medium">
                        <MagicWand size={12} weight="bold" aria-hidden="true" />
                        Tự nhận diện
                      </span>
                    )}
                    <span className="font-mono">Đoạn #{item.para_index + 1}</span>
                    {lvl > tocDepth && (
                      <span className="inline-flex items-center gap-1 text-ink-muted">
                        <EyeSlash size={12} aria-hidden="true" />
                        Ngoài độ sâu H{tocDepth}
                      </span>
                    )}
                  </div>
                </div>

                {/* Level Switcher */}
                <div className="flex shrink-0 items-center gap-1 rounded-lg border border-border bg-surface p-0.5" role="group" aria-label={`Chọn cấp cho ${item.text}`}>
                  {[1, 2, 3, 0].map((opt) => {
                    const active = lvl === opt;
                    return (
                      <button
                        key={opt}
                        type="button"
                        onClick={() => onChangeLevel(item.para_index, opt)}
                        className={`cursor-pointer rounded-md px-2 py-1 font-mono text-xs font-semibold transition-colors ${
                          active
                            ? opt === 0
                              ? "bg-slate-700 text-white"
                              : "bg-primary text-white"
                            : "text-ink-body hover:bg-surface-muted"
                        }`}
                      >
                        {opt === 0 ? "Bỏ" : `H${opt}`}
                      </button>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
