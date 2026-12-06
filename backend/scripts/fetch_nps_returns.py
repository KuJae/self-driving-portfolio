"""
국민연금(NPS) 실무 모드용 국내 ETF 3종(069500.KS, 114260.KS, 148070.KS) 및
원/달러 환율(KRW=X)의 159개월 월간 수익률을 야후 파이낸스에서 수집하여
기존 18개 글로벌 ETF CSV와 병합해 backend/data/nps_monthly_returns.csv로 저장합니다.
(KRW=X는 야후 월봉의 2015~2017년 소수점 오류를 피하기 위해 일봉에서 500원 미만 이상치를 제거 후 월말 종가로 집계합니다.)
"""

import json
from datetime import date
from pathlib import Path
import pandas as pd
import yfinance as yf

BACKEND = Path(__file__).resolve().parent.parent
BASE_CSV = BACKEND / "data" / "etf_monthly_returns.csv"
OUT_CSV = BACKEND / "data" / "nps_monthly_returns.csv"
OUT_META = BACKEND / "data" / "nps_monthly_returns.meta.json"

KR_ETFS = ["069500.KS", "114260.KS", "148070.KS"]


def main() -> None:
    base = pd.read_csv(BASE_CSV, index_col="month")

    # 1) 국내 ETF 3종 월간 수정 총수익률
    px_etf = yf.download(
        KR_ETFS,
        start="2013-01-01",
        interval="1mo",
        auto_adjust=True,
        progress=False,
        threads=False,
    )["Close"]
    ret_etf = px_etf[KR_ETFS].pct_change(fill_method=None)
    ret_etf.index = ret_etf.index.strftime("%Y-%m")

    # 2) 원/달러 환율(KRW=X): 일봉 다운로드 → 명백한 소수점 오류(<500원) 제거 → 월말 종가 리샘플링
    px_fx_d = yf.download(
        "KRW=X",
        start="2013-01-01",
        interval="1d",
        auto_adjust=True,
        progress=False,
        threads=False,
    )["Close"].squeeze()
    px_fx_d = px_fx_d[(px_fx_d > 500.0) & (px_fx_d < 3000.0)]
    px_fx_m = px_fx_d.resample("ME").last()
    ret_fx = px_fx_m.pct_change(fill_method=None).rename("KRW=X")
    ret_fx.index = ret_fx.index.strftime("%Y-%m")

    merged = base.join(ret_etf, how="left").join(ret_fx, how="left").round(6)
    missing = int(merged.isna().sum().sum())
    assert missing == 0, f"결측치 발견: {missing}건"
    assert merged["KRW=X"].abs().max() < 0.20, f"KRW=X 이상치 잔존: {merged['KRW=X'].abs().max()}"

    merged.to_csv(OUT_CSV)
    OUT_META.write_text(
        json.dumps(
            {
                "source": "Yahoo Finance (글로벌 18 ETF + 국내 ETF 3종 + USD/KRW 환율)",
                "method": "yfinance 월간 수정 총수익률 + KRW=X 일봉 정제(500~3000원 필터) 월말 종가 변화율",
                "fetched_at": date.today().isoformat(),
                "domestic_tickers": KR_ETFS,
                "fx_ticker": "KRW=X",
                "total_etfs": 21,
                "first_month": merged.index[0],
                "last_month": merged.index[-1],
                "months": len(merged),
                "missing_values": missing,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Saved {OUT_CSV.name}: {merged.shape[0]} months x {merged.shape[1]} cols (missing={missing})")
    print(f"KRW=X monthly return range: {merged['KRW=X'].min()*100:.2f}% ~ {merged['KRW=X'].max()*100:.2f}%")


if __name__ == "__main__":
    main()
