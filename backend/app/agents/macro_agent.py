"""
Macro Agent: 미국 연준 FRED 실제 거시경제 지표(backend/data/fred_macro_latest.json) 및
국민연금(NPS) 모드 전용 한국 거시지표(한국은행 기준금리·국내 CPI·원/달러 환율·한미 금리차)를
결합해 경제 국면을 판정합니다.
Based on Section 3.1 & Section 4.1 of the paper.
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional

FRED_JSON_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "fred_macro_latest.json"
KR_JSON_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "kr_macro_latest.json"


def load_kr_snapshot() -> Optional[Dict[str, Any]]:
    """한국은행 ECOS에서 받은 최신 한국 거시지표 (scripts/fetch_kr_macro.py가 생성)."""
    if KR_JSON_PATH.exists():
        return json.loads(KR_JSON_PATH.read_text(encoding="utf-8"))
    return None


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


def build_kr_macro_indicators(scenario_id: str, us_fed_rate: float) -> Dict[str, Dict[str, Any]]:
    """국민연금(NPS) 모드용 한국 거시경제 지표 (실데이터: ECOS JSON, 스트레스 시나리오: 프리셋)."""
    presets = {
        # ECOS JSON이 없을 때만 쓰는 대체값
        "fred_live":   {"bok": 3.25, "kr_cpi": 2.70, "krw_usd": 1315.0, "kr_gdp": 2.1, "as_of": "대체값"},
        "stagflation": {"bok": 3.25, "kr_cpi": 3.60, "krw_usd": 1465.0, "kr_gdp": 1.1, "as_of": "스트레스"},
        "recession":   {"bok": 1.75, "kr_cpi": 1.20, "krw_usd": 1490.0, "kr_gdp": 0.2, "as_of": "스트레스"},
        "expansion":   {"bok": 2.50, "kr_cpi": 2.00, "krw_usd": 1310.0, "kr_gdp": 2.8, "as_of": "스트레스"},
    }
    p = dict(presets.get(scenario_id, presets["fred_live"]))
    as_of = {"bok": p["as_of"], "kr_cpi": p["as_of"], "krw_usd": p["as_of"]}
    if scenario_id == "fred_live":
        snap = load_kr_snapshot()
        if snap:
            ind = snap["indicators"]
            p["bok"], as_of["bok"] = float(ind["BOK_RATE"]["value"]), ind["BOK_RATE"]["as_of"]
            p["kr_cpi"], as_of["kr_cpi"] = float(ind["KR_CPI"]["value"]), ind["KR_CPI"]["as_of"]
            p["krw_usd"], as_of["krw_usd"] = float(ind["KRW_USD"]["value"]), ind["KRW_USD"]["as_of"]
    spread = round(p["bok"] - us_fed_rate, 2)
    return {
        "BOK_RATE": {
            "series_id": "BOK_RATE",
            "label": "한국은행 기준금리 (BOK)",
            "value": p["bok"],
            "unit": "%",
            "as_of": as_of["bok"],
            "score": round((p["bok"] - 2.5) / 1.5, 2),
        },
        "KR_CPI": {
            "series_id": "KR_CPI",
            "label": "한국 소비자물가 (CPI YoY)",
            "value": p["kr_cpi"],
            "unit": "%",
            "as_of": as_of["kr_cpi"],
            "score": round((p["kr_cpi"] - 2.0) / 2.0, 2),
        },
        "KRW_USD": {
            "series_id": "KRW_USD",
            "label": "원/달러 환율 (KRW/USD)",
            "value": p["krw_usd"],
            "unit": "원",
            "as_of": as_of["krw_usd"],
            "score": round((1350.0 - p["krw_usd"]) / 200.0, 2),
        },
        "KR_US_SPREAD": {
            "series_id": "KR_US_SPREAD",
            "label": "한미 기준금리차 (KR-US)",
            "value": spread,
            "unit": "%p",
            "as_of": as_of["bok"],
            "score": round(spread / 2.0, 2),
        },
    }


class MacroAgent:
    def __init__(self):
        self.role = "거시 경제 국면 분류 에이전트 (Macro Regime Classifier)"
        self.description = "FRED 공식 거시경제 지표와 한국 거시지표(BOK·KR CPI·원/달러·한미금리차)를 표준화해 경제 국면을 판정합니다."

    def run(self, custom_inputs: Optional[Dict[str, Any]] = None, mode: str = "nps") -> Dict[str, Any]:
        snap = load_fred_snapshot()
        inputs = dict(snap.get("scores", {}))
        scenario_id = "fred_live"

        if custom_inputs:
            scenario_id = custom_inputs.get("scenario_id", "custom")
            for k in ("gdp_growth_revision", "payroll_trend", "cpi_inflation", "monetary_policy_stance", "financial_conditions"):
                if k in custom_inputs:
                    inputs[k] = float(custom_inputs[k])

        us_fed = float(snap.get("indicators", {}).get("fed_funds", {}).get("value", 3.88))
        if scenario_id == "stagflation":
            us_fed = 4.75
        elif scenario_id == "recession":
            us_fed = 2.50
        elif scenario_id == "expansion":
            us_fed = 3.25

        kr_indicators = build_kr_macro_indicators(scenario_id, us_fed) if mode == "nps" else {}

        growth_score = (inputs["gdp_growth_revision"] + inputs["payroll_trend"]) / 2.0
        inflation_score = inputs["cpi_inflation"]
        monetary_score = inputs["monetary_policy_stance"]
        financial_score = inputs["financial_conditions"]

        # 국민연금(NPS) 모드: 한국 거시 지표(한은 금리·국내 CPI·환율/한미금리차)를 25% 가중 반영
        if mode == "nps" and kr_indicators:
            kr_inf_score = kr_indicators["KR_CPI"]["score"]
            kr_mon_score = kr_indicators["BOK_RATE"]["score"]
            kr_fin_score = (kr_indicators["KRW_USD"]["score"] + kr_indicators["KR_US_SPREAD"]["score"]) / 2.0
            inflation_score = 0.75 * inflation_score + 0.25 * kr_inf_score
            monetary_score = 0.75 * monetary_score + 0.25 * kr_mon_score
            financial_score = 0.75 * financial_score + 0.25 * kr_fin_score

        is_nps = mode == "nps"

        if growth_score < -0.4:
            regime = "침체 국면 (Recession)"
            regime_slug = "recession"
            recession_prob = 0.68
            confidence = 0.85
            recommendation = (
                "안전자산 선호 강화, 국내 국고채·미국 국채 듀레이션 및 현금 비중 대폭 확대, 위험자산 축소."
                if is_nps
                else "안전자산 선호 강화, 미국 중장기 국채 듀레이션 및 현금성 자산(BIL) 비중 대폭 확대, 위험자산 축소."
            )
        elif growth_score < 0 and inflation_score > 0.2:
            regime = "후기 사이클 (스태그플레이션 위험)"
            regime_slug = "late-cycle"
            recession_prob = 0.38
            confidence = 0.82
            recommendation = (
                "밸류에이션 규율 강화, 고평가 성장주 축소, 실물자산(금·원자재) 및 원화 자연헤지·방어적 채권 확대."
                if is_nps
                else "밸류에이션 규율 강화, 고평가 미국 성장주 비중 축소, 실물자산(금·원자재) 및 방어적 유동성 확대."
            )
        elif growth_score >= 0 and inflation_score > 0.25:
            regime = "인플레이션 과열 (후기 확장)"
            regime_slug = "overheating"
            recession_prob = 0.24
            confidence = 0.84
            recommendation = (
                "견조한 성장 속 고물가·고금리 장기화 대비 — 가치주·국내 저평가 주식·실물자산(금/원자재) 분산 및 장기채 듀레이션 통제."
                if is_nps
                else "견조한 성장 속 고물가·고금리 장기화 대비 — 글로벌 가치주·실물자산(금/원자재) 분산 및 장기국채(TLT) 듀레이션 통제."
            )
        elif growth_score > 0.2 and inflation_score <= 0.25:
            regime = "확장 국면 (Expansion · 골디락스)"
            regime_slug = "expansion"
            recession_prob = 0.12
            confidence = 0.88
            recommendation = (
                "경기 순응적 포지션, 국내·해외 주식 비중 확대 및 기준포트폴리오·블랙-리터만 최적화 비중 강화."
                if is_nps
                else "경기 순응적 포지션, 글로벌 주식 비중 확대 및 시가총액·블랙-리터만 최적화 비중 강화."
            )
        else:
            regime = "회복 국면 (Recovery)"
            regime_slug = "recovery"
            recession_prob = 0.20
            confidence = 0.76
            recommendation = "초기 경기 회복 대응, 가치주·중소형주·신흥국 주식 및 크레딧 자산 비중 확대."

        source_tag = (
            "FRED 공식 지표 + 한국 거시지표(BOK·원/달러) 기준"
            if (scenario_id == "fred_live" and is_nps)
            else "FRED 공식 실데이터 기준"
            if scenario_id == "fred_live"
            else "사용자 지정 스트레스 시나리오 기준"
        )
        kr_note = ""
        if is_nps and kr_indicators:
            kr_note = (
                f" 한국 거시 여건은 한은 기준금리 {kr_indicators['BOK_RATE']['value']}%, "
                f"국내 CPI {kr_indicators['KR_CPI']['value']}%, 원/달러 {kr_indicators['KRW_USD']['value']:,.0f}원"
                f"(한미 금리차 {kr_indicators['KR_US_SPREAD']['value']:+.2f}%p)이 반영되었습니다."
            )

        narrative = (
            f"거시 분석 에이전트(Macro Agent)는 {source_tag}으로 현재 경제 국면을 {int(confidence*100)}%의 신뢰도로 "
            f"'{regime}'으로 판정했습니다. 성장 모멘텀 점수 {growth_score:+.2f}, 인플레이션 압력 점수 {inflation_score:+.2f}, "
            f"통화정책 긴축도 {monetary_score:+.2f}, 금융여건 {financial_score:+.2f}로 집계되었으며, "
            f"향후 12개월 경기침체 확률은 {int(recession_prob*100)}%입니다.{kr_note}"
        )

        kr_snap = load_kr_snapshot() if (is_nps and scenario_id == "fred_live") else None
        return {
            "agent": "macro-agent",
            "kr_source": kr_snap.get("source") if kr_snap else ("스트레스 시나리오 프리셋" if is_nps else ""),
            "kr_fetched_at": kr_snap.get("fetched_at") if kr_snap else "",
            "scenario_id": scenario_id,
            "fred_source": snap.get("source", "FRED"),
            "fred_fetched_at": snap.get("fetched_at", ""),
            "fred_indicators": snap.get("indicators", {}),
            "kr_indicators": kr_indicators,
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
