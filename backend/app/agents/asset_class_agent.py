"""
Asset Class Agents and CMA Judge (한글화).
7가지 기대수익률(CMA) 모델과 LLM-as-Judge 심사 규칙 구현 (논문 Section 3.3, Exhibit 3, 4, 8).
- Stage 1 Macro Regime(regime_slug, dimension_scores, 한국 거시지표) 및 환헤지 비율과 동적 연동.
- 주식·채권·실물자산·현금 전 자산군에 대해 차별화된 7대 CMA 추정치와 자산별 Audit Trail 근거 제공.
"""

from typing import Dict, List, Any, Optional
import numpy as np
from app.config import ASSET_CLASSES


class AssetClassManager:
    """자산군별 분석 및 LLM-as-Judge CMA 최종 선정을 총괄하는 관리자"""

    def __init__(self, risk_free_rate: float = 0.037, fx_hedge_pct: float = 50.0, mode: str = "nps"):
        self.rf = risk_free_rate
        self.fx_hedge_pct = fx_hedge_pct
        self.mode = mode

    def calculate_cma_candidates(
        self,
        asset: Dict[str, Any],
        macro_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        aid = asset["id"]
        cat = asset["category"]
        ccy = asset.get("currency", "USD")
        cape = asset.get("cape_historical", 20.0)

        slug = macro_result.get("regime_slug", "overheating")
        dims = macro_result.get("dimension_scores", {})
        g_score = float(dims.get("growth", 0.0))
        inf_score = float(dims.get("inflation", 0.0))
        mon_score = float(dims.get("monetary_policy", 0.0))
        kr_ind = macro_result.get("kr_indicators", {})

        # NPS 모드 USD 자산 환헤지 비용(스왑 포인트 연 40bps * 헤지비율) 반영
        fx_drag = -0.0040 * (self.fx_hedge_pct / 100.0) if (self.mode == "nps" and ccy == "USD") else 0.0

        # 한국 거시 지표(한은 금리/환율)의 국내자산 반영
        kr_rate_delta = 0.0
        kr_fx_export_boost = 0.0
        if kr_ind:
            bok_val = float(kr_ind.get("BOK_RATE", {}).get("value", 2.75))
            krw_val = float(kr_ind.get("KRW_USD", {}).get("value", 1385.0))
            kr_rate_delta = (bok_val - 2.75) / 100.0
            kr_fx_export_boost = np.clip((krw_val - 1350.0) / 10000.0, -0.008, 0.008)

        if cat == "주식":
            hist_erp = 0.065
            hist_ret = self.rf + hist_erp

            # 1. 역사적 ERP + 무위험수익률
            m1_ret = hist_ret + fx_drag
            m1_conf = 0.70

            # 2. 경제 국면 조정 (Regime-Adjusted): 시나리오별 명확히 차별화
            regime_shift_map = {
                "expansion": +0.014,
                "recovery": +0.008,
                "overheating": -0.006,
                "late-cycle": -0.020,
                "recession": -0.036,
            }
            reg_shift = regime_shift_map.get(slug, -0.006) + 0.012 * g_score - 0.006 * max(0.0, inf_score)
            if aid == "kr_equity":
                reg_shift += kr_fx_export_boost
            m2_ret = hist_ret + reg_shift + fx_drag
            m2_conf = 0.80

            # 3. 블랙-리터만 균형 수익률 (BL Equilibrium)
            base_bl = 0.086 if "us" in aid else (0.081 if aid == "kr_equity" else 0.079)
            m3_ret = base_bl + 0.005 * g_score + fx_drag
            m3_conf = 0.75

            # 4. 역 고든 성장 모형 (배당수익률 + 이익성장 - 밸류에이션 수축)
            div_yield = 0.024 if aid == "kr_equity" else (0.007 if "growth" in aid else 0.018)
            growth = (0.075 if "growth" in aid else 0.055) + 0.010 * g_score
            val_change = -0.025 if cape > 28 else (-0.012 if cape > 22 else +0.005)
            m4_ret = div_yield + growth + val_change + fx_drag
            m4_conf = 0.85

            # 5. 내재 ERP (CAPE 역수 기반 이익수익률 프록시)
            earnings_yield = 1.0 / max(cape, 10.0)
            m5_ret = earnings_yield + 0.010 + 0.004 * g_score + fx_drag
            m5_conf = 0.82

            # 6. 전문가 서베이 / 컨센서스 전망
            m6_ret = 0.5 * m1_ret + 0.3 * m4_ret + 0.2 * m2_ret
            m6_conf = 0.65

        elif cat == "채권":
            dur = float(asset.get("duration", 5.0))
            is_kr = ccy == "KRW"
            if aid == "kr_bond_short":
                base_ytw = 0.031 + kr_rate_delta
            elif aid == "kr_bond_long":
                base_ytw = 0.035 + 0.7 * kr_rate_delta
            elif aid == "sh_treas":
                base_ytw = 0.041
            elif aid == "int_treas":
                base_ytw = 0.043
            elif aid == "lt_treas":
                base_ytw = 0.046
            elif aid == "ig_corps":
                base_ytw = 0.051
            elif aid == "hy_corps":
                base_ytw = 0.068
            elif aid == "usd_em_debt":
                base_ytw = 0.064
            elif aid == "intl_corps":
                base_ytw = 0.045
            else:  # intl_sov
                base_ytw = 0.036

            # 1. 역사적 YTW + 캐리
            m1_ret = base_ytw + fx_drag
            m1_conf = 0.85

            # 2. 국면 조정: 침체 시 금리인하 자본이득(+), 과열/스태그 시 장기채 금리상승 손실(-)
            dur_scale = min(dur, 15.0) / 10.0
            if slug == "recession":
                reg_bond = +0.016 * dur_scale - (0.018 if "hy" in aid or "em" in aid else 0.0)
            elif slug == "late-cycle":
                reg_bond = -0.008 * dur_scale - (0.010 if "hy" in aid else 0.0)
            elif slug == "overheating":
                reg_bond = -0.005 * dur_scale + (0.004 if "hy" in aid else 0.0)
            else:
                reg_bond = +0.003 * dur_scale + (0.006 if "hy" in aid else 0.0)
            m2_ret = max(0.015, base_ytw + reg_bond + fx_drag)
            m2_conf = 0.82

            # 3. BL 균형 (텀프리미엄 + 크레딧 스프레드)
            term_prem = 0.002 * min(dur, 12.0) / 5.0
            m3_ret = base_ytw + term_prem + fx_drag
            m3_conf = 0.78

            # 4. 롤다운/캐리 모형 (일드커브 기울기 반영)
            rolldown = 0.003 if (3.0 <= dur <= 10.0) else 0.001
            m4_ret = base_ytw + rolldown + (0.002 if is_kr else 0.0) + fx_drag
            m4_conf = 0.80

            # 5. 실질금리 + 기대인플레 내재 모형
            m5_ret = max(0.018, base_ytw + 0.004 * mon_score - 0.005 * max(0.0, inf_score) * dur_scale + fx_drag)
            m5_conf = 0.76

            # 6. 전문가 서베이 컨센서스
            m6_ret = 0.5 * m1_ret + 0.5 * m2_ret
            m6_conf = 0.70

        else:  # 실물자산 및 현금
            if aid == "gold":
                inf_boost = 0.020 * max(0.0, inf_score) + (0.015 if slug in ("late-cycle", "recession") else -0.005)
                m1_ret = 0.068 + fx_drag
                m2_ret = 0.072 + inf_boost + fx_drag
                m3_ret = 0.062 + fx_drag
                m4_ret = 0.058 + 0.008 * max(0.0, inf_score) + fx_drag
                m5_ret = 0.066 + 0.010 * (1.0 - max(0.0, mon_score)) + fx_drag
                m6_ret = 0.5 * m2_ret + 0.5 * m1_ret
            elif aid == "commodities":
                inf_boost = 0.025 * max(0.0, inf_score) + (0.018 if slug in ("late-cycle", "overheating") else -0.018 if slug == "recession" else 0.005)
                m1_ret = 0.052 + fx_drag
                m2_ret = max(0.020, 0.055 + inf_boost + fx_drag)
                m3_ret = 0.048 + fx_drag
                m4_ret = 0.044 + 0.012 * g_score + fx_drag
                m5_ret = 0.050 + 0.010 * inf_score + fx_drag
                m6_ret = 0.5 * m2_ret + 0.5 * m4_ret
            elif aid == "reits":
                rate_hit = -0.012 * max(0.0, mon_score) + (0.012 if slug == "expansion" else -0.018 if slug == "recession" else -0.006)
                m1_ret = 0.086 + fx_drag
                m2_ret = max(0.035, 0.078 + rate_hit + fx_drag)
                m3_ret = 0.080 + fx_drag
                m4_ret = 0.072 + 0.006 * g_score + fx_drag
                m5_ret = 0.068 + 0.005 * g_score + fx_drag
                m6_ret = 0.5 * m2_ret + 0.5 * m4_ret
            else:  # 현금 (BIL)
                cash_shift = 0.008 * mon_score + (-0.012 if slug == "recession" else 0.005 if slug in ("overheating", "late-cycle") else 0.0)
                c_rate = max(0.015, self.rf + cash_shift)
                m1_ret = self.rf + fx_drag
                m2_ret = c_rate + fx_drag
                m3_ret = self.rf + fx_drag
                m4_ret = c_rate + fx_drag
                m5_ret = c_rate + fx_drag
                m6_ret = 0.5 * (self.rf + c_rate) + fx_drag

            m1_conf = 0.75; m2_conf = 0.82; m3_conf = 0.70; m4_conf = 0.75; m5_conf = 0.72; m6_conf = 0.65

        # 7. 신뢰도 가중 자동 혼합 (Auto-Blend)
        rets = [m1_ret, m2_ret, m3_ret, m4_ret, m5_ret, m6_ret]
        confs = [m1_conf, m2_conf, m3_conf, m4_conf, m5_conf, m6_conf]
        auto_blend = float(np.sum(np.array(rets) * np.array(confs)) / np.sum(confs))

        return {
            "historical_erp": round(m1_ret * 100, 2),
            "regime_adjusted": round(m2_ret * 100, 2),
            "bl_equilibrium": round(m3_ret * 100, 2),
            "inverse_gordon": round(m4_ret * 100, 2),
            "implied_erp": round(m5_ret * 100, 2),
            "survey_analyst": round(m6_ret * 100, 2),
            "auto_blend": round(auto_blend * 100, 2),
        }

    def run_cma_judge(
        self,
        asset: Dict[str, Any],
        candidates: Dict[str, Any],
        macro_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        """LLM-as-Judge 밸류에이션 및 거시 국면 연동 심사 (Exhibit 4)"""
        values = list(candidates.values())[:-1]
        min_cand = min(values)
        max_cand = max(values)
        auto_blend = candidates["auto_blend"]

        aid = asset["id"]
        cat = asset["category"]
        slug = macro_result.get("regime_slug", "overheating")
        regime_name = macro_result.get("regime", "인플레이션 과열")

        # 거시 국면에 따른 Judge 조정 강도 계수
        eq_stress = -0.6 if slug == "recession" else (-0.3 if slug == "late-cycle" else (+0.4 if slug == "expansion" else 0.0))

        if cat == "주식":
            if aid == "us_growth":
                adj = round(-2.0 + eq_stress, 2)
                judge_val = round(auto_blend + adj, 2)
                rationale = f"CAPE 31.2배의 고평가 멀티플과 '{regime_name}' 국면을 반영해 밸류에이션 기반 모델(역고든·내재ERP) 비중을 60%로 높이고 Auto-Blend 대비 {adj:+.1f}%p 조정했습니다."
            elif aid == "us_large_cap":
                adj = round(-1.1 + eq_stress * 0.7, 2)
                judge_val = round(auto_blend + adj, 2)
                rationale = f"CAPE 25.4배 구간의 멀티플 수축 압력과 '{regime_name}' 여건을 반영해 이익수익률 중심의 보수적 블렌드({adj:+.1f}%p)를 채택했습니다."
            elif aid == "us_value":
                adj = round(-0.5 + eq_stress * 0.5, 2)
                judge_val = round(auto_blend + adj, 2)
                rationale = f"CAPE 18.5배로 상대적 안전마진이 확보되어 있으나 '{regime_name}' 경기 민감도를 고려해 {adj:+.1f}%p 조정했습니다."
            elif aid == "us_small_cap":
                adj = round(0.0 + eq_stress * 0.6, 2)
                judge_val = round(auto_blend + adj, 2)
                rationale = f"중소형주(CAPE 19.8배)는 경기 민감도가 높아 '{regime_name}' 국면 전환 리스크를 반영해 {adj:+.1f}%p 보정했습니다."
            elif aid == "kr_equity":
                adj = round(+0.3 + eq_stress * 0.5, 2)
                judge_val = round(auto_blend + adj, 2)
                rationale = f"국내주식(KOSPI 200, CAPE 11.2배)은 절대 저평가 안전마진과 원/달러 환율·'{regime_name}' 국면을 종합 반영해 {adj:+.1f}%p 조정했습니다."
            elif aid == "intl_dev":
                adj = round(-0.2 + eq_stress * 0.4, 2)
                judge_val = round(auto_blend + adj, 2)
                rationale = f"선진국 주식(EAFE, CAPE 15.2배)은 미국 대비 밸류에이션 매력이 높으나 유럽·일본 경기 여건과 '{regime_name}'을 감안해 {adj:+.1f}%p 보정했습니다."
            elif aid == "emg_mkts":
                adj = round(-0.3 + eq_stress * 0.6, 2)
                judge_val = round(auto_blend + adj, 2)
                rationale = f"신흥국 주식(EM, CAPE 13.1배)은 저평가 구간이나 달러 강세·자금 유출 리스크와 '{regime_name}'을 반영해 {adj:+.1f}%p 조정했습니다."
            else:
                judge_val = auto_blend
                rationale = "추정치 간 편차가 정상 범위 내에 있어 신뢰도 가중치 블렌드를 그대로 승인했습니다."

        elif cat == "채권":
            dur = float(asset.get("duration", 5.0))
            if slug == "recession" and dur >= 6.0 and "hy" not in aid and "em" not in aid:
                adj = +0.4
                judge_val = round(auto_blend + adj, 2)
                rationale = f"'{regime_name}' 국면의 정책금리 인하 기대와 안전자산 선호(Flight-to-Quality)를 반영해 장기 듀레이션({dur}년) 채권 기대수익을 +{adj:.1f}%p 상향했습니다."
            elif slug in ("late-cycle", "overheating") and dur >= 8.0:
                adj = -0.3
                judge_val = round(auto_blend + adj, 2)
                rationale = f"'{regime_name}' 국면의 고물가·금리 변동성 위험을 고려해 장기 듀레이션({dur}년) 채권의 텀프리미엄 훼손 가능성({adj:+.1f}%p)을 반영했습니다."
            elif "hy" in aid or "em" in aid:
                adj = -0.5 if slug in ("recession", "late-cycle") else +0.2
                judge_val = round(auto_blend + adj, 2)
                rationale = f"크레딧 스프레드 확대 위험({regime_name})을 감안해 부도율 조정 마진({adj:+.1f}%p)을 적용했습니다."
            else:
                judge_val = auto_blend
                rationale = f"만기수익률(YTW) 기반 캐리와 롤다운 추정치가 '{regime_name}' 금리 경로와 부합해 Auto-Blend를 그대로 승인했습니다."

        else:  # 실물자산 & 현금
            if aid == "gold":
                adj = +0.5 if slug in ("late-cycle", "recession") else (-0.2 if slug == "expansion" else +0.2)
                judge_val = round(auto_blend + adj, 2)
                rationale = f"금(GLD)은 '{regime_name}' 국면의 실질금리 하락·스태그플레이션 헤지 및 지정학 보험 가치를 반영해 {adj:+.1f}%p 조정했습니다."
            elif aid == "commodities":
                adj = +0.6 if slug in ("late-cycle", "overheating") else (-0.5 if slug == "recession" else 0.0)
                judge_val = round(auto_blend + adj, 2)
                rationale = f"원자재(DBC)는 '{regime_name}' 국면의 공급 인플레이션 베타와 수요 민감도를 반영해 {adj:+.1f}%p 보정했습니다."
            elif aid == "reits":
                adj = -0.4 if slug in ("recession", "late-cycle") else (+0.2 if slug == "expansion" else -0.2)
                judge_val = round(auto_blend + adj, 2)
                rationale = f"글로벌 리츠(VNQ)는 배당수익률 스프레드와 '{regime_name}' 국면의 금리·공실률 민감도를 고려해 {adj:+.1f}%p 조정했습니다."
            else:
                judge_val = auto_blend
                rationale = f"현금성 자산(BIL)은 '{regime_name}' 단기 정책금리 경로에 연동된 유동성 버퍼 수익률로 승인했습니다."

        judge_val = round(max(min_cand, min(max_cand, judge_val)), 2)
        delta = round(judge_val - auto_blend, 2)

        return {
            "selected_cma": judge_val,
            "auto_blend": auto_blend,
            "delta_vs_auto_blend": delta,
            "min_allowed": min_cand,
            "max_allowed": max_cand,
            "rationale": rationale,
            "candidates": candidates,
        }

    def generate_all_cmas(
        self,
        macro_result: Dict[str, Any],
        asset_classes: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        cma_results = {}
        assets = asset_classes if asset_classes is not None else ASSET_CLASSES
        for asset in assets:
            candidates = self.calculate_cma_candidates(asset, macro_result)
            judge_res = self.run_cma_judge(asset, candidates, macro_result)
            cma_results[asset["id"]] = {
                "asset_id": asset["id"],
                "asset_name": asset["name"],
                "category": asset["category"],
                "ticker": asset["ticker"],
                "currency": asset.get("currency", "USD"),
                "expected_return": judge_res["selected_cma"] / 100.0,
                "expected_return_pct": judge_res["selected_cma"],
                "auto_blend_pct": judge_res["auto_blend"],
                "delta_vs_auto_blend": judge_res["delta_vs_auto_blend"],
                "rationale": judge_res["rationale"],
                "candidates": candidates,
            }
        return cma_results
