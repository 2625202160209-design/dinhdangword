import { useEffect, useMemo, useState } from "react";
import { Play, ListNumbers, Eye, WarningCircle } from "@phosphor-icons/react";
import {
  analyzeFile,
  deleteJobNow,
  fetchHealth,
  formatDocument,
  loadSampleDocument,
} from "./api";
import {
  BUILTIN_PRESETS,
  DEFAULT_TDMU_CONFIG,
  loadCustomPresets,
  saveCustomPresets,
} from "./presets";
import {
  AnalyzeResponse,
  FormatConfig,
  FormatResponse,
  HeadingStyleConfig,
  PresetItem,
} from "./types";
import { TopBar } from "./components/TopBar";
import { UploadCard } from "./components/UploadCard";
import { BasicSettings } from "./components/BasicSettings";
import { CleanupSettings } from "./components/CleanupSettings";
import { AdvancedSettings } from "./components/AdvancedSettings";
import { OutlineEditor } from "./components/OutlineEditor";
import { PreviewPane } from "./components/PreviewPane";

export default function App() {
  const [config, setConfig] = useState<FormatConfig>(DEFAULT_TDMU_CONFIG);
  const [customPresets, setCustomPresets] = useState<PresetItem[]>(() => loadCustomPresets());
  const [activePresetId, setActivePresetId] = useState<string | null>("tdmu");
  const [engineLabel, setEngineLabel] = useState<string>("Đang kết nối...");

  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [result, setResult] = useState<FormatResponse | null>(null);
  const [activeTab, setActiveTab] = useState<"outline" | "preview">("outline");

  const [uploading, setUploading] = useState(false);
  const [formatting, setFormatting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    fetchHealth()
      .then((res) => setEngineLabel(res.engine))
      .catch(() => setEngineLabel("Offline"));
  }, []);

  const allPresets = useMemo(
    () => [...BUILTIN_PRESETS, ...customPresets],
    [customPresets]
  );

  const updateConfig = <K extends keyof FormatConfig>(key: K, val: FormatConfig[K]) => {
    setActivePresetId(null);
    setConfig((prev) => ({ ...prev, [key]: val }));
  };

  const updateHeading = (key: "h1" | "h2" | "h3", val: HeadingStyleConfig) => {
    setActivePresetId(null);
    setConfig((prev) => ({ ...prev, [key]: val }));
  };

  const handleSelectPreset = (preset: PresetItem) => {
    setActivePresetId(preset.id);
    setConfig((prev) => ({
      ...preset.config,
      heading_overrides: prev.heading_overrides,
    }));
  };

  const handleSaveCustomPreset = (name: string) => {
    const newItem: PresetItem = {
      id: `custom_${Date.now()}`,
      name,
      subtitle: `${config.paper_size} · ${config.font_name} ${config.font_size_pt}pt · ${config.line_spacing}`,
      isCustom: true,
      config: { ...config, heading_overrides: {} },
    };
    const next = [...customPresets, newItem];
    setCustomPresets(next);
    saveCustomPresets(next);
    setActivePresetId(newItem.id);
  };

  const handleDeleteCustomPreset = (id: string) => {
    const next = customPresets.filter((p) => p.id !== id);
    setCustomPresets(next);
    saveCustomPresets(next);
    if (activePresetId === id) setActivePresetId(null);
  };

  const handleUploadFile = async (file: File) => {
    setErrorMsg(null);
    setUploading(true);
    setResult(null);
    try {
      if (analysis?.job_id) {
        deleteJobNow(analysis.job_id).catch(() => {});
      }
      const data = await analyzeFile(file);
      setAnalysis(data);
      setConfig((prev) => ({
        ...prev,
        cover_end_para_index: data.suggested_cover_end_idx,
        heading_overrides: {},
      }));
      setActiveTab("outline");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Không thể tải hoặc phân tích file.");
    } finally {
      setUploading(false);
    }
  };

  const handleLoadSample = async () => {
    setErrorMsg(null);
    setUploading(true);
    setResult(null);
    try {
      if (analysis?.job_id) {
        deleteJobNow(analysis.job_id).catch(() => {});
      }
      const data = await loadSampleDocument();
      setAnalysis(data);
      setConfig((prev) => ({
        ...prev,
        cover_end_para_index: data.suggested_cover_end_idx,
        heading_overrides: {},
      }));
      setActiveTab("outline");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Không thể nạp file mẫu.");
    } finally {
      setUploading(false);
    }
  };

  const handleClearFile = () => {
    if (analysis?.job_id) {
      deleteJobNow(analysis.job_id).catch(() => {});
    }
    setAnalysis(null);
    setResult(null);
    setErrorMsg(null);
    setConfig((prev) => ({ ...prev, heading_overrides: {}, cover_end_para_index: null }));
  };

  const handleHeadingLevelChange = (paraIndex: number, level: number) => {
    setConfig((prev) => {
      const next = { ...prev.heading_overrides };
      const orig = analysis?.headings.find((h) => h.para_index === paraIndex);
      if (orig && orig.level === level) {
        delete next[paraIndex];
      } else {
        next[paraIndex] = level;
      }
      return { ...prev, heading_overrides: next };
    });
  };

  const handleFormat = async () => {
    if (!analysis) {
      setErrorMsg("Vui lòng chọn file .docx hoặc bấm 'Dùng file thô mẫu' trước khi định dạng.");
      return;
    }
    setErrorMsg(null);
    setFormatting(true);
    setActiveTab("preview");
    try {
      const res = await formatDocument(analysis.job_id, config);
      setResult(res);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Lỗi khi định dạng file.");
    } finally {
      setFormatting(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-canvas text-ink">
      <TopBar
        presets={allPresets}
        activePresetId={activePresetId}
        onSelectPreset={handleSelectPreset}
        onSaveCustomPreset={handleSaveCustomPreset}
        onDeleteCustomPreset={handleDeleteCustomPreset}
        engineLabel={engineLabel}
      />

      <main className="mx-auto w-full max-w-[1480px] flex-1 px-4 py-5 sm:px-6">
        {errorMsg && (
          <div
            role="alert"
            className="mb-4 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-sm font-medium text-red-800"
          >
            <WarningCircle size={18} weight="bold" className="shrink-0" aria-hidden="true" />
            <span>{errorMsg}</span>
          </div>
        )}

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12 items-start">
          {/* LEFT WORKBENCH: Upload + Parameters + Sticky CTA */}
          <div className="lg:col-span-5 xl:col-span-5 space-y-4">
            <UploadCard
              analysis={analysis}
              uploading={uploading}
              onUploadFile={handleUploadFile}
              onLoadSample={handleLoadSample}
              onClearFile={handleClearFile}
            />

            <BasicSettings config={config} onUpdate={updateConfig} />

            <CleanupSettings config={config} onUpdate={updateConfig} />

            <AdvancedSettings
              config={config}
              hasCoverDetected={Boolean(analysis?.has_cover_detected)}
              onUpdate={updateConfig}
              onUpdateHeading={updateHeading}
            />

            {/* Sticky Primary Action Bar on desktop */}
            <div className="lg:sticky lg:bottom-3 z-20 rounded-xl border border-border bg-surface p-3 shadow-sm">
              <button
                type="button"
                disabled={uploading || formatting || !analysis}
                onClick={handleFormat}
                className="flex w-full cursor-pointer items-center justify-center gap-2 rounded-lg bg-primary px-4 py-3 text-sm font-bold text-white transition-colors hover:bg-primary-hover disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-600"
              >
                <Play size={17} weight="fill" aria-hidden="true" />
                {formatting
                  ? "Đang chuẩn hóa bố cục & cập nhật Mục lục..."
                  : analysis
                  ? "Định dạng & Xem trước file Word"
                  : "Hãy chọn file .docx để bắt đầu"}
              </button>
            </div>
          </div>

          {/* RIGHT WORKSPACE: Outline Tree + Live Preview Tabs */}
          <div className="lg:col-span-7 xl:col-span-7 lg:sticky lg:top-[76px] space-y-3">
            <div className="flex items-center justify-between gap-2 rounded-xl border border-border bg-surface p-1.5">
              <div className="grid w-full grid-cols-2 gap-1.5" role="tablist" aria-label="Chế độ xem tài liệu">
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === "outline"}
                  onClick={() => setActiveTab("outline")}
                  className={`flex cursor-pointer items-center justify-center gap-2 rounded-lg px-3 py-2 text-xs font-bold transition-colors ${
                    activeTab === "outline"
                      ? "bg-primary text-white"
                      : "text-ink-body hover:bg-surface-muted"
                  }`}
                >
                  <ListNumbers size={16} weight="bold" aria-hidden="true" />
                  1. Cây Mục lục &amp; Đề mục
                  {analysis && (
                    <span
                      className={`shrink-0 whitespace-nowrap rounded-full px-1.5 py-0.5 font-mono text-[10px] ${
                        activeTab === "outline"
                          ? "bg-white/20 text-white"
                          : "bg-slate-200 text-slate-700"
                      }`}
                    >
                      {analysis.headings.length}
                    </span>
                  )}
                </button>

                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === "preview"}
                  onClick={() => setActiveTab("preview")}
                  className={`flex cursor-pointer items-center justify-center gap-1.5 rounded-lg px-2.5 py-2 text-xs font-bold transition-colors ${
                    activeTab === "preview"
                      ? "bg-primary text-white"
                      : "text-ink-body hover:bg-surface-muted"
                  }`}
                >
                  <Eye size={16} weight="bold" aria-hidden="true" />
                  <span>2. Xem trước &amp; Tải về</span>
                  {result && (
                    <span
                      className={`shrink-0 whitespace-nowrap rounded-full px-1.5 py-0.5 font-mono text-[10px] ${
                        activeTab === "preview"
                          ? "bg-white/20 text-white"
                          : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      {result.total_pages} tr
                    </span>
                  )}
                </button>
              </div>
            </div>

            {activeTab === "outline" ? (
              <OutlineEditor
                analysis={analysis}
                overrides={config.heading_overrides}
                tocDepth={config.toc_depth}
                onChangeLevel={handleHeadingLevelChange}
                onResetOverrides={() => updateConfig("heading_overrides", {})}
              />
            ) : (
              <PreviewPane result={result} formatting={formatting} />
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
