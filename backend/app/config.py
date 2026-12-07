"""
Configuration and IPS (Investment Policy Statement) definitions
Supports dual mode:
  1) 'nps' (기본 실무 모드): 국민연금 기준포트폴리오 (위험 65% / 안전 35%) + 국내자산(KOSPI200·국고채 3Y/10Y) + 핵심 8개 모델(TPA·적대적분산기 포함) + 원화(KRW) 환산
  2) 'paper' (논문 재현 모드): Andrew Ang et al. (2026) 원문 미국 18 ETF (USD) + 60/40 벤치마크 + 21개 전체 모델
"""

from typing import List, Dict, Any
from pydantic import BaseModel, Field

# 18 Liquid Global Asset Classes (Andrew Ang et al. 2026, Exhibit 11)
ASSET_CLASSES: List[Dict[str, Any]] = [
    # 주식군 (6)
    {"id": "us_large_cap", "name": "미국 대형주 (S&P 500)", "ticker": "SPY", "category": "주식", "currency": "USD", "bench_weight": 0.35, "cape_historical": 25.4},
    {"id": "us_growth", "name": "미국 성장주", "ticker": "VUG", "category": "주식", "currency": "USD", "bench_weight": 0.10, "cape_historical": 31.2},
    {"id": "us_value", "name": "미국 가치주", "ticker": "VTV", "category": "주식", "currency": "USD", "bench_weight": 0.10, "cape_historical": 18.5},
    {"id": "us_small_cap", "name": "미국 중소형주 (러셀 2000)", "ticker": "IWM", "category": "주식", "currency": "USD", "bench_weight": 0.05, "cape_historical": 19.8},
    {"id": "intl_dev", "name": "선진국 주식 (EAFE)", "ticker": "EFA", "category": "주식", "currency": "USD", "bench_weight": 0.00, "cape_historical": 15.2},
    {"id": "emg_mkts", "name": "신흥국 주식 (EM)", "ticker": "EEM", "category": "주식", "currency": "USD", "bench_weight": 0.00, "cape_historical": 13.1},

    # 채권군 (8)
    {"id": "sh_treas", "name": "미국 단기국채 (1-3년)", "ticker": "SHY", "category": "채권", "currency": "USD", "bench_weight": 0.05, "duration": 1.9},
    {"id": "int_treas", "name": "미국 중기국채 (7-10년)", "ticker": "IEF", "category": "채권", "currency": "USD", "bench_weight": 0.20, "duration": 7.4},
    {"id": "lt_treas", "name": "미국 장기국채 (20년+)", "ticker": "TLT", "category": "채권", "currency": "USD", "bench_weight": 0.05, "duration": 16.8},
    {"id": "ig_corps", "name": "투자등급 회사채 (IG)", "ticker": "LQD", "category": "채권", "currency": "USD", "bench_weight": 0.05, "duration": 8.1},
    {"id": "hy_corps", "name": "하이일드 회사채 (HY)", "ticker": "HYG", "category": "채권", "currency": "USD", "bench_weight": 0.02, "duration": 3.8},
    {"id": "intl_sov", "name": "해외 선진국 국채", "ticker": "BNDX", "category": "채권", "currency": "USD", "bench_weight": 0.03, "duration": 7.0},
    {"id": "intl_corps", "name": "해외 회사채", "ticker": "PICB", "category": "채권", "currency": "USD", "bench_weight": 0.00, "duration": 6.5},
    {"id": "usd_em_debt", "name": "신흥국 달러표시 채권", "ticker": "EMB", "category": "채권", "currency": "USD", "bench_weight": 0.00, "duration": 6.9},

    # 실물자산 및 현금 (4)
    {"id": "gold", "name": "금 (Gold)", "ticker": "GLD", "category": "실물자산", "currency": "USD", "bench_weight": 0.00},
    {"id": "commodities", "name": "원자재 (Commodities)", "ticker": "DBC", "category": "실물자산", "currency": "USD", "bench_weight": 0.00},
    {"id": "reits", "name": "글로벌 리츠 (부동산)", "ticker": "VNQ", "category": "실물자산", "currency": "USD", "bench_weight": 0.00, "cape_historical": 22.0},
    {"id": "cash", "name": "현금성 자산 (초단기채)", "ticker": "BIL", "category": "현금", "currency": "USD", "bench_weight": 0.00, "duration": 0.1},
]

# 국민연금(NPS) 실무 모드 전용: 국내주식·국내국고채 3종 + 글로벌 18 ETF = 21개 자산
# 기준포트폴리오(위험자산 65% / 안전자산 35%):
#   위험자산 65% = 국내주식 15% + 해외주식 35% + 대체/실물 15%
#   안전자산 35% = 국내채권 27% + 해외채권 8%
_NPS_BENCH_WEIGHTS: Dict[str, float] = {
    "kr_equity": 0.15,
    "us_large_cap": 0.18,
    "us_growth": 0.04,
    "us_value": 0.04,
    "intl_dev": 0.06,
    "emg_mkts": 0.03,
    "reits": 0.10,
    "gold": 0.03,
    "commodities": 0.02,
    "kr_bond_short": 0.12,
    "kr_bond_long": 0.15,
    "int_treas": 0.05,
    "ig_corps": 0.03,
}

