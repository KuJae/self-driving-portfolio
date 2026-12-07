export interface IPSConfig {
  mode?: 'nps' | 'paper';
  universe_ids: string[];
  target_real_return: number;
  cpi_estimate: number;
  volatility_min: number;
  volatility_max: number;
  max_drawdown_limit: number;
  tracking_error_limit: number;
  equity_min: number;
  equity_max: number;
  bond_min?: number;
  bond_max?: number;
  alt_min?: number;
  alt_max?: number;
  domestic_equity_max?: number;
  fx_hedge_ratio?: number;
  cash_min: number;
  rebalance_frequency: string;
  autonomy_level: string;
}

export interface FredIndicatorItem {
  series_id: string;
  label: string;
  value: number;
  delta_12m?: number;
  unit: string;
  as_of: string;
  score: number;
}

export interface MacroStep {
  agent: string;
  scenario_id?: string;
  fred_source?: string;
  fred_fetched_at?: string;
  fred_indicators?: Record<string, FredIndicatorItem>;
  kr_indicators?: Record<string, FredIndicatorItem>;
  kr_source?: string;
  kr_fetched_at?: string;
  regime: string;
  regime_slug: string;
  confidence: number;
  recession_probability: number;
  dimension_scores: {
    growth: number;
    inflation: number;
    monetary_policy: number;
    financial_conditions: number;
  };
  recommendation: string;
  narrative: string;
}

export interface CMACandidate {
  historical_erp: number;
  regime_adjusted: number;
  bl_equilibrium: number;
  inverse_gordon: number;
  implied_erp: number;
  survey_analyst: number;
  auto_blend: number;
}

export interface CMAAsset {
  asset_id: string;
  asset_name: string;
  category: string;
  ticker: string;
  currency?: string;
  expected_return: number;
  expected_return_pct: number;
  auto_blend_pct: number;
  delta_vs_auto_blend: number;
  rationale: string;
  candidates: CMACandidate;
}

export interface VotingRankItem {
  rank: number;
  method_key: string;
  name: string;
  category: string;
  vote: number;
  metric_score: number;
  composite_score: number;
  sharpe: number;
  volatility: number;
  raw_volatility?: number;
  vol_scaled?: boolean;
  tracking_error: number;
  effective_n: number;
  is_compliant: boolean;
}

export interface PeerReviewItem {
  reviewer: string;
  reviewer_cat: string;
  target: string;
  review_type: string;
  comment: string;
}

export interface RevisionItem {
  method_key: string;
  name: string;
  category: string;
  revision_note: string;
  before: {
    sharpe: number;
    tracking_error: number;
    effective_n: number;
    volatility: number;
  };
  after: {
    sharpe: number;
    tracking_error: number;
    effective_n: number;
    volatility: number;
  };
}

export interface EnsembleComparisonItem {
  key: string;
  name: string;
  expected_return_pct: number;
  volatility_pct: number;
  sharpe_ratio: number;
  tracking_error_pct: number;
  effective_n: number;
  effective_n_risk?: number;
  max_drawdown_est_pct: number;
  is_selected: boolean;
  rationale: string;
}

export interface MetaCalibrationItem {
  asset_id: string;
  ticker: string;
  name: string;
  category: string;
  realized_13y_pct: number;
  cma_forecast_pct: number;
  calibration_gap_pct: number;
  note: string;
}

export interface RunHistoryEntry {
  run_id: number;
  timestamp: string;
  mode: string;
  scenario_id: string;
  regime: string;
  fx_hedge_ratio: number;
  expected_return_pct: number;
  volatility_pct: number;
  sharpe_ratio: number;
  tracking_error_pct: number;
  equity_pct: number;
  eligible_str: string;
  status: string;
}

export interface AssetBreakdownItem {
  id: string;
  name: string;
  ticker: string;
  category: string;
  currency?: string;
  weight_pct: number;
  risk_contrib_pct: number;
  bench_weight_pct: number;
}

export interface FinalPortfolio {
  asset_breakdown: AssetBreakdownItem[];
  weights: Record<string, number>;
  expected_return_pct: number;
  volatility_pct: number;
  sharpe_ratio: number;
  tracking_error_pct: number;
  effective_n: number;
  effective_n_risk?: number;
  max_drawdown_est_pct: number;
  mdd_rule?: string;
  risk_free_pct?: number;
  category_exposures: {
    equity: number;
    fixed_income: number;
    real_assets: number;
    cash: number;
  };
  benchmark_comparison: {
    benchmark_name: string;
    bench_return_pct: number;
    bench_volatility_pct: number;
    bench_sharpe: number;
    bench_mdd_est_pct: number;
    excess_return_pct: number;
    volatility_reduction_pct: number;
  };
}

