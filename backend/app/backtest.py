"""
Real-Data Backtest: 파이프라인이 낸 최종 SAA·후보 모델·벤치마크 비중을
실제 월간 총수익률에 적용한 사후 시뮬레이션.
  - 'nps' 모드: 국내 ETF 3종(KRW) + 글로벌 18 ETF(USD→KRW 실제 KRW=X 환율 환산 + 환헤지 비율 반영)
  - 'paper' 모드: 미국 18 ETF(USD) 원본 데이터
"""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from app.config import get_asset_classes

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_PATH = DATA_DIR / "etf_monthly_returns.csv"
NPS_DATA_PATH = DATA_DIR / "nps_monthly_returns.csv"
REBALANCE_EVERY_MONTHS = 3  # 분기별 — IPS 기본 리밸런싱 주기와 동일


@lru_cache(maxsize=2)
def load_returns(mode: str = "nps") -> pd.DataFrame:
    """월간 총수익률 패널. NPS 모드는 국내 ETF + KRW=X 포함 CSV를 읽습니다."""
    path = NPS_DATA_PATH if (mode == "nps" and NPS_DATA_PATH.exists()) else DATA_PATH
    return pd.read_csv(path, index_col="month")


def _to_vector(weights: Dict[str, float], tickers: List[str], ticker_by_id: Dict[str, str]) -> np.ndarray:
    col = {t: i for i, t in enumerate(tickers)}
    w = np.zeros(len(tickers))
    for aid, v in weights.items():
        t = ticker_by_id.get(aid)
        if t and t in col:
            w[col[t]] += float(v)
    s = w.sum()
    return w / s if s > 0 else w