DOMESTIC_ASSET_CLASSES: List[Dict[str, Any]] = [
    {"id": "kr_equity", "name": "국내주식 (KOSPI 200)", "ticker": "069500.KS", "category": "주식", "currency": "KRW", "bench_weight": 0.15, "cape_historical": 11.2},
    {"id": "kr_bond_short", "name": "국내 국고채 3년 (단기)", "ticker": "114260.KS", "category": "채권", "currency": "KRW", "bench_weight": 0.12, "duration": 2.7},
    {"id": "kr_bond_long", "name": "국내 국고채 10년 (장기)", "ticker": "148070.KS", "category": "채권", "currency": "KRW", "bench_weight": 0.15, "duration": 8.4},
]

NPS_ASSET_CLASSES: List[Dict[str, Any]] = DOMESTIC_ASSET_CLASSES + [
    {**a, "bench_weight": _NPS_BENCH_WEIGHTS.get(a["id"], 0.0)}
    for a in ASSET_CLASSES
]

# 국민연금 실무 모드 핵심 8개 모델 (4대 패밀리 정예 + TPA + 적대적 분산기)
NPS_CORE_MODEL_KEYS: List[str] = [
    "market_cap",              # A: 기준포트폴리오 (65/35)
    "equal_weight",            # A: 동일가중 (1/N)
    "max_sharpe",              # B: 최대 샤프 (마코위츠 MVO)
    "black_litterman",         # B: 정식 베이지안 블랙-리터만 (Π+Q+Ω)
    "risk_parity",             # C: 위험균형 (Risk Parity)
    "cvar_opt",                # D: CVaR 꼬리위험 최적화
    "tpa",                     # D: 통합 포트폴리오 배분 (TPA)
    "adversarial_diversifier", # D: 적대적 분산기 (Adversarial Diversifier)
]


def get_asset_classes(mode: str = "nps") -> List[Dict[str, Any]]:
    return NPS_ASSET_CLASSES if mode == "nps" else ASSET_CLASSES


class IPSConfig(BaseModel):
    """Investment Policy Statement governing the autonomous multi-agent pipeline"""
    mode: str = Field(default="nps", description="운용 모드 ('nps': 국민연금 65/35 핵심 8모델, 'paper': 논문 60/40 21모델)")
    universe_ids: List[str] = Field(
        default_factory=lambda: [a["id"] for a in NPS_ASSET_CLASSES],
        description="포트폴리오 투자 가능 자산군 유니버스"
    )
    target_real_return: float = Field(default=3.5, description="목표 실질 수익률 (CPI + X%)")
    cpi_estimate: float = Field(default=2.3, description="예상 기준 CPI 인플레이션율 (%)")
    volatility_min: float = Field(default=7.5, description="최소 허용 변동성 (%)")
    volatility_max: float = Field(default=12.5, description="최대 허용 변동성 (%)")
    max_drawdown_limit: float = Field(default=-25.0, description="최대 허용 낙폭(MDD) 한도 (%)")
    tracking_error_limit: float = Field(default=6.0, description="기준포트폴리오 대비 사전 트래킹 에러 한도 (%)")
    equity_min: float = Field(default=25.0, description="최소 주식 비중 (%)")
    equity_max: float = Field(default=65.0, description="최대 주식 비중 (%)")
    bond_min: float = Field(default=20.0, description="최소 채권 비중 (%)")
    bond_max: float = Field(default=60.0, description="최대 채권 비중 (%)")
    alt_min: float = Field(default=0.0, description="최소 대체/실물자산 비중 (비유동성 하한, %)")
    alt_max: float = Field(default=25.0, description="최대 대체/실물자산 비중 (비유동성 상한, %)")
    domestic_equity_max: float = Field(default=25.0, description="국내주식 집중도 상한 (%)")
    fx_hedge_ratio: float = Field(default=50.0, description="전략적 원/달러 환헤지 비율 (0 / 50 / 100%)")
    cash_min: float = Field(default=2.0, description="최소 현금 버퍼 비중 (%)")
    rebalance_frequency: str = Field(default="분기별 (Quarterly)", description="정기 리밸런싱 주기")
    autonomy_level: str = Field(default="L3 (조건부 자율화 - 위원회 최종 승인)", description="SAE J3016 자율주행 단계")


def get_default_ips(mode: str = "nps") -> IPSConfig:
    if mode == "paper":
        return IPSConfig(
            mode="paper",
            universe_ids=[a["id"] for a in ASSET_CLASSES],
            target_real_return=3.5,
            cpi_estimate=2.5,
            volatility_min=8.0,
            volatility_max=12.0,
            max_drawdown_limit=-25.0,
            tracking_error_limit=6.0,
            equity_min=25.0,
            equity_max=65.0,
            bond_min=15.0,
            bond_max=65.0,
            alt_min=0.0,
            alt_max=30.0,
            domestic_equity_max=100.0,
            fx_hedge_ratio=0.0,
            cash_min=2.0,
            autonomy_level="L3 (조건부 자율화 - 위원회 최종 승인)",
        )
    return IPSConfig()


DEFAULT_IPS = get_default_ips("nps")
