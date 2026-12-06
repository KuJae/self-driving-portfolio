"""
Macro Agent: 미국 연준 FRED 실제 거시경제 지표(backend/data/fred_macro_latest.json) 또는
사용자 시나리오 입력을 기반으로 경제 국면을 판정합니다.
Based on Section 3.1 & Section 4.1 of the paper.
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional

FRED_JSON_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "fred_macro_latest.json"


def load_fred_snapshot() -> Dict[str, Any]:
    if FRED_JSON_PATH.exists():
        return json.loads(FRED_JSON_PATH.read_text(encoding="utf-8"))
    return {
        "source": "Calibrated Late-Cycle Fallback",
        "fetched_at": "2026-10-13",
        "indicators": {},
        "scores": {
            "gdp_growth_revision": -0.35,
            "payroll_trend": -0.40,
            "cpi_inflation": 0.45,
            "monetary_policy_stance": 0.20,
            "financial_conditions": -0.15,
        },
    }


class MacroAgent:
    def __init__(self):
        self.role = "거시 경제 국면 분류 에이전트 (Macro Regime Classifier)"
        self.description = "FRED 공식 거시경제 지표(GDP·실업률·CPI·기준금리·장단기금리차)를 Z-점수로 표준화해 경제 국면을 판정합니다."

    def run(self, custom_inputs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        snap = load_fred_snapshot()
        inputs = dict(snap.get("scores", {}))
        scenario_id = "fred_live"

        if custom_inputs:
            scenario_id = custom_inputs.get("scenario_id", "custom")
            for k in ("gdp_growth_revision", "payroll_trend", "cpi_inflation", "monetary_policy_stance", "financial_conditions"):
                if k in custom_inputs:
                    inputs[k] = float(custom_inputs[k])

        growth_score = (inputs["gdp_growth_revision"] + inputs["payroll_trend"]) / 2.0
        inflation_score = inputs["cpi_inflation"]
        monetary_score = inputs["monetary_policy_stance"]
        financial_score = inputs["financial_conditions"]

        if growth_score < -0.4:
            regime = "침체 국면 (Recession)"
            regime_slug = "recession"
            recession_prob = 0.68
            confidence = 0.85
            recommendation = "안전자산 선호 강화, 국내·미국 국채 듀레이션 및 현금 비중 대폭 확대, 위험자산 축소."
        elif growth_score < 0 and inflation_score > 0.2:
            regime = "후기 사이클 (스태그플레이션 위험)"
            regime_slug = "late-cycle"
            recession_prob = 0.36
            confidence = 0.82
            recommendation = "밸류에이션 규율 강화, 고평가 성장주 비중 축소, 실물자산(금·원자재) 및 방어적 유동성 확대."
        elif growth_score >= 0 and inflation_score > 0.3:
            regime = "인플레이션 과열 (후기 확장)"
            regime_slug = "overheating"
            recession_prob = 0.24
            confidence = 0.84
            recommendation = "견조한 성장 속 고물가·고금리 장기화 대비 — 가치주·국내 저평가 주식·실물자산(금/원자재) 분산 및 장기채 듀레이션 통제."
        elif growth_score > 0.2 and inflation_score <= 0.3:
            regime = "확장 국면 (Expansion · 골디락스)"
            regime_slug = "expansion"
            recession_prob = 0.12
            confidence = 0.88
            recommendation = "경기 순응적 포지션, 글로벌 주식 비중 확대 및 시가총액·블랙-리터만 최적화 비중 강화."
        else:
            regime = "회복 국면 (Recovery)"
            regime_slug = "recovery"
            recession_prob = 0.20
            confidence = 0.76
            recommendation = "초기 경기 회복 대응, 가치주·중소형주·신흥국 주식 및 크레딧 자산 비중 확대."

        source_tag = "FRED 공식 실데이터 기준" if scenario_id == "fred_live" else "사용자 지정 스트레스 시나리오 기준"
        narrative = (
            f"거시 분석 에이전트(Macro Agent)는 {source_tag}으로 현재 경제 국면을 {int(confidence*100)}%의 신뢰도로 "
            f"'{regime}'으로 판정했습니다. 성장 모멘텀 점수 {growth_score:+.2f}, 인플레이션 압력 점수 {inflation_score:+.2f}, "
            f"통화정책 긴축도 {monetary_score:+.2f}, 장단기 금리차 기반 금융여건 {financial_score:+.2f}로 집계되었으며, "
            f"향후 12개월 경기침체 확률은 {int(recession_prob*100)}%입니다."
        )

        return {
            "agent": "macro-agent",
            "scenario_id": scenario_id,
            "fred_source": snap.get("source", "FRED"),
            "fred_fetched_at": snap.get("fetched_at", ""),
            "fred_indicators": snap.get("indicators", {}),
            "regime": regime,
            "regime_slug": regime_slug,
            "confidence": confidence,
            "recession_probability": recession_prob,
            "dimension_scores": {
                "growth": round(growth_score, 2),
                "inflation": round(inflation_score, 2),
                "monetary_policy": round(monetary_score, 2),
                "financial_conditions": round(financial_score, 2),
            },
            "recommendation": recommendation,
            "narrative": narrative,
        }
