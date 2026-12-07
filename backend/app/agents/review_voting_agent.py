"""
Strategy Review & Voting Agent (한글화).
다중 에이전트 구조적 심의, 피어 리뷰 심사, 계열 다양성 제약(최소 3개 계열),
상위안 피드백 수정(Revision) 전/후 비교, 수정 보르다 카운트 투표 (Section 3.5, Exhibit 9).
"""

from typing import Dict, List, Any, Optional
import numpy as np


class StrategyReviewEngine:
    """PC 에이전트 간 피어 리뷰, 보르다 카운트 투표 및 개선 조정을 관장하는 엔진"""

    def __init__(self, macro_regime: str):
        self.macro_regime = macro_regime

    def run_review_and_voting(
        self,
        cro_reports: Dict[str, Dict[str, Any]],
        pc_methods: Optional[Dict[str, Dict[str, Any]]] = None,
        cro_agent: Optional[Any] = None,
    ) -> Dict[str, Any]:
        keys = list(cro_reports.keys())
        n = len(keys)

        # 1. 피어 리뷰 생성 (에이전트당 2개: 동일 패밀리 내 1개, 타 패밀리 간 1개)
        peer_reviews = []
        for i, reviewer_key in enumerate(keys):
            rev_cat = cro_reports[reviewer_key]["category"]

            intra_candidates = [k for k in keys if k != reviewer_key and cro_reports[k]["category"] == rev_cat]
            intra_target = intra_candidates[(i + 1) % len(intra_candidates)] if intra_candidates else keys[(i + 1) % n]

            inter_candidates = [k for k in keys if cro_reports[k]["category"] != rev_cat]
            inter_target = inter_candidates[(i + 2) % len(inter_candidates)] if inter_candidates else keys[(i + 2) % n]

            intra_rep = cro_reports[intra_target]
            inter_rep = cro_reports[inter_target]
            peer_reviews.append({
                "reviewer": cro_reports[reviewer_key]["name"],
                "reviewer_cat": rev_cat,
                "target": intra_rep["name"],
                "review_type": "동일 패밀리 내부 심사 (Intra)",
                "comment": (
                    f"유효 자산수 {intra_rep['effective_n']}개·샤프 {intra_rep['sharpe_ratio']} 수준으로 수리 구조는 견고하나, "
                    f"추적오차 {intra_rep['tracking_error']}%·예상 MDD {intra_rep['estimated_mdd']}% 구간의 공분산 급변 민감도를 점검해야 합니다."
                )
            })
            peer_reviews.append({
                "reviewer": cro_reports[reviewer_key]["name"],
                "reviewer_cat": rev_cat,
                "target": inter_rep["name"],
                "review_type": "이종 패밀리 간 교차 심사 (Inter)",
                "comment": (
                    f"{rev_cat} 관점 교차 검토: 기대수익 {inter_rep['expected_return']}%·변동성 {inter_rep['volatility']}% 달성 대비 "
                    f"주식 비중({inter_rep['exposures']['equity']}%)의 거시 국면 전환 시 동조화 리스크를 보완할 필요가 있습니다."
                )
            })

        # 2. 동적 수정 보르다 카운트(Modified Borda Count) 투표
        is_defensive = ("후기" in self.macro_regime or "침체" in self.macro_regime
                        or "Late-Cycle" in self.macro_regime or "Recession" in self.macro_regime)
        borda_votes = {k: 0 for k in keys}

        for voter_key in keys:
            voter_cat = cro_reports[voter_key]["category"]
            scores = {}
            for cand_key in keys:
                if cand_key == voter_key:
                    continue
                rep = cro_reports[cand_key]
                sharpe = rep["sharpe_ratio"]
                eff_n = min(rep["effective_n"] / 15.0, 1.0)
                te_good = max(0.0, 1.0 - rep["tracking_error"] / 10.0)
                mdd_good = max(0.0, 1.0 + rep["estimated_mdd"] / 40.0)
                comp_bonus = 0.35 if rep["is_compliant"] else -0.50
                raw_vol_low = max(0.0, 1.0 - rep.get("raw_volatility", rep["volatility"]) / 15.0)

                if voter_cat.startswith("A:"):
                    s = 0.35 * te_good + 0.30 * eff_n + 0.20 * sharpe + 0.15 * mdd_good + comp_bonus
                elif voter_cat.startswith("B:"):
                    s = 0.50 * sharpe + 0.20 * eff_n + 0.15 * te_good + 0.15 * mdd_good + comp_bonus
                elif voter_cat.startswith("C:"):
                    s = 0.40 * eff_n + 0.30 * raw_vol_low + 0.20 * sharpe + 0.10 * mdd_good + comp_bonus
                else:
                    s = 0.35 * mdd_good + 0.30 * eff_n + 0.25 * sharpe + 0.10 * te_good + comp_bonus

                if is_defensive:
                    s += 0.15 * eff_n + 0.10 * mdd_good
                else:
                    s += 0.15 * sharpe

                if rep["category"] == voter_cat:
                    s += 0.03

                scores[cand_key] = s

            ranked_cands = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            top_k = 3 if n <= 10 else 5
            bottom_pen = 1 if n <= 10 else 2
            for idx, (ck, _) in enumerate(ranked_cands[:top_k]):
                borda_votes[ck] += (top_k - idx)
            bottom_key = ranked_cands[-1][0]
            borda_votes[bottom_key] -= bottom_pen

        v_vals = list(borda_votes.values())
        min_v, max_v = min(v_vals), max(v_vals)
        range_v = max(1e-4, max_v - min_v)

        rankings = []
        for k in keys:
            norm_vote = (borda_votes[k] - min_v) / range_v
            norm_metric = cro_reports[k]["cro_metric_score"]
            composite = 0.55 * norm_vote + 0.45 * norm_metric

            rankings.append({
                "method_key": k,
                "name": cro_reports[k]["name"],
                "category": cro_reports[k]["category"],
                "vote": borda_votes[k],
                "metric_score": round(norm_metric, 3),
                "composite_score": round(composite, 3),
                "sharpe": cro_reports[k]["sharpe_ratio"],
                "volatility": cro_reports[k]["volatility"],
                "raw_volatility": cro_reports[k].get("raw_volatility", cro_reports[k]["volatility"]),
                "vol_scaled": cro_reports[k].get("vol_scaled", False),
                "tracking_error": cro_reports[k]["tracking_error"],
                "effective_n": cro_reports[k]["effective_n"],
                "is_compliant": cro_reports[k]["is_compliant"],
            })

        rankings.sort(key=lambda x: x["composite_score"], reverse=True)
        for i, item in enumerate(rankings):
            item["rank"] = i + 1

        # 3. 계열 다양성 제약(Family Diversity Constraint): Top-K에 최소 3개 이상 서로 다른 패밀리 보장
        target_k = 4 if n <= 10 else 5
        top_selected = list(rankings[:target_k])
        seen_families = {item["category"].split(":")[0] for item in top_selected}
        diversity_adjusted = False

        if len(seen_families) < 3:
            for cand in rankings[target_k:]:
                fam = cand["category"].split(":")[0]
                if fam not in seen_families and cand["is_compliant"]:
                    # 중복 패밀리 중 가장 낮은 순위 항목과 교체
                    fam_counts: Dict[str, int] = {}
                    for t in top_selected:
                        tf = t["category"].split(":")[0]
                        fam_counts[tf] = fam_counts.get(tf, 0) + 1
                    replace_idx = None
                    for idx in range(len(top_selected) - 1, -1, -1):
                        tf = top_selected[idx]["category"].split(":")[0]
                        if fam_counts.get(tf, 0) > 1:
                            replace_idx = idx
                            break
                    if replace_idx is not None:
                        top_selected[replace_idx] = cand
                        seen_families.add(fam)
                        diversity_adjusted = True
                    if len(seen_families) >= 3:
                        break

        diversity_note = (
            f"계열 다양성 제약 적용: 상위 {len(top_selected)}개 후보에 {len(seen_families)}개 서로 다른 패밀리({', '.join(sorted(seen_families))})가 강제 편입되었습니다."
            if diversity_adjusted
            else f"계열 다양성 충족: 상위 {len(top_selected)}개 후보가 자연적으로 {len(seen_families)}개 패밀리({', '.join(sorted(seen_families))})를 포함합니다."
        )

        # 4. 상위 후보 피드백 수정(Revision) 전/후 비교 (Section 3.5 Peer-Review Revision)
        revision_summary = []
        if pc_methods and cro_agent is not None:
            bench_w = cro_agent.bench_weights
            eq_w = np.ones(len(bench_w)) / len(bench_w)
            top_compliant = [r for r in top_selected if r["is_compliant"]][:3]
            for item in top_compliant:
                mk = item["method_key"]
                w_before = pc_methods[mk]["weights"]
                before_rep = cro_reports[mk]
                # 피어 리뷰 피드백 반영: 추적오차 높은 모델은 벤치마크 12% 수축, 분산 낮은 모델은 균등 12% 분산 보강
                if before_rep["tracking_error"] > 3.5:
                    w_after = 0.88 * w_before + 0.12 * bench_w
                    note = "동료 지적(추적오차 과다) 반영 → 벤치마크 12% 수축 보정"
                else:
                    w_after = 0.88 * w_before + 0.12 * eq_w
                    note = "동료 지적(특정 자산 집중) 반영 → 균등 분산 12% 보강"
                w_after = w_after / np.sum(w_after)
                after_rep = cro_agent.evaluate_portfolio(mk, before_rep["name"], before_rep["category"], w_after)
                revision_summary.append({
                    "method_key": mk,
                    "name": before_rep["name"],
                    "category": before_rep["category"],
                    "revision_note": note,
                    "before": {
                        "sharpe": before_rep["sharpe_ratio"],
                        "tracking_error": before_rep["tracking_error"],
                        "effective_n": before_rep["effective_n"],
                        "volatility": before_rep["volatility"],
                    },
                    "after": {
                        "sharpe": after_rep["sharpe_ratio"],
                        "tracking_error": after_rep["tracking_error"],
                        "effective_n": after_rep["effective_n"],
                        "volatility": after_rep["volatility"],
                    },
                })

        family_assumptions = [
            {
                "family": "A: 휴리스틱 (Heuristic)",
                "core_assumption": "기대수익률(μ) 및 공분산(Σ) 추정 오차가 최적화 오류를 유발하므로 단순 규칙을 우선",
                "key_models": "기준포트폴리오(65/35), 동일가중(1/N), 역변동성, 역분산, 변동성 타겟팅",
                "role_in_pipeline": "벤치마크 기준점 및 과최적화 방지용 강건성 대조군",
            },
            {
                "family": "B: 수익률 최적화 (Return-Optimized)",
                "core_assumption": "2단계 CMA Judge의 기대수익률 전망(μ)이 유의미한 알파 정보를 포함",
                "key_models": "블랙-리터만(Π+Q+Ω 베이지안 결합), 최대 샤프, 로버스트 MVO, 리샘플링, 소르티노",
                "role_in_pipeline": "거시 국면 및 밸류에이션 전망(View)을 포트폴리오 비중에 적극 반영",
            },
            {
                "family": "C: 위험 구조화 (Risk-Structured)",
                "core_assumption": "수익률(μ)보다 공분산(Σ) 추정이 훨씬 정확하므로 위험 기여도 균등화에만 집중",
                "key_models": "위험균형(ERC), 계층적 위험균형(HRP), 최대 분산, 글로벌 최소분산(GMV), 최소상관",
                "role_in_pipeline": "기대수익률 불확실성이 큰 국면에서 하방 안정성 및 분산도 극대화",
            },
            {
                "family": "D: 비전통 · 자율탐색 (Non-Traditional)",
                "core_assumption": "정규분포 분산 외에 꼬리위험(CVaR/MDD), 통합포트폴리오(TPA), 다수파 직교 헤지가 필요",
                "key_models": "통합 포트폴리오 배분(TPA), CVaR 최적화, MDD 제약, 꼬리위험 균형, 최대 엔트로피, 적대적 분산기",
                "role_in_pipeline": "극단적 폭락 방어, 국민연금 TPA 철학 구현 및 집단사고(Groupthink) 견제",
            },
        ]

        return {
            "rankings": rankings,
            "top_5": top_selected,
            "peer_reviews": peer_reviews[:12],
            "total_reviews_count": len(peer_reviews),
            "diversity_families_count": len(seen_families),
            "diversity_constraint_applied": diversity_adjusted,
            "diversity_note": diversity_note,
            "revision_summary": revision_summary,
            "family_assumptions": family_assumptions,
            "narrative": (
                f"동적 수정 보르다 카운트 투표 완료: {n}개 에이전트가 상호 채점한 결과 "
                f"{len(seen_families)}개 패밀리가 상위권에 고르게 분포했습니다."
            ),
        }
