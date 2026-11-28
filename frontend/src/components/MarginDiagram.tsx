import React from "react";

interface MarginDiagramProps {
  top: number;
  bottom: number;
  left: number;
  right: number;
  paperSize: "A4" | "Letter";
  onChange: (field: "margin_top_cm" | "margin_bottom_cm" | "margin_left_cm" | "margin_right_cm", val: number) => void;
}

const MarginBox: React.FC<{
  id: string;
  label: string;
  value: number;
  onChange: (val: number) => void;
}> = ({ id, label, value, onChange }) => (
  <div className="flex flex-col items-center gap-0.5">
    <label htmlFor={id} className="text-[11px] font-semibold uppercase tracking-wide text-ink-muted">
      {label}
    </label>
    <div className="relative flex items-center">
      <input
        id={id}
        type="number"
        step="0.1"
        min="0.5"
        max="8.0"
        value={Number.isFinite(value) ? value : 2.5}
        onChange={(e) => {
          const parsed = parseFloat(e.target.value);
          if (!Number.isNaN(parsed)) onChange(Math.min(8, Math.max(0.5, parsed)));
        }}
        className="w-[74px] rounded-md border border-border bg-surface px-2 py-1 pr-6 text-center font-mono text-xs font-semibold text-ink tabular-nums focus:border-primary"
      />
      <span className="pointer-events-none absolute right-2 font-mono text-[10px] text-ink-muted">cm</span>
    </div>
  </div>
);

export const MarginDiagram: React.FC<MarginDiagramProps> = ({
  top,
  bottom,
  left,
  right,
  paperSize,
  onChange,
}) => {
  const pageW = paperSize === "A4" ? 21.0 : 21.59;
  const pageH = paperSize === "A4" ? 29.7 : 27.94;
  const printableW = Math.max(1, +(pageW - left - right).toFixed(1));
  const printableH = Math.max(1, +(pageH - top - bottom).toFixed(1));

  return (
    <div className="rounded-lg border border-border bg-canvas p-3">
      <div className="mb-2 flex items-center justify-between text-xs">
        <span className="font-semibold text-ink-body">Căn lề trang ({paperSize})</span>
        <span className="font-mono text-[11px] text-ink-muted tabular-nums">
          Vùng in: {printableW} × {printableH} cm
        </span>
      </div>

      {/* Top Margin */}
      <div className="mb-2 flex justify-center">
        <MarginBox
          id="margin-top"
          label="Trên"
          value={top}
          onChange={(v) => onChange("margin_top_cm", v)}
        />
      </div>

      {/* Middle Row: Left + Mini Sheet Preview + Right */}
      <div className="flex items-center justify-between gap-2">
        <MarginBox
          id="margin-left"
          label="Trái"
          value={left}
          onChange={(v) => onChange("margin_left_cm", v)}
        />

        <div
          aria-hidden="true"
          className="relative flex h-24 flex-1 items-center justify-center rounded border border-slate-300 bg-surface"
        >
          <div
            className="flex flex-col justify-center gap-1 rounded-[2px] border border-dashed border-primary/60 bg-primary-soft/50 px-2 py-1.5 transition-all"
            style={{
              width: `${Math.max(42, Math.min(82, ((pageW - left - right) / pageW) * 100))}%`,
              height: `${Math.max(44, Math.min(84, ((pageH - top - bottom) / pageH) * 100))}%`,
            }}
          >
            <span className="h-1 w-3/4 rounded-full bg-primary/40" />
            <span className="h-1 w-full rounded-full bg-slate-300" />
            <span className="h-1 w-full rounded-full bg-slate-300" />
            <span className="h-1 w-5/6 rounded-full bg-slate-300" />
          </div>
        </div>

        <MarginBox
          id="margin-right"
          label="Phải"
          value={right}
          onChange={(v) => onChange("margin_right_cm", v)}
        />
      </div>

      {/* Bottom Margin */}
      <div className="mt-2 flex justify-center">
        <MarginBox
          id="margin-bottom"
          label="Dưới"
          value={bottom}
          onChange={(v) => onChange("margin_bottom_cm", v)}
        />
      </div>
    </div>
  );
};