def _build_effective_returns(
    panel: pd.DataFrame,
    tickers: List[str],
    asset_classes: List[Dict[str, Any]],
    mode: str,
    fx_hedge_ratio: float,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    NPS 모드에서는 USD 자산을 실제 월간 원/달러 환율(KRW=X)과 환헤지 비율(fx_hedge_ratio)로
    원화(KRW) 수익률로 환산합니다. 국내 KRW 자산은 환위험 0%로 원수익률을 그대로 사용합니다.
    Returns: (effective_returns_matrix, raw_returns_matrix)
    """
    raw = panel[tickers].values.copy()
    if mode != "nps" or "KRW=X" not in panel.columns:
        return raw, raw

    fx = panel["KRW=X"].values  # 월간 USD/KRW 상승률 (+) = 원화 약세(달러 강세)
    currency_by_ticker = {a["ticker"]: a.get("currency", "USD") for a in asset_classes}
    monthly_hedge_cost = (fx_hedge_ratio * 0.0040) / 12.0  # 연 40bps 스왑 비용 * 헤지 비율

    eff = raw.copy()
    for j, t in enumerate(tickers):
        if currency_by_ticker.get(t, "USD") == "USD":
            # 미헤지 비중(1 - h)만큼 실제 원/달러 환율 변동 노출 + 헤지 비중(h)만큼 스왑 비용 반영
            eff[:, j] = (1.0 + raw[:, j]) * (1.0 + (1.0 - fx_hedge_ratio) * fx) - 1.0 - monthly_hedge_cost
    return eff, raw


def _simulate(
    target: np.ndarray,
    eff_returns: np.ndarray,
    cost_bps: float = 10.0,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """분기마다 목표 비중으로 복원하며 거래비용(cost_bps)과 연간 회전율을 계산합니다."""
    net_nav = [100.0]
    gross_nav = [100.0]
    w_net = target.copy()
    w_gross = target.copy()
    rebalance_turnovers = []

    for t, r in enumerate(eff_returns):
        if t > 0 and t % REBALANCE_EVERY_MONTHS == 0:
            turnover = 0.5 * float(np.sum(np.abs(target - w_net)))
            rebalance_turnovers.append(turnover)
            tx_cost = turnover * (cost_bps / 10000.0)
            net_nav[-1] *= (1.0 - tx_cost)
            w_net = target.copy()
            w_gross = target.copy()

        grown_net = w_net * (1.0 + r)
        gn_sum = max(float(grown_net.sum()), 1e-8)
        net_nav.append(net_nav[-1] * gn_sum)
        w_net = grown_net / gn_sum

        grown_g = w_gross * (1.0 + r)
        gg_sum = max(float(grown_g.sum()), 1e-8)
        gross_nav.append(gross_nav[-1] * gg_sum)
        w_gross = grown_g / gg_sum

    avg_q_turnover = float(np.mean(rebalance_turnovers)) if rebalance_turnovers else 0.0
    annual_turnover_pct = round(avg_q_turnover * (12.0 / REBALANCE_EVERY_MONTHS) * 100.0, 2)
    return np.array(net_nav), np.array(gross_nav), annual_turnover_pct


def _metrics(nav: np.ndarray, rf: float) -> Dict[str, float]:
    rets = nav[1:] / nav[:-1] - 1.0
    years = len(rets) / 12.0
    cagr = (nav[-1] / nav[0]) ** (1.0 / years) - 1.0
    vol = float(rets.std(ddof=1) * np.sqrt(12))
    mdd = float((nav / np.maximum.accumulate(nav) - 1.0).min())
    return {
        "cagr_pct": round(float(cagr) * 100, 2),
        "volatility_pct": round(vol * 100, 2),
        "sharpe_ratio": round(float((cagr - rf) / vol), 3) if vol > 0 else 0.0,
        "max_drawdown_pct": round(mdd * 100, 2),
        "final_nav": round(float(nav[-1]), 1),
    }


def run_backtest(
    result: Dict[str, Any],
    cost_bps: float = 10.0,
    fx_hedge_pct: float = 50.0,
) -> Dict[str, Any]:
    mode = result.get("mode", result.get("ips", {}).get("mode", "nps"))
    asset_classes = get_asset_classes(mode)
    ticker_by_id = {a["id"]: a["ticker"] for a in asset_classes}

    panel = load_returns(mode)
    tickers = [a["ticker"] for a in asset_classes if a["ticker"] in panel.columns]
    months = list(panel.index)
    fx_hedge_ratio = max(0.0, min(1.0, fx_hedge_pct / 100.0))

    eff_returns, _ = _build_effective_returns(panel, tickers, asset_classes, mode, fx_hedge_ratio)
    eff_panel = pd.DataFrame(eff_returns, index=months, columns=tickers)

    rf_ticker = "114260.KS" if (mode == "nps" and "114260.KS" in panel.columns) else "BIL"
    rf = float((1.0 + panel[rf_ticker]).prod() ** (12.0 / len(panel)) - 1.0)

    bench = {a["id"]: a.get("bench_weight", 0.0) for a in asset_classes}
    bench_label = "국민연금 기준포트폴리오 (65/35)" if mode == "nps" else "60/40 벤치마크"
    # market_cap 후보가 벤치마크와 완전히 동일한 비중을 가지므로 백테스트 표 중복 행 제거
    portfolios = [
        ("final", "최종 SAA (CIO 앙상블)", "최종안", result["ensemble_step"]["final_portfolio"]["weights"]),
        ("benchmark", bench_label, "벤치마크", bench),
    ] + [
        (k, rep["name"], rep["category"], rep["weights"])
        for k, rep in result["cro_reports"].items()
        if k != "market_cap"
    ]

    series, rows, vectors = {}, [], {}
    for key, name, category, weights in portfolios:
        vectors[key] = _to_vector(weights, tickers, ticker_by_id)
        nav_net, nav_gross, ann_turnover = _simulate(vectors[key], eff_returns, cost_bps=cost_bps)
        series[key] = [round(float(x), 2) for x in nav_net]
        net_m = _metrics(nav_net, rf)
        gross_m = _metrics(nav_gross, rf)
        rows.append({
            "key": key,
            "name": name,
            "category": category,
            "is_final": key == "final",
            "is_benchmark": key == "benchmark",
            "gross_cagr_pct": gross_m["cagr_pct"],
            "annual_turnover_pct": ann_turnover,
            **net_m,
        })
    rows.sort(key=lambda r: r["sharpe_ratio"], reverse=True)

    start_label = str(pd.Period(months[0], freq="M") - 1)
    dates = [start_label] + months
    base_ccy = "KRW (원화 환산 · 실제 KRW=X 연동)" if mode == "nps" else "USD (미 달러 기준)"
    return {
        "mode": mode,
        "base_currency": base_ccy,
        "period": {"start": months[0], "end": months[-1], "months": len(months)},
        "rebalance": (
            f"분기별 리밸런싱 · 거래비용 {cost_bps:g}bps · 원/달러 환헤지 {fx_hedge_pct:g}% (실제 KRW=X 환율 적용)"
            if mode == "nps"
            else f"분기별 리밸런싱 · 거래비용 {cost_bps:g}bps (USD 기준)"
        ),
        "cost_bps": cost_bps,
        "fx_hedge_pct": fx_hedge_pct,
        "risk_free_pct": round(rf * 100, 2),
        "data_source": "Yahoo Finance 배당 포함 수정주가 월봉 (yfinance)",
        "data": _data_status(panel, mode, len(tickers)),
        "tickers": tickers,
        "dates": dates,
        "series": series,
        "rows": rows,
        "assets": _asset_table(eff_panel, vectors["final"], vectors["benchmark"], asset_classes),
        "annual": _annual_returns(eff_panel, dates, series),
    }


def _data_status(panel: pd.DataFrame, mode: str, n_etfs: int) -> Dict[str, Any]:
    path = NPS_DATA_PATH if (mode == "nps" and NPS_DATA_PATH.exists()) else DATA_PATH
    meta_path = path.with_suffix(".meta.json")
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    return {
        "source": meta.get("source", "Yahoo Finance"),
        "method": meta.get("method", ""),
        "fetched_at": meta.get("fetched_at"),
        "file": f"backend/data/{path.name}",
        "rows": int(panel.shape[0]),
        "columns": n_etfs,
        "missing_values": int(panel.isna().sum().sum()),
    }


def _asset_table(
    panel: pd.DataFrame,
    w_final: np.ndarray,
    w_bench: np.ndarray,
    asset_classes: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    info = {a["ticker"]: a for a in asset_classes}
    out = []
    for i, t in enumerate(panel.columns):
        r = panel[t]
        nav = np.concatenate([[100.0], 100.0 * np.cumprod(1.0 + r.values)])
        m = _metrics(nav, 0.0)
        out.append({
            "ticker": t,
            "name": info[t]["name"],
            "category": info[t]["category"],
            "currency": info[t].get("currency", "USD"),
            "final_weight_pct": round(float(w_final[i]) * 100, 2),
            "bench_weight_pct": round(float(w_bench[i]) * 100, 2),
            "cagr_pct": m["cagr_pct"],
            "volatility_pct": m["volatility_pct"],
            "max_drawdown_pct": m["max_drawdown_pct"],
            "best_month": {"month": r.idxmax(), "return_pct": round(float(r.max()) * 100, 2)},
            "worst_month": {"month": r.idxmin(), "return_pct": round(float(r.min()) * 100, 2)},
            "yahoo_url": f"https://finance.yahoo.com/quote/{t}/history/",
        })
    return out


def _annual_returns(panel: pd.DataFrame, dates: List[str], series: Dict[str, List[float]]) -> Dict[str, Any]:
    years = sorted({m[:4] for m in panel.index})
    year_end = {y: max(i for i, d in enumerate(dates) if d[:4] == y) for y in years}
    prev_end = {y: (year_end[years[k - 1]] if k else 0) for k, y in enumerate(years)}

    def portfolio(key: str) -> List[float]:
        nav = series[key]
        return [round((nav[year_end[y]] / nav[prev_end[y]] - 1) * 100, 2) for y in years]

    by_ticker = {
        t: [round(float((1.0 + panel.loc[panel.index.str.startswith(y), t]).prod() - 1.0) * 100, 2) for y in years]
        for t in panel.columns
    }
    return {
        "years": years,
        "months": [int(panel.index.str.startswith(y).sum()) for y in years],
        "final": portfolio("final"),
        "benchmark": portfolio("benchmark"),
        "by_ticker": by_ticker,
    }
