"""
CIO Agent: 멀티 에이전트 앙상블 조합(4대 앙상블 기법 비교 포함) 및 이사회 거버넌스 메모 생성 (한글화).
Section 3.6, Section 5.1, Exhibit 7, Exhibit 10, Exhibit 11.
"""

from typing import Dict, List, Any, Optional
import numpy as np
from app.config import IPSConfig, get_asset_classes
from app.metrics import MDD_SIGMA_MULTIPLIER, estimate_mdd, effective_n_weights, effective_n_risk


class CIOAgent:
    """PC 제안들을 앙상블하고 기관 거버넌스 문서를 작성하는 최고투자책임자(CIO) 에이전트"""

    def __init__(self, ips: IPSConfig, asset_ids: List[str], expected_returns: np.ndarray, cov_matrix: np.ndarray):
        self.ips = ips
        self.asset_ids = asset_ids
        self.mu = expected_returns
        self.cov = cov_matrix
        self.rf = 0.032 if ips.mode == "nps" else 0.037
        self.asset_classes = get_asset_classes(ips.mode)

        self.bench_w = np.zeros(len(asset_ids))
        for i, aid in enumerate(asset_ids):
            item = next((a for a in self.asset_classes if a["id"] == aid), None)
            if item:
                self.bench_w[i] = item.get("bench_weight", 0.0)
        if np.sum(self.bench_w) > 0:
            self.bench_w /= np.sum(self.bench_w)

    def calculate_ensemble_weights(
        self,
        pc_methods: Dict[str, Dict[str, Any]],
        cro_reports: Dict[str, Dict[str, Any]],
        eligible: Optional[List[str]] = None,
    ) -> Dict[str, float]:
        keys = list(pc_methods.keys())
        pool = [k for k in keys if k in eligible] if eligible else keys

        tes = [max(cro_reports[k]["tracking_error"] / 100.0, 0.01) for k in pool]
        inv_tes = [1.0 / te for te in tes]
        raw_weights = np.array(inv_tes) / np.sum(inv_tes)

        if "adversarial_diversifier" in pool:
            adv_idx = pool.index("adversarial_diversifier")
            raw_weights[adv_idx] = max(raw_weights[adv_idx], 0.027)
        ensemble_weights = dict(zip(pool, raw_weights / np.sum(raw_weights)))

        return {k: round(float(ensemble_weights.get(k, 0.0)), 4) for k in keys}

    def compare_ensemble_methods(
        self,
        pc_methods: Dict[str, Dict[str, Any]],
        cro_reports: Dict[str, Dict[str, Any]],
        review_info: Dict[str, Any],
        eligible: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        논문 Section 3.6 방식대로 4가지 앙상블 결합 기법(역추적오차·단순평균·샤프가중·복합점수가중)의
        성과를 동일 적격 풀에서 비교하고 최종 선택 근거를 산출합니다.
        """
        keys = list(pc_methods.keys())
        pool = [k for k in keys if k in eligible] if eligible else keys
        rank_by_key = {r["method_key"]: r for r in review_info.get("rankings", [])}

        # 1) 역추적오차 가중 (최종 채택)
        w_inv_te = self.calculate_ensemble_weights(pc_methods, cro_reports, eligible)

        # 2) 단순 균등 평균 (1/M)
        eq_val = 1.0 / max(len(pool), 1)
        w_equal = {k: (eq_val if k in pool else 0.0) for k in keys}

        # 3) 사전 샤프 비율 가중
        sharpes = np.array([max(cro_reports[k]["sharpe_ratio"], 0.05) for k in pool])
        sharpes /= np.sum(sharpes)
        w_sharpe = {k: (float(sharpes[pool.index(k)]) if k in pool else 0.0) for k in keys}

        # 4) 보르다·CRO 복합점수 가중
        comps = np.array([max(rank_by_key.get(k, {}).get("composite_score", 0.3), 0.05) for k in pool])
        comps /= np.sum(comps)
        w_comp = {k: (float(comps[pool.index(k)]) if k in pool else 0.0) for k in keys}

        schemes = [
            ("inverse_te", "역추적오차 가중 (Inverse TE)", w_inv_te, True,
             "벤치마크 이탈 위험(TE)을 체계적으로 통제하면서 IPS 적격 후보 간 분산 효과를 극대화하여 최종 채택"),
            ("equal_weight_ens", "단순 균등 평균 (1/M)", w_equal, False,
             "추정 오차에 가장 단순·강건하나 추적오차가 큰 공격적 모델에도 동일 비중을 배정하는 한계"),
            ("sharpe_weighted", "사전 샤프 비율 가중 (Sharpe)", w_sharpe, False,
             "기대수익 효율을 극대화하나 MVO 등 수익률 추정 민감 모델로 비중이 쏠릴 위험 존재"),
            ("composite_weighted", "보르다·CRO 복합점수 가중", w_comp, False,
             "에이전트 동료 투표와 CRO 점수를 직접 반영하나 합의 쏠림(Groupthink) 증폭 가능성"),
        ]

        results = []
        for s_key, s_name, mw, is_sel, rationale in schemes:
            vec = np.zeros(len(self.asset_ids))
            for k, val in mw.items():
                vec += val * pc_methods[k]["weights"]
            if np.sum(vec) > 0:
                vec /= np.sum(vec)
            ret = float(np.dot(vec, self.mu))
            vol = float(np.sqrt(np.dot(vec, np.dot(self.cov, vec))))
            sharpe = (ret - self.rf) / max(vol, 1e-4)
            diff = vec - self.bench_w
            te = float(np.sqrt(np.dot(diff, np.dot(self.cov, diff))))
            eff_n = effective_n_weights(vec)
            eff_n_r = effective_n_risk(vec, self.cov)
            results.append({
                "key": s_key,
                "name": s_name,
                "expected_return_pct": round(ret * 100, 2),
                "volatility_pct": round(vol * 100, 2),
                "sharpe_ratio": round(sharpe, 3),
                "tracking_error_pct": round(te * 100, 2),
                "effective_n": round(eff_n, 2),
                "effective_n_risk": round(eff_n_r, 2),
                "max_drawdown_est_pct": round(estimate_mdd(vol) * 100, 2),
                "is_selected": is_sel,
                "rationale": rationale,
            })
        return results

    def synthesize_portfolio(self, pc_methods: Dict[str, Dict[str, Any]], method_weights: Dict[str, float]) -> Dict[str, Any]:
        n_assets = len(self.asset_ids)
        final_weights = np.zeros(n_assets)

        for k, mw in method_weights.items():
            w_k = pc_methods[k]["weights"]
            final_weights += mw * w_k

        final_weights /= np.sum(final_weights)

        ret = float(np.dot(final_weights, self.mu))
        vol = float(np.sqrt(np.dot(final_weights, np.dot(self.cov, final_weights))))
        sharpe = (ret - self.rf) / max(vol, 1e-4)

        eff_n = effective_n_weights(final_weights)
        eff_n_r = effective_n_risk(final_weights, self.cov)

        diff = final_weights - self.bench_w
        te = float(np.sqrt(np.dot(diff, np.dot(self.cov, diff))))
        bench_ret = float(np.dot(self.bench_w, self.mu))
        bench_vol = float(np.sqrt(np.dot(self.bench_w, np.dot(self.cov, self.bench_w))))
        bench_sharpe = (bench_ret - self.rf) / max(bench_vol, 1e-4)

        asset_breakdown = []
        eq_sum, fi_sum, ra_sum, cash_sum = 0.0, 0.0, 0.0, 0.0

        port_var = np.dot(final_weights, np.dot(self.cov, final_weights))
        mrc = np.dot(self.cov, final_weights)
        risk_contribs = (final_weights * mrc) / max(port_var, 1e-6)

        for i, aid in enumerate(self.asset_ids):
            item = next((a for a in self.asset_classes if a["id"] == aid), {})
            w_pct = round(float(final_weights[i]) * 100, 2)
            rc_pct = round(float(risk_contribs[i]) * 100, 2)
            cat = item.get("category", "")

            if cat == "주식": eq_sum += w_pct
            elif cat == "채권": fi_sum += w_pct
            elif cat == "실물자산": ra_sum += w_pct
            elif cat == "현금": cash_sum += w_pct

            asset_breakdown.append({
                "id": aid,
                "name": item.get("name", aid),
                "ticker": item.get("ticker", ""),
                "category": cat,
                "currency": item.get("currency", "USD"),
                "weight_pct": w_pct,
                "risk_contrib_pct": rc_pct,
                "bench_weight_pct": round(self.bench_w[i] * 100, 2),
            })

        asset_breakdown.sort(key=lambda x: x["weight_pct"], reverse=True)

        return {
            "asset_breakdown": asset_breakdown,
            "weights": {aid: round(float(w), 4) for aid, w in zip(self.asset_ids, final_weights)},
            "expected_return_pct": round(ret * 100, 2),
            "volatility_pct": round(vol * 100, 2),
            "sharpe_ratio": round(sharpe, 3),
            "tracking_error_pct": round(te * 100, 2),
            "effective_n": round(eff_n, 1),
            "effective_n_risk": round(eff_n_r, 1),
            "max_drawdown_est_pct": round(estimate_mdd(vol) * 100, 2),
            "mdd_rule": f"-{MDD_SIGMA_MULTIPLIER:g}σ 정규분포 근사 (후보·최종안·벤치마크 동일 규칙)",
            "risk_free_pct": round(self.rf * 100, 2),
            "category_exposures": {
                "equity": round(eq_sum, 2),
                "fixed_income": round(fi_sum, 2),
                "real_assets": round(ra_sum, 2),
                "cash": round(cash_sum, 2),
            },
            "benchmark_comparison": {
                "benchmark_name": "국민연금 기준포트폴리오 (65/35)" if self.ips.mode == "nps" else "60/40 글로벌 주식/국채 벤치마크",
                "bench_return_pct": round(bench_ret * 100, 2),
                "bench_volatility_pct": round(bench_vol * 100, 2),
                "bench_sharpe": round(bench_sharpe, 3),
                "bench_mdd_est_pct": round(estimate_mdd(bench_vol) * 100, 2),
                "excess_return_pct": round((ret - bench_ret) * 100, 2),
                "volatility_reduction_pct": round((bench_vol - vol) * 100, 2),
            },
        }

    def generate_board_memo(
        self,
        portfolio_res: Dict[str, Any],
        macro_info: Dict[str, Any],
        review_info: Dict[str, Any],
        method_weights: Optional[Dict[str, float]] = None,
        governance: Optional[Dict[str, Any]] = None,
        ensemble_comparison: Optional[List[Dict[str, Any]]] = None,
        backtest_summary: Optional[Dict[str, Any]] = None,
    ) -> str:
        exp = portfolio_res["category_exposures"]
        comp = portfolio_res["benchmark_comparison"]
        ips = self.ips

        is_nps = ips.mode == "nps"
        w = portfolio_res["weights"]
        us_treasuries = sum(w.get(k, 0.0) for k in ("sh_treas", "int_treas", "lt_treas")) * 100
        kr_bonds = sum(w.get(k, 0.0) for k in ("kr_bond_short", "kr_bond_long")) * 100
        kr_eq = w.get("kr_equity", 0.0) * 100
        gold, commodities = w.get("gold", 0.0) * 100, w.get("commodities", 0.0) * 100
        real_ret = portfolio_res["expected_return_pct"] - ips.cpi_estimate
        vol_ok = ips.volatility_min <= portfolio_res["volatility_pct"] <= ips.volatility_max
        te_ok = portfolio_res["tracking_error_pct"] <= ips.tracking_error_limit
        gov = governance or {}
        approved = gov.get("status", "approved") == "approved"
        mw = method_weights or {}
        rankings = review_info["rankings"]
        rank = {r["method_key"]: r for r in rankings}
        n_models = len(rankings)
        bm_name = comp["benchmark_name"]
        bm_eq = 50.0 if is_nps else 60.0

        # 예상 MDD 비교: 최종안과 벤치마크 모두 같은 -kσ 규칙
        mdd_gap = portfolio_res["max_drawdown_est_pct"] - comp["bench_mdd_est_pct"]
        mdd_note = (
            f"{bm_name} {comp['bench_mdd_est_pct']}% 대비 {abs(mdd_gap):.1f}%p {'얕음' if mdd_gap >= 0 else '깊음'} · "
            f"-{MDD_SIGMA_MULTIPLIER:g}σ 정규근사 추정치"
        )

        # 실데이터 백테스트(사후) 요약: 사전 지표와 함께 그대로 공시
        bt_block = ""
        bt_period = ""
        if backtest_summary:
            f_ = backtest_summary["final"]
            b_ = backtest_summary["benchmark"]
            per = backtest_summary["period"]
            bt_period = f"{per['start']}~{per['end']} {per['months']}개월"
            verdict = (
                "기준포트폴리오보다 위험조정수익이 높았습니다"
                if f_["sharpe_ratio"] > b_["sharpe_ratio"]
                else "기준포트폴리오보다 수익률·샤프 지수는 낮았고, 최대 낙폭은 "
                + ("더 얕았습니다" if f_["max_drawdown_pct"] > b_["max_drawdown_pct"] else "더 깊었습니다")
            )
            bt_block = f"""
**실데이터 백테스트 (사후 · {bt_period} · 분기 리밸런싱 · 거래비용 {backtest_summary['cost_bps']:g}bps):**
* **최종 SAA:** 연평균 {f_['cagr_pct']}% · 변동성 {f_['volatility_pct']}% · 샤프 {f_['sharpe_ratio']} · 최대 낙폭 {f_['max_drawdown_pct']}%
* **{bm_name}:** 연평균 {b_['cagr_pct']}% · 변동성 {b_['volatility_pct']}% · 샤프 {b_['sharpe_ratio']} · 최대 낙폭 {b_['max_drawdown_pct']}%
* **해석:** 같은 기간 최종 SAA는 {verdict}. 이 결과는 현재 비중을 과거에 소급 적용한 정적 시뮬레이션이므로 아래 5장의 한계를 함께 보아야 합니다.
"""

        top_names = ", ".join(f"**{r['name']}**({r['vote']:+d}표)" for r in rankings[:3])

        warning = f"> **주의 — 위원회 개입 필요:** {gov.get('message', '')}\n\n" if not approved else ""
        intro = (
            "CIO 에이전트는 다음과 같은 목표 전략적 자산배분(SAA) 비중을 권고합니다:"
            if approved
            else "다음 배분은 IPS를 충족하지 못해 승인 권고가 아닌 참고용이며, 위원회의 판단이 필요합니다:"
        )
        declaration = (
            "**IPS 준수 확인:** 최고리스크책임자(CRO) 에이전트가 최종 권고안을 재검사한 결과, IPS 정량 한도(변동성 밴드·예상 MDD·추적오차·자산군별 허용범위)를 모두 충족합니다."
            if approved
            else f"**위원회 개입 요청:** {gov.get('message', '')}"
        )

        # 반대의견(Dissenting Views) 섹션 동적 생성
        bottom_model = rankings[-1] if rankings else None
        adv = rank.get("adversarial_diversifier")
        excluded_list = gov.get("excluded", [])
        dissent_lines = []
        if adv:
            adv_w = mw.get("adversarial_diversifier", 0.0) * 100
            dissent_lines.append(
                f"* **적대적 분산기(Adversarial Diversifier)의 직교 경고:** 다수파 합의안과의 추적분산을 최대화해 집단사고(Groupthink)를 견제했으며, "
                f"동료 투표 {adv['vote']:+d}표·변동성 {adv['volatility']}%를 기록해 최종 앙상블에는 **{adv_w:.1f}%** 반영(IPS {'적격' if adv['is_compliant'] else '제외'})되었습니다."
            )
        if bottom_model and (not adv or bottom_model["method_key"] != "adversarial_diversifier"):
            dissent_lines.append(
                f"* **최하위 득표 모델 쟁점:** **{bottom_model['name']}**({bottom_model['vote']:+d}표, 샤프 {bottom_model['sharpe']})은 현 '{macro_info['regime']}' 국면에서 추정 오차 또는 분산도 열위로 다수 에이전트의 비판을 받았습니다."
            )
        if excluded_list:
            ex_text = "; ".join(f"**{e['name']}**({', '.join(e['violations'])})" for e in excluded_list[:4])
            dissent_lines.append(f"* **CRO 부적격 제외 후보 ({len(excluded_list)}개):** {ex_text}")
        else:
            dissent_lines.append("* **CRO 부적격 제외 후보:** 없음 (타깃 변동성 매칭 후 전 후보가 IPS 한도 충족)")
        dissent_block = "\n".join(dissent_lines)

        # 앙상블 기법 비교 요약
        ens_line = ""
        if ensemble_comparison:
            comp_str = " / ".join(
                f"{e['name']} 샤프 {e['sharpe_ratio']:.3f}·TE {e['tracking_error_pct']:.2f}%"
                for e in ensemble_comparison
            )
            ens_line = f"* **앙상블 결합 기법 비교:** {comp_str} 중 추적오차 통제력이 가장 우수한 **역추적오차(Inverse TE) 가중 앙상블**을 최종 채택했습니다."

        kr_macro_note = ""
        if is_nps and macro_info.get("kr_indicators"):
            kr = macro_info["kr_indicators"]
            kr_macro_note = (
                f"\n* **한국 거시 여건 및 환헤지 정책:** 한국은행 기준금리 **{kr['BOK_RATE']['value']}%**, "
                f"국내 CPI **{kr['KR_CPI']['value']}%**, 원/달러 환율 **{kr['KRW_USD']['value']:,.0f}원**(한미 금리차 {kr['KR_US_SPREAD']['value']:+.2f}%p) 및 "
                f"전략적 환헤지 비율 **{ips.fx_hedge_ratio:g}%**를 공분산·기대수익률 추정에 직접 반영했습니다."
            )

        if is_nps:
            subject = f"국민연금 기준포트폴리오(65/35) 기반 핵심 {n_models}개 모델 심의 결과 및 원화(KRW) SAA 권고"
            eq_detail = f"국내주식 {kr_eq:.1f}% 포함, 기준포트폴리오 주식 {bm_eq:.0f}% 대비 {'언더' if exp['equity'] < bm_eq else '오버'}웨이트"
            fi_detail = f"국내 국고채(3년·10년) {kr_bonds:.1f}%, 미국 국채 {us_treasuries:.1f}%"
            cma_extra = " 국내주식(KOSPI 200, CAPE 11.2배)은 밸류에이션 안전마진과 한국 거시 여건을 종합 보정했습니다."
            bl_rep = rank.get("black_litterman")
            tpa_rep = rank.get("tpa")
            bl_w = mw.get("black_litterman", 0.0) * 100
            tpa_w = mw.get("tpa", 0.0) * 100
            delib_bullets = (
                f"* 핵심 {n_models}개 모델(기준포트폴리오·동일가중·MVO·블랙-리터만·위험균형·CVaR·TPA·적대적 분산기) 간 동적 수정 보르다 투표 결과, {top_names} 순으로 상위 컨센서스가 형성되었습니다.\n"
                f"* **정식 베이지안 블랙-리터만(Π·Q·Ω) & TPA:** 블랙-리터만은 {bl_rep['rank'] if bl_rep else '-'}위(앙상블 **{bl_w:.1f}%**), 국민연금 기준포트폴리오 철학을 구현한 **통합 포트폴리오 배분(TPA)**은 {tpa_rep['rank'] if tpa_rep else '-'}위(앙상블 **{tpa_w:.1f}%**)로 편입되었습니다.\n"
                f"* **계열 다양성 및 적격 심사:** {review_info.get('diversity_note', '')} CRO 감사를 통과한 **{gov.get('eligible_count', '-')}/{gov.get('candidate_count', '-')}개 후보**만 결합했습니다.\n"
                f"{ens_line}"
            )
        else:
            subject = f"Andrew Ang et al. (2026) 논문 재현 파이프라인({n_models}개 모델) 심의 결과 및 SAA 권고"
            eq_detail = f"60/40 벤치마크 주식 60% 대비 {'언더' if exp['equity'] < 60 else '오버'}웨이트"
            fi_detail = f"미국 국채 단기·중기·장기 합계 {us_treasuries:.1f}%"
            cma_extra = ""
            me, me_w = rank.get("max_entropy"), mw.get("max_entropy", 0.0) * 100
            me_line = (
                f"{me['rank']}위를 기록하며 최종 앙상블({me_w:.1f}% 비중)에 편입되었습니다."
                if (me and me_w > 0)
                else f"{me['rank']}위를 기록했으나 IPS 적격 심사를 통과하지 못해 제외되었습니다." if me else "이번 실행에 포함되지 않았습니다."
            )
            delib_bullets = (
                f"* {n_models}개 포트폴리오 최적화 에이전트 간 동적 수정 보르다 투표 결과, {top_names} 순으로 상위 컨센서스가 형성되었습니다.\n"
                f"* **최대 엔트로피 포트폴리오(PC-Researcher):** {me_line}\n"
                f"* **계열 다양성 및 IPS 적격 심사:** {review_info.get('diversity_note', '')} CRO 감사를 통과한 **{gov.get('eligible_count', '-')}/{gov.get('candidate_count', '-')}개 후보만** 결합했습니다.\n"
                f"{ens_line}"
            )

        memo = f"""# 이사회 및 기금운용위원회 제출용 전략적 자산배분(SAA) 심의 보고서

**수신:** 기금운용위원회 및 이사회  
**발신:** 자율 CIO 에이전트 (AI Co-Pilot · {ips.autonomy_level.split(' ')[0]})  
**일자:** 2026년 정기 리밸런싱 회기  
**안건:** {subject}

---

{warning}### 1. 요약 및 권고 자산 배분안

본 멀티 에이전트 SAA 의사결정 지원 시스템은 투자원칙보고서(IPS)의 정량 제약 하에서 **{ips.autonomy_level}** 모드로 전체 분석 및 심의를 완료했습니다. {intro}

* **주식군 (Equity):** **{exp['equity']}%** ({eq_detail} · 허용범위 [{ips.equity_min:g}%, {ips.equity_max:g}%])
* **채권군 (Fixed Income):** **{exp['fixed_income']}%** ({fi_detail} · 허용범위 [{ips.bond_min:g}%, {ips.bond_max:g}%])
* **실물·대체자산 (Real Assets):** **{exp['real_assets']}%** (금 {gold:.1f}%·원자재 {commodities:.1f}% 포함 · 허용범위 [{ips.alt_min:g}%, {ips.alt_max:g}%])
* **현금 버퍼 (Cash Buffer):** **{exp['cash']}%** (유동성 안전마진 및 리밸런싱 여력 확보)

**주요 성과 및 위험 지표 요약:**
* **예상 명목 수익률:** {portfolio_res['expected_return_pct']}% (실질 수익률: CPI + {real_ret:.2f}% · IPS 장기 물가 가정 {ips.cpi_estimate:g}% 기준, IPS 목표 CPI + {ips.target_real_return}% {'달성' if real_ret >= ips.target_real_return else '미달'})
* **사전 연간 변동성:** {portfolio_res['volatility_pct']}% (IPS 허용 밴드 [{ips.volatility_min}%, {ips.volatility_max}%] {'충족' if vol_ok else '이탈'})
* **예상 최대 낙폭(MDD):** {portfolio_res['max_drawdown_est_pct']}% ({mdd_note})
* **사전 트래킹 에러(TE):** {portfolio_res['tracking_error_pct']}% (IPS 액티브 리스크 한도 {ips.tracking_error_limit}% {'이내' if te_ok else '초과'})
* **유효 자산 수:** 비중 기준 {portfolio_res['effective_n']}개 · 위험기여 기준 {portfolio_res.get('effective_n_risk', '-')}개 (전체 {len(self.asset_ids)}개 중)
{bt_block}
---

### 2. 거시 경제 국면 판단 및 CMA 밸류에이션 보정

* **국면 판정:** 거시 에이전트는 **{int(macro_info['confidence']*100)}% 신뢰도**로 경제를 '**{macro_info['regime']}**'으로 분류했습니다 (12개월 침체 확률 {int(macro_info['recession_probability']*100)}%).
* **거시 운용 권고:** {macro_info['recommendation']}{kr_macro_note}
* **LLM-as-Judge 심사:** 자산군 심사역은 밸류에이션 멀티플과 현재 거시 국면을 결합해 주식·채권·실물자산 전반의 기대수익률을 보정했습니다.{cma_extra}

---

### 3. 멀티 에이전트 심의, 동적 투표 및 앙상블 선정

{delib_bullets}

---

### 4. 반대의견 및 소수 쟁점 (Dissenting Views)

{dissent_block}

---

### 5. AI 거버넌스 리스크 공시 (Section 5.1 Governance Disclosures)

* **정적 비중 백테스트의 Lookahead Bias 한계:** 본 시스템의 실데이터 백테스트는 현재 시점(2026년)의 CMA·공분산으로 도출된 목표 비중을 과거 {bt_period or '전 기간'} 수익률에 소급 적용한 정적 시뮬레이션이므로, 전진 편향(Lookahead Bias)이 존재하며 미래 실현 수익을 보장하지 않습니다.
* **단일 모델·LLM 편향 위험 및 완화:** 특정 최적화 모형(예: MVO의 극단적 쏠림)이나 단일 거시 해석 편향을 방지하기 위해 4대 패밀리 복수 모델·계열 다양성 제약(최소 3개 계열)·적대적 분산기·역추적오차 앙상블을 다층 적용했습니다.
* **자동화 과신(Automation Surprise) 방지 절차:** 본 시스템은 SAE J3016 **{ips.autonomy_level.split(' ')[0]}** 단계의 의사결정 지원 도구(Co-Pilot)로 동작하며, 모든 최종 자산배분 실행은 인간 기금운용위원회(또는 이사회)의 심의·의결 및 거부권(Human-in-the-Loop Veto)을 거쳐야 합니다.

---

### 6. 사후 관리 및 오프사이클 리밸런싱 트리거

* **정기 주기:** {ips.rebalance_frequency}
* **오프사이클 재조정 트리거:** 개별 자산 비중이 목표치 대비 **±3.0% 이상 이탈**하거나 전체 주식 비중이 **[{ips.equity_min:g}%, {ips.equity_max:g}%] 한도**를 벗어날 경우, 즉각 파이프라인이 재가동되어 위원회에 비상 보고됩니다.
* {declaration}
"""
        return memo