export interface CROReportItem {
  method_key: string;
  name: string;
  category: string;
  expected_return: number;
  volatility: number;
  raw_volatility?: number;
  vol_scaled?: boolean;
  sharpe_ratio: number;
  tracking_error: number;
  estimated_mdd: number;
  effective_n: number;
  effective_n_risk?: number;
  is_compliant: boolean;
  violations: string[];
  exposures: {
    equity: number;
    fixed_income: number;
    real_assets: number;
    cash: number;
    domestic_equity?: number;
  };
}

export interface CovarianceAssetLabel {
  id: string;
  ticker: string;
  name: string;
  category: string;
  vol_pct: number;
}

export interface PipelineResult {
  mode?: 'nps' | 'paper';
  ips: IPSConfig;
  cro_reports?: Record<string, CROReportItem>;
  macro_step: MacroStep;
  cma_step: {
    cmas: Record<string, CMAAsset>;
    asset_count: number;
  };
  covariance_step: {
    shrinkage_intensity: number;
    shrinkage_estimated?: boolean;
    sample_months?: number;
    period_start?: string;
    period_end?: string;
    regime_stress_factor: number;
    fx_hedge_pct?: number;
    cond_number_raw?: number;
    cond_number_shrunk?: number;
    avg_corr_raw?: number;
    avg_corr_shrunk?: number;
    asset_labels?: CovarianceAssetLabel[];
    raw_corr_list?: number[][];
    shrunk_corr_list?: number[][];
    narrative: string;
  };
  pc_step: {
    methods_count: number;
    methods_summary: Array<{ key: string; name: string; category: string }>;
    black_litterman_assumptions?: {
      delta: number;
      tau: number;
      prior_source: string;
      view_source: string;
      uncertainty_source: string;
      per_asset: Array<{
        id: string;
        ticker: string;
        name: string;
        market_weight_pct: number;
        pi_prior_pct: number;
        q_view_pct: number;
        view_uncertainty_pct: number;
        mu_bl_pct: number;
        bl_weight_pct: number;
      }>;
    };
  };
  review_step: {
    rankings: VotingRankItem[];
    top_5: VotingRankItem[];
    peer_reviews: PeerReviewItem[];
    total_reviews_count: number;
    diversity_families_count: number;
    diversity_constraint_applied?: boolean;
    diversity_note?: string;
    revision_summary?: RevisionItem[];
    family_assumptions?: Array<{
      family: string;
      core_assumption: string;
      key_models: string;
      role_in_pipeline: string;
    }>;
    narrative: string;
  };
  ensemble_step: {
    method_weights: Record<string, number>;
    ensemble_comparison?: EnsembleComparisonItem[];
    final_portfolio: FinalPortfolio;
  };
  meta_calibration?: MetaCalibrationItem[];
  governance?: Governance;
  board_memo: string;
  timestamp: string;
}

export interface Governance {
  status: 'approved' | 'escalated';
  message: string;
  eligible_count: number;
  candidate_count: number;
  eligible: string[];
  excluded: Array<{ key: string; name: string; violations: string[] }>;
  final_check: { is_compliant: boolean; violations: string[] };
}

export interface BacktestRow {
  key: string;
  name: string;
  category: string;
  is_final: boolean;
  is_benchmark: boolean;
  gross_cagr_pct?: number;
  annual_turnover_pct?: number;
  cagr_pct: number;
  volatility_pct: number;
  sharpe_ratio: number;
  max_drawdown_pct: number;
  final_nav: number;
}

export interface BacktestDataStatus {
  source: string;
  method: string;
  fetched_at: string | null;
  file: string;
  rows: number;
  columns: number;
  missing_values: number;
}

export interface BacktestAsset {
  ticker: string;
  name: string;
  category: string;
  final_weight_pct: number;
  bench_weight_pct: number;
  cagr_pct: number;
  volatility_pct: number;
  max_drawdown_pct: number;
  best_month: { month: string; return_pct: number };
  worst_month: { month: string; return_pct: number };
  yahoo_url: string;
}

export interface BacktestAnnual {
  years: string[];
  months: number[];
  final: number[];
  benchmark: number[];
  by_ticker: Record<string, number[]>;
}

export interface BacktestResult {
  mode?: string;
  base_currency?: string;
  period: { start: string; end: string; months: number };
  rebalance: string;
  risk_free_pct: number;
  data_source: string;
  data: BacktestDataStatus;
  tickers: string[];
  dates: string[];
  series: Record<string, number[]>;
  rows: BacktestRow[];
  assets: BacktestAsset[];
  annual: BacktestAnnual;
}
