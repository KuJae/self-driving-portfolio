"""
FastAPI Server for Self-Driving Portfolio Agentic Architecture.
Supports dual modes:
  - 'nps' (default): 국민연금 기준포트폴리오 (65/35) · 국내주식/국고채 포함 · 핵심 8모델(TPA·적대적분산기 포함) · 실제 KRW=X 환율 백테스트
  - 'paper': Andrew Ang et al. (2026) 원문 재현 · 60/40 · 미국 18 ETF · 21모델
"""

from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from app.config import IPSConfig, get_default_ips, get_asset_classes
from app.pipeline import SelfDrivingPortfolioPipeline
from app.backtest import run_backtest, DATA_PATH, NPS_DATA_PATH

app = FastAPI(
    title="The Self-Driving Portfolio API",
    description="NPS Reference Portfolio & Paper Reproduction Multi-Agent SAA System",
    version="2.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RunPipelineRequest(BaseModel):
    ips: Optional[IPSConfig] = None
    custom_macro: Optional[Dict[str, Any]] = None
    mode: Optional[str] = None


# 모드별 최신 파이프라인 결과 캐시 및 Meta-Agent 실행 이력(Run History)
LATEST_RESULTS: Dict[str, Any] = {}
RUN_HISTORY: List[Dict[str, Any]] = []


def _record_history(result: Dict[str, Any]) -> None:
    fp = result["ensemble_step"]["final_portfolio"]
    gov = result.get("governance", {})
    entry = {
        "run_id": len(RUN_HISTORY) + 1,
        "timestamp": result.get("timestamp", ""),
        "mode": result.get("mode", "nps"),
        "scenario_id": result["macro_step"].get("scenario_id", "fred_live"),
        "regime": result["macro_step"].get("regime", ""),
        "fx_hedge_ratio": result["ips"].get("fx_hedge_ratio", 50.0),
        "expected_return_pct": fp["expected_return_pct"],
        "volatility_pct": fp["volatility_pct"],
        "sharpe_ratio": fp["sharpe_ratio"],
        "tracking_error_pct": fp["tracking_error_pct"],
        "equity_pct": fp["category_exposures"]["equity"],
        "eligible_str": f"{gov.get('eligible_count', '-')}/{gov.get('candidate_count', '-')}",
        "status": gov.get("status", "approved"),
    }
    RUN_HISTORY.insert(0, entry)
    if len(RUN_HISTORY) > 25:
        RUN_HISTORY.pop()


def _get_or_run(mode: str = "nps") -> Dict[str, Any]:
    m = "paper" if mode == "paper" else "nps"
    if m not in LATEST_RESULTS:
        pipeline = SelfDrivingPortfolioPipeline(get_default_ips(m))
        res = pipeline.run()
        LATEST_RESULTS[m] = res
        _record_history(res)
    return LATEST_RESULTS[m]


@app.on_event("startup")
def startup_event():
    _get_or_run("nps")
    _get_or_run("paper")


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "architecture": "Multi-Agent SAA Pipeline (NPS 8-Model + Paper 21-Model Dual Mode)",
        "modes": ["nps", "paper"],
    }


@app.get("/api/ips/default")
def get_default_ips_endpoint(mode: str = "nps"):
    m = "paper" if mode == "paper" else "nps"
    return {
        "mode": m,
        "ips": get_default_ips(m).dict(),
        "asset_classes": get_asset_classes(m),
    }


@app.get("/api/pipeline/latest")
def get_latest_run(mode: str = "nps"):
    return _get_or_run(mode)


@app.get("/api/pipeline/history")
def get_run_history():
    return {"history": RUN_HISTORY}


@app.post("/api/pipeline/run")
def run_pipeline(payload: RunPipelineRequest):
    try:
        m = payload.mode or (payload.ips.mode if payload.ips else "nps")
        m = "paper" if m == "paper" else "nps"
        ips_to_use = payload.ips or get_default_ips(m)
        ips_to_use.mode = m
        pipeline = SelfDrivingPortfolioPipeline(ips_to_use)
        result = pipeline.run(payload.custom_macro)
        LATEST_RESULTS[m] = result
        _record_history(result)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/backtest")
def get_backtest(mode: str = "nps", cost_bps: float = 10.0, fx_hedge: float = 50.0):
    """선택 모드(nps / paper)의 최신 파이프라인 비중으로 실데이터 백테스트를 수행합니다."""
    return run_backtest(_get_or_run(mode), cost_bps=cost_bps, fx_hedge_pct=fx_hedge)


@app.get("/api/backtest/data.csv")
def download_backtest_data(mode: str = "nps"):
    path = NPS_DATA_PATH if (mode == "nps" and NPS_DATA_PATH.exists()) else DATA_PATH
    return FileResponse(path, media_type="text/csv", filename=path.name)


STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="dashboard")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
