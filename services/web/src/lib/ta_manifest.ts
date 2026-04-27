export type TaCategory = "Trend" | "Momentum" | "Volatility" | "Volume" | "Other";
export type TaKind = "overlay" | "oscillator";

export interface TaEntry {
  category: TaCategory;
  kind: TaKind;
  color: string;
}

const TREND_OVERLAYS = [
  "trend_sma_fast",
  "trend_sma_slow",
  "trend_ema_fast",
  "trend_ema_slow",
  "trend_ichimoku_conv",
  "trend_ichimoku_base",
  "trend_ichimoku_a",
  "trend_ichimoku_b",
  "trend_visual_ichimoku_a",
  "trend_visual_ichimoku_b",
  "trend_psar_up",
  "trend_psar_down",
];

const TREND_OSCILLATORS = [
  "trend_macd",
  "trend_macd_signal",
  "trend_macd_diff",
  "trend_adx",
  "trend_adx_pos",
  "trend_adx_neg",
  "trend_cci",
  "trend_dpo",
  "trend_kst",
  "trend_kst_sig",
  "trend_kst_diff",
  "trend_aroon_up",
  "trend_aroon_down",
  "trend_aroon_ind",
  "trend_trix",
  "trend_mass_index",
  "trend_stc",
  "trend_vortex_ind_pos",
  "trend_vortex_ind_neg",
  "trend_vortex_ind_diff",
  "trend_psar_up_indicator",
  "trend_psar_down_indicator",
];

const MOMENTUM_OSCILLATORS = [
  "momentum_rsi",
  "momentum_stoch_rsi",
  "momentum_stoch_rsi_k",
  "momentum_stoch_rsi_d",
  "momentum_tsi",
  "momentum_uo",
  "momentum_stoch",
  "momentum_stoch_signal",
  "momentum_wr",
  "momentum_ao",
  "momentum_roc",
  "momentum_ppo",
  "momentum_ppo_signal",
  "momentum_ppo_hist",
  "momentum_pvo",
  "momentum_pvo_signal",
  "momentum_pvo_hist",
];

const MOMENTUM_OVERLAYS = ["momentum_kama"];

const VOLATILITY_OVERLAYS = [
  "volatility_bbm",
  "volatility_bbh",
  "volatility_bbl",
  "volatility_kcc",
  "volatility_kch",
  "volatility_kcl",
  "volatility_dcl",
  "volatility_dch",
  "volatility_dcm",
];

const VOLATILITY_OSCILLATORS = [
  "volatility_bbw",
  "volatility_bbp",
  "volatility_bbhi",
  "volatility_bbli",
  "volatility_kcw",
  "volatility_kcp",
  "volatility_kchi",
  "volatility_kcli",
  "volatility_dcw",
  "volatility_dcp",
  "volatility_atr",
  "volatility_ui",
];

const VOLUME_OSCILLATORS = [
  "volume_adi",
  "volume_obv",
  "volume_cmf",
  "volume_fi",
  "volume_em",
  "volume_sma_em",
  "volume_vpt",
  "volume_mfi",
  "volume_nvi",
];

const VOLUME_OVERLAYS = ["volume_vwap"];

const OTHER_OSCILLATORS = ["others_dr", "others_dlr", "others_cr"];

const palette = {
  blue: "#3B82F6",
  orange: "#F97316",
  purple: "#8B5CF6",
  teal: "#14B8A6",
  pink: "#EC4899",
  yellow: "#EAB308",
  cyan: "#06B6D4",
  emerald: "#10B981",
  red: "#EF4444",
  gray: "#9CA3AF",
};

function entries(
  keys: readonly string[],
  category: TaCategory,
  kind: TaKind,
  color: string,
): Record<string, TaEntry> {
  const out: Record<string, TaEntry> = {};
  for (const k of keys) out[k] = { category, kind, color };
  return out;
}

export const TA_MANIFEST: Readonly<Record<string, TaEntry>> = Object.freeze({
  ...entries(TREND_OVERLAYS, "Trend", "overlay", palette.blue),
  ...entries(TREND_OSCILLATORS, "Trend", "oscillator", palette.cyan),
  ...entries(MOMENTUM_OSCILLATORS, "Momentum", "oscillator", palette.purple),
  ...entries(MOMENTUM_OVERLAYS, "Momentum", "overlay", palette.purple),
  ...entries(VOLATILITY_OVERLAYS, "Volatility", "overlay", palette.orange),
  ...entries(VOLATILITY_OSCILLATORS, "Volatility", "oscillator", palette.yellow),
  ...entries(VOLUME_OVERLAYS, "Volume", "overlay", palette.emerald),
  ...entries(VOLUME_OSCILLATORS, "Volume", "oscillator", palette.teal),
  ...entries(OTHER_OSCILLATORS, "Other", "oscillator", palette.pink),
});

const FALLBACK: TaEntry = { category: "Other", kind: "overlay", color: palette.gray };

export function classifyTa(key: string): TaEntry {
  return TA_MANIFEST[key] ?? FALLBACK;
}

export const TA_KEYS_BY_CATEGORY: Readonly<Record<TaCategory, string[]>> =
  Object.freeze(
    (["Trend", "Momentum", "Volatility", "Volume", "Other"] as const).reduce(
      (acc, cat) => {
        acc[cat] = Object.entries(TA_MANIFEST)
          .filter(([, v]) => v.category === cat)
          .map(([k]) => k)
          .sort();
        return acc;
      },
      {} as Record<TaCategory, string[]>,
    ),
  );
