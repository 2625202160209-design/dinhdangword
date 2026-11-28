import { FormatConfig, PresetItem } from "./types";

export const DEFAULT_TDMU_CONFIG: FormatConfig = {
  paper_size: "A4",
  margin_top_cm: 2.5,
  margin_bottom_cm: 2.5,
  margin_left_cm: 3.0,
  margin_right_cm: 2.0,

  font_name: "Times New Roman",
  font_size_pt: 13.0,
  line_spacing: 1.5,
  alignment: "justify",
  first_line_indent_cm: 1.0,
  space_before_pt: 0.0,
  space_after_pt: 6.0,

  enable_toc: true,
  toc_depth: 3,
  toc_title: "MỤC LỤC",
  replace_existing_toc: true,
  enable_page_numbers: true,
  page_number_position: "footer_center",
  roman_front_matter: true,

  keep_cover_page: true,
  no_page_number_on_cover: true,
  cover_end_para_index: null,

  clean_highlight_and_color: true,
  clean_extra_blank_lines: true,
  clean_tables_fit_margins: true,
  clean_figures_and_captions: true,

  h1: {
    font_size_pt: 14.0,
    bold: true,
    italic: false,
    all_caps: true,
    align: "center",
    space_before_pt: 6.0,
    space_after_pt: 10.0,
    page_break_before: true,
  },
  h2: {
    font_size_pt: 13.0,
    bold: true,
    italic: false,
    all_caps: false,
    align: "left",
    space_before_pt: 10.0,
    space_after_pt: 4.0,
    page_break_before: false,
  },
  h3: {
    font_size_pt: 13.0,
    bold: true,
    italic: true,
    all_caps: false,
    align: "left",
    space_before_pt: 6.0,
    space_after_pt: 3.0,
    page_break_before: false,
  },
  heading_overrides: {},
};

export const BUILTIN_PRESETS: PresetItem[] = [
  {
    id: "tdmu",
    name: "Chuẩn TDMU",
    subtitle: "A4 · 2.5 / 2.5 / 3.0 / 2.0 · TNR 13pt · 1.5",
    config: DEFAULT_TDMU_CONFIG,
  },
  {
    id: "vn_thesis",
    name: "Tiểu luận ĐH VN",
    subtitle: "A4 · 2.5 / 2.5 / 3.5 / 2.0 · TNR 13pt · 1.5",
    config: {
      ...DEFAULT_TDMU_CONFIG,
      margin_left_cm: 3.5,
      first_line_indent_cm: 1.27,
      h1: { ...DEFAULT_TDMU_CONFIG.h1, align: "left", font_size_pt: 14.0 },
    },
  },
  {
    id: "nd30",
    name: "Hành chính (NĐ 30)",
    subtitle: "A4 · 2.0 / 2.0 / 3.0 / 1.5 · TNR 14pt · 1.15",
    config: {
      ...DEFAULT_TDMU_CONFIG,
      margin_top_cm: 2.0,
      margin_bottom_cm: 2.0,
      margin_left_cm: 3.0,
      margin_right_cm: 1.5,
      font_size_pt: 14.0,
      line_spacing: 1.15,
      first_line_indent_cm: 1.0,
      space_after_pt: 6.0,
      roman_front_matter: false,
      page_number_position: "header_right",
      h1: {
        ...DEFAULT_TDMU_CONFIG.h1,
        font_size_pt: 14.0,
        align: "center",
        page_break_before: false,
      },
    },
  },
];

const STORAGE_KEY = "docform_custom_presets_v1";

export function loadCustomPresets(): PresetItem[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveCustomPresets(items: PresetItem[]): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
  } catch {
    // Ignore storage quota issues cleanly
  }
}
