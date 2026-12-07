"""
Data loader module for historical asset prices, returns, and statistical matrices.
Computes annualized mean returns, volatilities, correlation, and covariance matrices
DIRECTLY from the real Yahoo Finance monthly return CSVs (2013-07 ~ latest full month)
(nps_monthly_returns.csv for NPS KRW mode, etf_monthly_returns.csv for Paper USD mode).
"""

from pathlib import Path
from typing import Dict, List, Optional
import numpy as np
import pandas as pd
from app.config import get_asset_classes

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PAPER_CSV = DATA_DIR / "etf_monthly_returns.csv"
NPS_CSV = DATA_DIR / "nps_monthly_returns.csv"

# Fallback stats only if CSV is missing
BASE_HISTORICAL_STATS = {
    "kr_equity":     {"mean_ret": 0.082, "vol": 0.175, "yield": 0.022, "growth": 0.045},
    "kr_bond_short": {"mean_ret": 0.031, "vol": 0.024, "yield": 0.032, "growth": 0.000},
    "kr_bond_long":  {"mean_ret": 0.038, "vol": 0.068, "yield": 0.034, "growth": 0.000},
    "us_large_cap":  {"mean_ret": 0.105, "vol": 0.155, "yield": 0.015, "growth": 0.055},
    "us_growth":     {"mean_ret": 0.118, "vol": 0.180, "yield": 0.008, "growth": 0.075},
    "us_value":      {"mean_ret": 0.095, "vol": 0.150, "yield": 0.024, "growth": 0.040},
    "us_small_cap":  {"mean_ret": 0.100, "vol": 0.195, "yield": 0.014, "growth": 0.050},
    "intl_dev":      {"mean_ret": 0.068, "vol": 0.165, "yield": 0.030, "growth": 0.035},
    "emg_mkts":      {"mean_ret": 0.088, "vol": 0.220, "yield": 0.026, "growth": 0.050},
    "sh_treas":      {"mean_ret": 0.028, "vol": 0.020, "yield": 0.042, "growth": 0.000},
    "int_treas":     {"mean_ret": 0.042, "vol": 0.065, "yield": 0.040, "growth": 0.000},
    "lt_treas":      {"mean_ret": 0.055, "vol": 0.125, "yield": 0.043, "growth": 0.000},
    "ig_corps":      {"mean_ret": 0.054, "vol": 0.075, "yield": 0.049, "growth": 0.000},
    "hy_corps":      {"mean_ret": 0.072, "vol": 0.105, "yield": 0.068, "growth": 0.000},
    "intl_sov":      {"mean_ret": 0.038, "vol": 0.070, "yield": 0.035, "growth": 0.000},
    "intl_corps":    {"mean_ret": 0.045, "vol": 0.075, "yield": 0.042, "growth": 0.000},
    "usd_em_debt":   {"mean_ret": 0.065, "vol": 0.100, "yield": 0.065, "growth": 0.000},
    "gold":          {"mean_ret": 0.078, "vol": 0.160, "yield": 0.000, "growth": 0.000},
    "commodities":   {"mean_ret": 0.045, "vol": 0.190, "yield": 0.000, "growth": 0.000},
    "reits":         {"mean_ret": 0.092, "vol": 0.185, "yield": 0.041, "growth": 0.035},
    "cash":          {"mean_ret": 0.025, "vol": 0.008, "yield": 0.037, "growth": 0.000},
}


def get_market_dataset(
    asset_ids: Optional[List[str]] = None,
    mode: str = "nps",
    fx_hedge_pct: float = 50.0,
) -> Dict:
    """
    야후 파이낸스 실제 월간 수익률 CSV(전 기간)에서 직접 연율화 수익률·변동성·상관계수·공분산 행렬을 산출합니다.
    NPS 모드에서는 IPS에 지정된 전략적 환헤지 비율(fx_hedge_pct: 0/50/100%)로 USD 자산을 원화(KRW) 환산하여
    국내자산과 동일 통화 기준으로 공분산을 추정합니다.
    """
    asset_classes = get_asset_classes(mode)
    if asset_ids is None:
        asset_ids = [a["id"] for a in asset_classes]

    meta_by_id = {a["id"]: a for a in asset_classes}
    csv_path = NPS_CSV if (mode == "nps" and NPS_CSV.exists()) else PAPER_CSV

    df = pd.read_csv(csv_path, index_col="month")
    tickers = [meta_by_id[aid]["ticker"] for aid in asset_ids]
    ret_mat = df[tickers].values.astype(float).copy()

    # NPS 모드: 해외 USD 자산을 실제 KRW=X 환율 + IPS 환헤지 비율(fx_hedge_pct)로 원화 환산해 공분산 추정
    fx_h = max(0.0, min(1.0, float(fx_hedge_pct) / 100.0))
    if mode == "nps" and "KRW=X" in df.columns:
        fx = df["KRW=X"].values.astype(float)
        monthly_hedge_cost = (fx_h * 0.0040) / 12.0
        for j, aid in enumerate(asset_ids):
            if meta_by_id[aid].get("currency", "USD") == "USD":
                ret_mat[:, j] = (1.0 + ret_mat[:, j]) * (1.0 + (1.0 - fx_h) * fx) - 1.0 - monthly_hedge_cost

    # 월간 수익률 → 연율화 평균수익률 & 표본 공분산 행렬
    mean_returns = np.mean(ret_mat, axis=0) * 12.0
    cov = np.cov(ret_mat, rowvar=False, ddof=1) * 12.0

    # 양의 정부호성(Positive Definiteness) 보장
    eigvals, eigvecs = np.linalg.eigh(cov)
    eigvals = np.maximum(eigvals, 1e-6)
    cov = eigvecs @ np.diag(eigvals) @ eigvecs.T

    vols = np.sqrt(np.diag(cov))
    corr = cov / np.outer(vols, vols)
    corr = np.clip(corr, -1.0, 1.0)
    np.fill_diagonal(corr, 1.0)

    stats = {}
    for i, aid in enumerate(asset_ids):
        base = BASE_HISTORICAL_STATS.get(aid, {"yield": 0.02, "growth": 0.0})
        stats[aid] = {
            "mean_ret": round(float(mean_returns[i]), 4),
            "vol": round(float(vols[i]), 4),
            "yield": base["yield"],
            "growth": base["growth"],
        }

    fx_tag = f" · 원/달러 환헤지 {fx_hedge_pct:g}% 반영" if mode == "nps" else ""
    return {
        "asset_ids": asset_ids,
        "mean_returns": mean_returns,
        "volatilities": vols,
        "correlation_matrix": corr,
        "covariance_matrix": cov,
        "sample_months": int(len(df)),
        "period_start": str(df.index[0]),
        "period_end": str(df.index[-1]),
        "returns_matrix": ret_mat,
        "fx_hedge_pct": fx_hedge_pct if mode == "nps" else 0.0,
        "source": f"Yahoo Finance {len(df)}개월 실데이터 ({df.index[0]}~{df.index[-1]}){fx_tag}",
        "stats": stats,
    }
