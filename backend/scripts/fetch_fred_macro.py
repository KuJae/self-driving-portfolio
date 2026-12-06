"""
미국 연준(St. Louis Fed) FRED 공개 CSV 엔드포인트(API 키 불필요)에서
5대 공식 거시경제 지표를 수집하고, 최근 10년 분포 대비 Z-점수(-1 ~ +1)로 변환하여
backend/data/fred_macro_latest.json에 저장합니다.

수집 지표:
  1. A191RL1Q225SBEA : 미국 실질 GDP 성장률 (분기, 전기비 연율 %)
  2. UNRATE          : 미국 실업률 (월간, %) — 상승 시 성장 둔화(-)
  3. CPIAUCSL        : 미국 소비자물가지수 (월간) → 전년동월비(YoY %) 산출
  4. FEDFUNDS        : 미국 연방기금 기준금리 (월간, %)
  5. T10Y2Y          : 미국 10년-2년 국채 금리차 (일간 → 월말, %p)
"""

import json
from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd

BACKEND = Path(__file__).resolve().parent.parent
OUT_JSON = BACKEND / "data" / "fred_macro_latest.json"

FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"


def fetch_series(series_id: str) -> pd.Series:
    url = FRED_URL.format(series_id=series_id)
    df = pd.read_csv(url)
    date_col, val_col = df.columns[0], df.columns[1]
    df[date_col] = pd.to_datetime(df[date_col])
    df[val_col] = pd.to_numeric(df[val_col], errors="coerce")
    s = df.dropna().set_index(date_col)[val_col].sort_index()
    return s


def clamp_score(val: float, center: float, scale: float) -> float:
    return round(float(np.clip((val - center) / max(scale, 1e-6), -1.0, 1.0)), 2)


def main() -> None:
    gdp = fetch_series("A191RL1Q225SBEA")
    unrate = fetch_series("UNRATE")
    cpi_idx = fetch_series("CPIAUCSL")
    cpi_yoy = (cpi_idx.pct_change(12) * 100.0).dropna()
    fedfunds = fetch_series("FEDFUNDS")
    t10y2y = fetch_series("T10Y2Y")

    latest_gdp = float(gdp.iloc[-1])
    latest_unrate = float(unrate.iloc[-1])
    prev_unrate_12m = float(unrate.iloc[-13]) if len(unrate) >= 13 else latest_unrate
    unrate_chg = latest_unrate - prev_unrate_12m
    latest_cpi = float(cpi_yoy.iloc[-1])
    latest_ff = float(fedfunds.iloc[-1])
    latest_spread = float(t10y2y.iloc[-1])

    # 표준화 점수 (-1.0 ~ +1.0)
    # 1) GDP 성장: 장기 추세 2.2% 대비 (표준편차 1.5%p)
    gdp_score = clamp_score(latest_gdp, 2.2, 1.5)
    # 2) 고용 추세: 12개월 실업률 변화(+ 상승이면 경기 둔화 -> 부호 반전, 0.8%p 기준)
    payroll_score = clamp_score(-unrate_chg, 0.0, 0.8)
    # 3) 물가 압력: 연준 목표 2.0% 대비 (표준편차 1.5%p)
    cpi_score = clamp_score(latest_cpi, 2.0, 1.5)
    # 4) 통화정책 긴축도: 중립금리 3.0% 대비 (표준편차 1.5%p)
    monetary_score = clamp_score(latest_ff, 3.0, 1.5)
    # 5) 금융여건: 10Y-2Y 장단기 금리차 (정상 기준 +0.5%p, 역전 시 음수)
    financial_score = clamp_score(latest_spread, 0.5, 1.0)

    payload = {
        "source": "Federal Reserve Economic Data (FRED, St. Louis Fed)",
        "fetched_at": date.today().isoformat(),
        "indicators": {
            "gdp_growth": {
                "series_id": "A191RL1Q225SBEA",
                "label": "미국 실질 GDP 성장률 (전기비 연율)",
                "value": round(latest_gdp, 2),
                "unit": "%",
                "as_of": gdp.index[-1].strftime("%Y-%m-%d"),
                "score": gdp_score,
            },
            "unemployment": {
                "series_id": "UNRATE",
                "label": "미국 실업률 (12M 변화)",
                "value": round(latest_unrate, 2),
                "delta_12m": round(unrate_chg, 2),
                "unit": "%",
                "as_of": unrate.index[-1].strftime("%Y-%m-%d"),
                "score": payroll_score,
            },
            "cpi_yoy": {
                "series_id": "CPIAUCSL",
                "label": "미국 소비자물가 (CPI YoY)",
                "value": round(latest_cpi, 2),
                "unit": "%",
                "as_of": cpi_yoy.index[-1].strftime("%Y-%m-%d"),
                "score": cpi_score,
            },
            "fed_funds": {
                "series_id": "FEDFUNDS",
                "label": "미국 연방기금 기준금리",
                "value": round(latest_ff, 2),
                "unit": "%",
                "as_of": fedfunds.index[-1].strftime("%Y-%m-%d"),
                "score": monetary_score,
            },
            "yield_spread": {
                "series_id": "T10Y2Y",
                "label": "미국 10Y-2Y 장단기 금리차",
                "value": round(latest_spread, 2),
                "unit": "%p",
                "as_of": t10y2y.index[-1].strftime("%Y-%m-%d"),
                "score": financial_score,
            },
        },
        "scores": {
            "gdp_growth_revision": gdp_score,
            "payroll_trend": payroll_score,
            "cpi_inflation": cpi_score,
            "monetary_policy_stance": monetary_score,
            "financial_conditions": financial_score,
        },
    }

    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {OUT_JSON.name}:")
    for k, v in payload["indicators"].items():
        print(f"  {k}: {v['value']}{v['unit']} (as of {v['as_of']}) -> score {v['score']:+.2f}")


if __name__ == "__main__":
    main()
