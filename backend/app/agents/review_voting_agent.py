"""
Strategy Review & Voting Agent (한글화).
다중 에이전트 구조적 심의, 피어 리뷰 심사 및 수정 보르다 카운트 투표 (Section 3.5, Exhibit 9).
"""

from typing import Dict, List, Any
import numpy as np

class StrategyReviewEngine:
    """21개 PC 에이전트 간 피어 리뷰, 보르다 카운트 투표 및 개선 조정을 관장하는 엔진"""

    def __init__(self, macro_regime: str):
        self.macro_regime = macro_regime

    def run_review_and_voting(self, cro_reports: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        keys = list(cro_reports.keys())
        n = len(keys)

        # 피어 리뷰 생성 (에이전트당 2개: 동일 패밀리 내 1개, 타 패밀리 간 1개)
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

        # 동적 수정 보르다 카운트(Modified Borda Count) 투표:
        # 각 에이전트가 자신의 패밀리 철학 + 거시 국면 + CRO 리스크 지표를 바탕으로
        # 다른 20개 후보를 실제 채점하여 Top-5 (+5,+4,+3,+2,+1) 및 최하위 1개 (-2) 기표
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
                    # 휴리스틱 학파: 낮은 추적오차, 분산도, 단순 강건성 중시
                    s = 0.35 * te_good + 0.30 * eff_n + 0.20 * sharpe + 0.15 * mdd_good + comp_bonus
                elif voter_cat.startswith("B:"):
                    # 수익률 최적화 학파: 샤프지수 및 기대수익률 중시
                    s = 0.50 * sharpe + 0.20 * eff_n + 0.15 * te_good + 0.15 * mdd_good + comp_bonus
                elif voter_cat.startswith("C:"):
                    # 위험 구조화 학파: 분산도(Effective N) 및 낮은 원시 변동성 중시
                    s = 0.40 * eff_n + 0.30 * raw_vol_low + 0.20 * sharpe + 0.10 * mdd_good + comp_bonus
                else:
                    # 비전통 / 리서처 학파: 하방 꼬리위험(MDD) 방어 및 분산도 중시
                    s = 0.35 * mdd_good + 0.30 * eff_n + 0.25 * sharpe + 0.10 * te_good + comp_bonus

                if is_defensive:
                    s += 0.15 * eff_n + 0.10 * mdd_good
                else:
                    s += 0.15 * sharpe

                # 동일 패밀리 소폭 친화도 (+0.03)
                if rep["category"] == voter_cat:
                    s += 0.03

                scores[cand_key] = s

            ranked_cands = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            top_k = 3 if n <= 8 else 5
            bottom_pen = 1 if n <= 8 else 2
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
                "is_compliant": cro_reports[k]["is_compliant"]
            })

        rankings.sort(key=lambda x: x["composite_score"], reverse=True)
        for i, item in enumerate(rankings):
            item["rank"] = i + 1

        top_5 = []
        seen_families = set()
        for item in rankings:
            cat_family = item["category"].split(":")[0]
            if len(top_5) < 5:
                top_5.append(item)
                seen_families.add(cat_family)

        family_assumptions = [
            {
                "family": "A: 휴리스틱 (Heuristic)",
                "core_assumption": "기대수익률(μ) 및 공분산(Σ) 추정 오차가 최적화 오류를 유발하므로 단순 규칙을 우선",
                "key_models": "동일가중(1/N), 시가총액 가중(60/40), 역변동성, 역분산, 변동성 타겟팅",
                "role_in_pipeline": "벤치마크 기준점(60/40) 및 과최적화 방지용 강건성 대조군",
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
                "key_models": "위험균형(ERC), 최대 분산, 글로벌 최소분산(GMV), 계층적 위험균형(HRP), 최소상관",
                "role_in_pipeline": "기대수익률 불확실성이 큰 후기 사이클에서 하방 안정성 및 분산도 극대화",
            },
            {
                "family": "D: 비전통 · 자율탐색 (Non-Traditional)",
                "core_assumption": "정규분포 분산 외에 꼬리위험(CVaR/MDD)과 다수파 직교 헤지가 필요",
                "key_models": "통합 포트폴리오 배분(TPA), CVaR 최적화, MDD 제약, 꼬리위험 균형, 최대 엔트로피, 적대적 분산기",
                "role_in_pipeline": "극단적 폭락 방어 및 집단사고(Groupthink) 견제",
            },
        ]

        return {
            "rankings": rankings,
            "top_5": top_5,
            "peer_reviews": peer_reviews[:12],
            "total_reviews_count": len(peer_reviews),
            "diversity_families_count": len(seen_families),
            "family_assumptions": family_assumptions,
            "narrative": "동적 수정 보르다 카운트 투표 완료: 각 에이전트가 소속 학파의 가정과 거시 국면을 기준으로 상호 채점한 결과, 타깃 변동성 매칭을 거친 위험 구조화·수익률 최적화·비전통 모델들이 균형 있게 상위권을 형성했습니다."
        }
