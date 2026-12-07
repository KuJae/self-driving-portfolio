"""
Pipeline Orchestrator: Chains all 6 stages of the Self-Driving Portfolio Agentic Architecture.
Supports dynamic macro scenarios, strategic FX hedge ratio propagation, covariance heatmap data,
peer-review revisions, multi-ensemble comparison, and Meta-Agent calibration logs.
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
import numpy as np
from app.config import IPSConfig, DEFAULT_IPS, get_asset_classes
from app.agents.macro_agent import MacroAgent
from app.agents.asset_class_agent import AssetClassManager
from app.agents.covariance_agent import CovarianceAgent
from app.agents.pc_agents import PortfolioConstructionEngine
from app.agents.cro_agent import CROAgent
from app.agents.review_voting_agent import StrategyReviewEngine
from app.agents.cio_agent import CIOAgent
from app.data_loader import get_market_dataset

KST = timezone(timedelta(hours=9))  # 배포 서버(UTC)에서도 한국 시간으로 기록


class SelfDrivingPortfolioPipeline:
    def __init__(self, ips: Optional[IPSConfig] = None):
        self.ips = ips or DEFAULT_IPS
        self.mode = self.ips.mode
        self.asset_classes = get_asset_classes(self.mode)
        self.macro_agent = MacroAgent()
        self.ac_manager = AssetClassManager(
            risk_free_rate=0.032 if self.mode == "nps" else 0.037,
            fx_hedge_pct=self.ips.fx_hedge_ratio,
            mode=self.mode,
        )
        self.cov_agent = CovarianceAgent()

    def run(self, custom_macro: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        # Step 1: Macro Agent (US FRED + NPS 한국 거시지표)
        macro_result = self.macro_agent.run(custom_macro, mode=self.mode)
        macro_regime = macro_result["regime"]

        # Step 2: Asset Class Agents & CMA Judge (시나리오 + 한국 거시 + 환헤지 비용 연동)
        cma_results = self.ac_manager.generate_all_cmas(macro_result, asset_classes=self.asset_classes)

        valid_ids = {a["id"] for a in self.asset_classes}
        asset_ids = [aid for aid in self.ips.universe_ids if aid in valid_ids]
        if not asset_ids:
            asset_ids = [a["id"] for a in self.asset_classes]
        expected_returns = np.array([cma_results[aid]["expected_return"] for aid in asset_ids])

        # Step 3: Covariance Agent (월간 실데이터 표본 공분산 + 전략적 환헤지 + Ledoit-Wolf 수축 + 국면 스트레스)
        cov_result = self.cov_agent.estimate(
            asset_ids,
            macro_result,
            mode=self.mode,
            fx_hedge_pct=self.ips.fx_hedge_ratio,
        )
        cov_matrix = cov_result["covariance_matrix"]

        # Step 4: Portfolio Construction (PC) Agents (NPS 8 Core / Paper 21 Full)
        pc_engine = PortfolioConstructionEngine(
            asset_ids, expected_returns, cov_matrix, cma_results=cma_results, mode=self.mode
        )
        pc_methods = pc_engine.execute_all_pc_agents(
            min_vol=self.ips.volatility_min / 100.0,
            max_vol=self.ips.volatility_max / 100.0,
        )

        # Step 5: CRO Agent Risk Audit & Multi-Agent Strategy Review (계열 다양성 + Revision 전/후)
        cro_agent = CROAgent(self.ips, asset_ids, expected_returns, cov_matrix)
        cro_reports = cro_agent.audit_all_candidates(pc_methods)

        review_engine = StrategyReviewEngine(macro_regime)
        review_result = review_engine.run_review_and_voting(cro_reports, pc_methods=pc_methods, cro_agent=cro_agent)

        # Step 6: CIO Agent Ensemble Combination (4대 앙상블 비교) & Board Memo
        eligible = [k for k, rep in cro_reports.items() if rep["is_compliant"]]
        cio_agent = CIOAgent(self.ips, asset_ids, expected_returns, cov_matrix)
        method_weights = cio_agent.calculate_ensemble_weights(pc_methods, cro_reports, eligible)
        ensemble_comparison = cio_agent.compare_ensemble_methods(pc_methods, cro_reports, review_result, eligible)
        portfolio_result = cio_agent.synthesize_portfolio(pc_methods, method_weights)
        final_vec = np.array([portfolio_result["weights"][aid] for aid in asset_ids])
        final_check = cro_agent.evaluate_portfolio("final", "최종 SAA", "최종안", final_vec)
        governance = self._governance(cro_reports, eligible, final_check)

        # Meta-Agent 사후 보정 로그 (과거 전 기간 실현 연평균 수익률 vs 현재 CMA 기대수익률 편차)
        hist_data = get_market_dataset(asset_ids, mode=self.mode, fx_hedge_pct=self.ips.fx_hedge_ratio)
        calibration_log = []
        for i, aid in enumerate(asset_ids):
            realized_pct = round(float(hist_data["mean_returns"][i]) * 100, 2)
            cma_pct = cma_results[aid]["expected_return_pct"]
            gap = round(cma_pct - realized_pct, 2)
            calibration_log.append({
                "asset_id": aid,
                "ticker": cma_results[aid]["ticker"],
                "name": cma_results[aid]["asset_name"],
                "category": cma_results[aid]["category"],
                "realized_13y_pct": realized_pct,
                "cma_forecast_pct": cma_pct,
                "calibration_gap_pct": gap,
                "note": "밸류에이션 평균회귀 하향 보정" if gap < -1.5 else ("저평가/고금리 상향 보정" if gap > 1.5 else "역사적 실현치와 정합"),
            })
        calibration_log.sort(key=lambda x: abs(x["calibration_gap_pct"]), reverse=True)

        result = {
            "mode": self.mode,
            "ips": self.ips.dict(),
            "macro_step": macro_result,
            "cma_step": {
                "cmas": cma_results,
                "asset_count": len(cma_results),
            },
            "covariance_step": {
                "shrinkage_intensity": cov_result["shrinkage_intensity"],
                "shrinkage_estimated": cov_result.get("shrinkage_estimated", False),
                "sample_months": cov_result.get("sample_months"),
                "period_start": cov_result.get("period_start"),
                "period_end": cov_result.get("period_end"),
                "regime_stress_factor": cov_result["regime_stress_factor"],
                "fx_hedge_pct": cov_result["fx_hedge_pct"],
                "cond_number_raw": cov_result["cond_number_raw"],
                "cond_number_shrunk": cov_result["cond_number_shrunk"],
                "avg_corr_raw": cov_result["avg_corr_raw"],
                "avg_corr_shrunk": cov_result["avg_corr_shrunk"],
                "asset_labels": cov_result["asset_labels"],
                "raw_corr_list": cov_result["raw_corr_list"],
                "shrunk_corr_list": cov_result["shrunk_corr_list"],
                "narrative": cov_result["narrative"],
            },
            "pc_step": {
                "methods_count": len(pc_methods),
                "methods_summary": [
                    {"key": k, "name": v["name"], "category": v["category"]}
                    for k, v in pc_methods.items()
                ],
                "black_litterman_assumptions": pc_engine.bl_assumptions,
            },
            "cro_reports": cro_reports,
            "review_step": review_result,
            "ensemble_step": {
                "method_weights": method_weights,
                "ensemble_comparison": ensemble_comparison,
                "final_portfolio": portfolio_result,
            },
            "meta_calibration": calibration_log[:8],
            "governance": governance,
            "board_memo": "",
            "timestamp": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
        }

        # 이사회 보고서: 사전 지표와 함께 실데이터 백테스트(사후) 결과를 그대로 공시
        backtest_summary = self._backtest_summary(result)
        result["board_memo"] = cio_agent.generate_board_memo(
            portfolio_result,
            macro_result,
            review_result,
            method_weights,
            governance,
            ensemble_comparison=ensemble_comparison,
            backtest_summary=backtest_summary,
        )
        return result

    @staticmethod
    def _backtest_summary(result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """기본 설정(거래비용 10bps, IPS 환헤지 비율)으로 최종안·벤치마크의 실현 성과를 요약합니다."""
        try:
            from app.backtest import run_backtest
            bt = run_backtest(result, cost_bps=10.0, fx_hedge_pct=result["ips"].get("fx_hedge_ratio", 50.0))
        except Exception:
            return None
        rows = {r["key"]: r for r in bt["rows"]}
        if "final" not in rows or "benchmark" not in rows:
            return None
        return {
            "period": bt["period"],
            "cost_bps": bt["cost_bps"],
            "final": rows["final"],
            "benchmark": rows["benchmark"],
        }

    @staticmethod
    def _governance(cro_reports: Dict[str, Any], eligible: list, final_check: Dict[str, Any]) -> Dict[str, Any]:
        """IPS 적격 심사 결과와 최종안 재검사를 묶어 승인/위원회 개입 상태를 정한다."""
        n, total = len(eligible), len(cro_reports)
        approved = n > 0 and final_check["is_compliant"]
        if approved:
            message = f"IPS 적격 후보 {n}/{total}개만 결합했으며, 최종안도 IPS 한도를 충족합니다."
        elif n == 0:
            message = (
                f"IPS를 충족하는 후보가 {total}개 중 하나도 없어 권고안을 만들지 않았습니다. "
                "위원회 개입이 필요합니다. 화면의 배분은 전체 후보를 결합한 참고용이며 IPS를 충족하지 않습니다."
            )
        else:
            message = (
                f"적격 후보 {n}개를 결합했지만 최종안이 IPS를 위반합니다 "
                f"({'; '.join(final_check['violations'])}). 위원회 개입이 필요합니다."
            )
        return {
            "status": "approved" if approved else "escalated",
            "message": message,
            "eligible_count": n,
            "candidate_count": total,
            "eligible": [cro_reports[k]["name"] for k in eligible],
            "excluded": [
                {"key": k, "name": rep["name"], "violations": rep["violations"]}
                for k, rep in cro_reports.items()
                if not rep["is_compliant"]
            ],
            "final_check": {
                "is_compliant": final_check["is_compliant"],
                "violations": final_check["violations"],
            },
        }
