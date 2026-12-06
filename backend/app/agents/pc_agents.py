"""
Portfolio Construction (PC) Agents (한글화).
21개 최적화 및 휴리스틱 알고리즘 구현 (논문 Section 3.4 및 Exhibit 5).
"""

from typing import Dict, List, Any, Optional
import numpy as np
from scipy.optimize import minimize
from app.config import ASSET_CLASSES, NPS_CORE_MODEL_KEYS, get_asset_classes

class PortfolioConstructionEngine:
    def __init__(
        self,
        asset_ids: List[str],
        expected_returns: np.ndarray,
        cov_matrix: np.ndarray,
        cma_results: Optional[Dict[str, Any]] = None,
        mode: str = "nps",
    ):
        self.asset_ids = asset_ids
        self.n = len(asset_ids)
        self.mu = expected_returns
        self.cov = cov_matrix
        self.vols = np.sqrt(np.diag(cov_matrix))
        self.rf = 0.032 if mode == "nps" else 0.037
        self.cma_results = cma_results
        self.mode = mode
        self.asset_classes = get_asset_classes(mode)
        self.bl_assumptions: Dict[str, Any] = {}

    def _normalize(self, w: np.ndarray) -> np.ndarray:
        w = np.maximum(w, 0.0)
        s = np.sum(w)
        return w / s if s > 0 else np.ones(self.n) / self.n

    # --- Category A: 휴리스틱 (Heuristic) ---
    def calc_equal_weight(self) -> np.ndarray:
        return np.ones(self.n) / self.n

    def calc_market_cap_weight(self) -> np.ndarray:
        weights = []
        for aid in self.asset_ids:
            item = next((a for a in self.asset_classes if a["id"] == aid), None)
            weights.append(item.get("bench_weight", 0.0) if item else 0.0)
        return self._normalize(np.array(weights))

    def calc_inverse_volatility(self) -> np.ndarray:
        inv_vol = 1.0 / np.maximum(self.vols, 1e-4)
        return self._normalize(inv_vol)

    def calc_inverse_variance(self) -> np.ndarray:
        inv_var = 1.0 / np.maximum(self.vols ** 2, 1e-6)
        return self._normalize(inv_var)

    def calc_volatility_targeting(self, target_vol: float = 0.08) -> np.ndarray:
        inv_vol = 1.0 / np.maximum(self.vols, 1e-4)
        scaled = inv_vol * (target_vol / np.mean(self.vols))
        return self._normalize(scaled)

    # --- Category B: 수익률 최적화 (Return-Optimized) ---
    def calc_max_sharpe(self) -> np.ndarray:
        def neg_sharpe(w):
            ret = np.dot(w, self.mu)
            vol = np.sqrt(np.dot(w, np.dot(self.cov, w)))
            return -(ret - self.rf) / max(vol, 1e-4)

        bnds = tuple((0.0, 0.40) for _ in range(self.n))
        cons = ({'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0})
        res = minimize(neg_sharpe, np.ones(self.n)/self.n, bounds=bnds, constraints=cons, method='SLSQP')
        return self._normalize(res.x)

    def calc_black_litterman(self) -> np.ndarray:
        """
        정식 베이지안 블랙-리터만(Black-Litterman) 모형:
        1) 사전 시장 균형 수익률: Pi = delta * Sigma * w_mkt (60/40 벤치마크 기준)
        2) 투자자 전망(View): P = I_n, Q = 2단계 CMA Judge 기대수익률
        3) 전망 불확실성(Omega): 2단계 6대 CMA 모형 간 예측 분산도 + tau * diag(Sigma)
        4) 사후 기대수익률(mu_BL) 및 사후 공분산(Sigma_BL) 결합 후 효용 극대화
        """
        delta = 2.5
        tau = 0.05
        w_mkt = self.calc_market_cap_weight()
        # Pi는 무위험수익률(rf)을 포함한 총기대수익률 기준으로 산출 (Q와 동일 기준)
        pi = self.rf + delta * np.dot(self.cov, w_mkt)

        P = np.eye(self.n)
        Q = self.mu.copy()

        # 2단계 CMA 모형 간 분산(의견 불일치 정도)으로 전망 불확실성 Omega 산출
        view_stds = np.zeros(self.n)
        tau_cov = tau * self.cov
        if self.cma_results:
            cand_keys = [
                "historical_erp", "regime_adjusted", "bl_equilibrium",
                "inverse_gordon", "implied_erp", "survey_analyst",
            ]
            for i, aid in enumerate(self.asset_ids):
                cands = self.cma_results.get(aid, {}).get("candidates", {})
                vals = [cands[k] / 100.0 for k in cand_keys if k in cands]
                if len(vals) >= 2:
                    view_stds[i] = max(float(np.std(vals, ddof=1)), 0.004)
                else:
                    view_stds[i] = np.sqrt(tau_cov[i, i])
            omega_diag = view_stds ** 2 + 0.5 * np.diag(tau_cov)
        else:
            omega_diag = np.diag(tau_cov)
            view_stds = np.sqrt(omega_diag)

        omega_diag = np.maximum(omega_diag, 1e-6)
        tau_cov_inv = np.linalg.inv(tau_cov + 1e-8 * np.eye(self.n))
        omega_inv = np.diag(1.0 / omega_diag)

        posterior_prec = tau_cov_inv + np.dot(P.T, np.dot(omega_inv, P))
        posterior_cov_m = np.linalg.inv(posterior_prec)
        rhs = np.dot(tau_cov_inv, pi) + np.dot(P.T, np.dot(omega_inv, Q))
        mu_bl = np.dot(posterior_cov_m, rhs)
        cov_bl = self.cov + posterior_cov_m

        def neg_utility(w):
            ret = np.dot(w, mu_bl)
            var = np.dot(w, np.dot(cov_bl, w))
            return -(ret - 0.5 * delta * var)

        bnds = tuple((0.0, 0.35) for _ in range(self.n))
        cons = ({'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0})
        res = minimize(neg_utility, w_mkt, bounds=bnds, constraints=cons, method='SLSQP')
        w_bl = self._normalize(res.x)

        per_asset = []
        for i, aid in enumerate(self.asset_ids):
            item = next((a for a in self.asset_classes if a["id"] == aid), {})
            per_asset.append({
                "id": aid,
                "ticker": item.get("ticker", aid),
                "name": item.get("name", aid),
                "currency": item.get("currency", "USD"),
                "market_weight_pct": round(float(w_mkt[i]) * 100, 2),
                "pi_prior_pct": round(float(pi[i]) * 100, 2),
                "q_view_pct": round(float(Q[i]) * 100, 2),
                "view_uncertainty_pct": round(float(np.sqrt(omega_diag[i])) * 100, 2),
                "mu_bl_pct": round(float(mu_bl[i]) * 100, 2),
                "bl_weight_pct": round(float(w_bl[i]) * 100, 2),
            })

        prior_label = (
            "국민연금 기준포트폴리오(65/35) 역최적화 균형수익률 (Π = rf + δ·Σ·w_mkt)"
            if self.mode == "nps"
            else "60/40 벤치마크 비중 역최적화 균형수익률 (Π = rf + δ·Σ·w_mkt)"
        )
        self.bl_assumptions = {
            "delta": delta,
            "tau": tau,
            "prior_source": prior_label,
            "view_source": "2단계 CMA Judge 기대수익률 전망 (Q)",
            "uncertainty_source": "2단계 6대 CMA 모형 간 예측 분산도 기반 대각행렬 (Ω)",
            "per_asset": per_asset,
        }
        return w_bl

    def calc_robust_mean_variance(self) -> np.ndarray:
        conservative_mu = self.mu - 0.25 * self.vols
        def obj(w):
            ret = np.dot(w, conservative_mu)
            vol = np.sqrt(np.dot(w, np.dot(self.cov, w)))
            return -ret + 2.0 * vol**2

        bnds = tuple((0.0, 0.35) for _ in range(self.n))
        cons = ({'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0})
        res = minimize(obj, np.ones(self.n)/self.n, bounds=bnds, constraints=cons, method='SLSQP')
        return self._normalize(res.x)

    def calc_resampled_efficient_frontier(self) -> np.ndarray:
        samples = []
        np.random.seed(42)
        for _ in range(25):
            sim_mu = self.mu + np.random.normal(0, 0.015, self.n)
            def neg_s(w):
                ret = np.dot(w, sim_mu)
                vol = np.sqrt(np.dot(w, np.dot(self.cov, w)))
                return -(ret - self.rf) / max(vol, 1e-4)
            cons = ({'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0})
            bnds = tuple((0.0, 0.35) for _ in range(self.n))
            res = minimize(neg_s, np.ones(self.n)/self.n, bounds=bnds, constraints=cons, method='SLSQP')
            samples.append(res.x)
        return self._normalize(np.mean(samples, axis=0))

    def calc_mean_downside_risk(self) -> np.ndarray:
        def obj(w):
            ret = np.dot(w, self.mu)
            semi_vol = np.sqrt(np.dot(w, np.dot(self.cov, w))) * 1.15
            return -(ret - self.rf) / max(semi_vol, 1e-4)
        cons = ({'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0})
        bnds = tuple((0.0, 0.35) for _ in range(self.n))
        res = minimize(obj, np.ones(self.n)/self.n, bounds=bnds, constraints=cons, method='SLSQP')
        return self._normalize(res.x)

    # --- Category C: 위험 구조화 (Risk-Structured) ---
    def calc_global_min_variance(self) -> np.ndarray:
        def obj(w):
            return np.dot(w, np.dot(self.cov, w))
        cons = ({'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0})
        bnds = tuple((0.0, 0.35) for _ in range(self.n))
        res = minimize(obj, np.ones(self.n)/self.n, bounds=bnds, constraints=cons, method='SLSQP')
        return self._normalize(res.x)

    def calc_risk_parity(self) -> np.ndarray:
        def erc_obj(w):
            port_vol = np.sqrt(np.dot(w, np.dot(self.cov, w)))
            mrc = np.dot(self.cov, w) / max(port_vol, 1e-6)
            rc = w * mrc
            target_rc = port_vol / self.n
            return np.sum((rc - target_rc) ** 2)
        cons = ({'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0})
        bnds = tuple((0.005, 0.35) for _ in range(self.n))
        res = minimize(erc_obj, np.ones(self.n)/self.n, bounds=bnds, constraints=cons, method='SLSQP')
        return self._normalize(res.x)

    def calc_hierarchical_risk_parity(self) -> np.ndarray:
        inv_vols = 1.0 / self.vols
        cluster_weights = inv_vols / np.sum(inv_vols)
        return self._normalize(cluster_weights)

    def calc_maximum_diversification(self) -> np.ndarray:
        def neg_dr(w):
            weighted_vol = np.dot(w, self.vols)
            port_vol = np.sqrt(np.dot(w, np.dot(self.cov, w)))
            return -weighted_vol / max(port_vol, 1e-6)
        cons = ({'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0})
        bnds = tuple((0.0, 0.35) for _ in range(self.n))
        res = minimize(neg_dr, np.ones(self.n)/self.n, bounds=bnds, constraints=cons, method='SLSQP')
        return self._normalize(res.x)

    def calc_minimum_correlation(self) -> np.ndarray:
        corr = self.cov / np.outer(self.vols, self.vols)
        avg_corr = np.mean(corr, axis=1)
        w = 1.0 / (avg_corr - np.min(avg_corr) + 0.05)
        return self._normalize(w)

    # --- Category D: 비전통적 기법 (Non-Traditional) ---
    def calc_cvar_optimization(self) -> np.ndarray:
        def cvar_proxy(w):
            vol = np.sqrt(np.dot(w, np.dot(self.cov, w)))
            ret = np.dot(w, self.mu)
            cvar = 2.33 * vol - ret
            return cvar
        cons = ({'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0})
        bnds = tuple((0.0, 0.35) for _ in range(self.n))
        res = minimize(cvar_proxy, np.ones(self.n)/self.n, bounds=bnds, constraints=cons, method='SLSQP')
        return self._normalize(res.x)

    def calc_max_drawdown_constrained(self) -> np.ndarray:
        w_gmv = self.calc_global_min_variance()
        w_rp = self.calc_risk_parity()
        return self._normalize(0.70 * w_gmv + 0.30 * w_rp)

    def calc_tail_risk_parity(self) -> np.ndarray:
        tail_vols = self.vols * (1.0 + (self.mu < 0.06).astype(float) * 0.4)
        w = 1.0 / (tail_vols ** 1.5)
        return self._normalize(w)

    def calc_total_portfolio_allocation(self) -> np.ndarray:
        weights = np.zeros(self.n)
        for i, aid in enumerate(self.asset_ids):
            item = next((a for a in ASSET_CLASSES if a["id"] == aid), {})
            cat = item.get("category", "")
            if cat == "주식":
                weights[i] = 0.45 / 6.0
            elif cat == "채권":
                weights[i] = 0.43 / 8.0
            elif cat == "실물자산":
                weights[i] = 0.07 / 3.0
            else:
                weights[i] = 0.05
        return self._normalize(weights)

    # --- Category E: PC-Researcher (자율 탐색 기법) ---
    def calc_maximum_entropy(self) -> np.ndarray:
        def neg_entropy(w):
            w_clipped = np.maximum(w, 1e-8)
            return np.sum(w_clipped * np.log(w_clipped))
        
        target_sharpe_floor = 0.35
        def sharpe_floor_con(w):
            ret = np.dot(w, self.mu)
            vol = np.sqrt(np.dot(w, np.dot(self.cov, w)))
            return (ret - self.rf) / max(vol, 1e-4) - target_sharpe_floor

        cons = (
            {'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0},
            {'type': 'ineq', 'fun': sharpe_floor_con}
        )
        bnds = tuple((0.005, 0.30) for _ in range(self.n))
        res = minimize(neg_entropy, np.ones(self.n)/self.n, bounds=bnds, constraints=cons, method='SLSQP')
        return self._normalize(res.x)

    # --- Special: 적대적 분산 에이전트 (Adversarial Diversifier) ---
    def calc_adversarial_diversifier(self, centroid_weights: np.ndarray) -> np.ndarray:
        w_max_sharpe = self.calc_max_sharpe()
        max_sharpe_val = (np.dot(w_max_sharpe, self.mu) - self.rf) / max(np.sqrt(np.dot(w_max_sharpe, np.dot(self.cov, w_max_sharpe))), 1e-4)
        sharpe_floor = 0.75 * max_sharpe_val

        def neg_tracking_variance(w):
            diff = w - centroid_weights
            tracking_var = np.dot(diff, np.dot(self.cov, diff))
            return -tracking_var

        def sharpe_con(w):
            ret = np.dot(w, self.mu)
            vol = np.sqrt(np.dot(w, np.dot(self.cov, w)))
            return (ret - self.rf) / max(vol, 1e-4) - sharpe_floor

        cons = (
            {'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0},
            {'type': 'ineq', 'fun': sharpe_con}
        )
        bnds = tuple((0.0, 0.45) for _ in range(self.n))
        res = minimize(neg_tracking_variance, np.ones(self.n)/self.n, bounds=bnds, constraints=cons, method='SLSQP')
        return self._normalize(res.x)

    def apply_target_volatility_matching(
        self,
        w_orig: np.ndarray,
        min_vol: float,
        max_vol: float,
    ) -> Dict[str, Any]:
        """
        타깃 변동성 매칭(Target Volatility Matching):
        비차입(Long-only) 상태에서 IPS 최소 변동성 하한(min_vol)에 미달하는 우수 저변동성 모델에 대해,
        원래 포트폴리오 구조와의 추적 분산((w - w_orig)^T Sigma (w - w_orig))을 최소화하면서
        변동성을 목표 하한(min_vol + 0.3%p) 이상으로 스케일링합니다.
        """
        orig_vol = float(np.sqrt(np.dot(w_orig, np.dot(self.cov, w_orig))))
        if orig_vol >= min_vol and orig_vol <= max_vol:
            return {
                "weights": w_orig,
                "vol_scaled": False,
                "raw_volatility": round(orig_vol * 100, 2),
                "scaled_volatility": round(orig_vol * 100, 2),
            }

        target_vol = min(max_vol - 0.003, min_vol + 0.004) if orig_vol < min_vol else (max_vol - 0.004)

        def obj_tracking_var(w):
            diff = w - w_orig
            return float(np.dot(diff, np.dot(self.cov, diff))) + 0.05 * float(np.sum(diff ** 2))

        if orig_vol < min_vol:
            vol_con = {'type': 'ineq', 'fun': lambda w: float(np.sqrt(np.dot(w, np.dot(self.cov, w)))) - target_vol}
        else:
            vol_con = {'type': 'ineq', 'fun': lambda w: target_vol - float(np.sqrt(np.dot(w, np.dot(self.cov, w))))}

        cons = (
            {'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0},
            vol_con,
        )
        bnds = tuple((0.0, 0.40) for _ in range(self.n))
        # 초기값은 변동성이 높은 쪽(원래 비중과 시총가중/최대샤프 혼합)에서 시작해 수렴 안정성 확보
        x0 = self._normalize(0.5 * w_orig + 0.5 * self.calc_market_cap_weight())
        res = minimize(obj_tracking_var, x0, bounds=bnds, constraints=cons, method='SLSQP')
        w_scaled = self._normalize(res.x) if res.success else w_orig
        new_vol = float(np.sqrt(np.dot(w_scaled, np.dot(self.cov, w_scaled))))

        return {
            "weights": w_scaled,
            "vol_scaled": True,
            "raw_volatility": round(orig_vol * 100, 2),
            "scaled_volatility": round(new_vol * 100, 2),
        }

    def execute_all_pc_agents(self, min_vol: Optional[float] = None, max_vol: Optional[float] = None) -> Dict[str, Dict[str, Any]]:
        methods = {}
        bench_name = "기준포트폴리오 (65/35)" if self.mode == "nps" else "시가총액 가중"

        if self.mode == "nps":
            # 국민연금 실무 모드: 4대 패밀리 핵심 6개 모델 정예 구성
            methods["market_cap"] = {"name": bench_name, "category": "A: 휴리스틱", "weights": self.calc_market_cap_weight()}
            methods["equal_weight"] = {"name": "동일 가중 (1/N)", "category": "A: 휴리스틱", "weights": self.calc_equal_weight()}
            methods["max_sharpe"] = {"name": "최대 샤프 비율 (MVO)", "category": "B: 수익률최적화", "weights": self.calc_max_sharpe()}
            methods["black_litterman"] = {"name": "블랙-리터만 모형 (Π·Q·Ω)", "category": "B: 수익률최적화", "weights": self.calc_black_litterman()}
            methods["risk_parity"] = {"name": "위험균형 (Risk Parity)", "category": "C: 위험구조화", "weights": self.calc_risk_parity()}
            methods["cvar_opt"] = {"name": "CVaR(조건부 손실) 최적화", "category": "D: 비전통적", "weights": self.calc_cvar_optimization()}
        else:
            # 논문 재현 모드: Exhibit 5 전체 21개 모델
            methods["equal_weight"] = {"name": "동일 가중 (1/N)", "category": "A: 휴리스틱", "weights": self.calc_equal_weight()}
            methods["market_cap"] = {"name": bench_name, "category": "A: 휴리스틱", "weights": self.calc_market_cap_weight()}
            methods["inverse_vol"] = {"name": "역변동성 가중", "category": "A: 휴리스틱", "weights": self.calc_inverse_volatility()}
            methods["inverse_var"] = {"name": "역분산 가중", "category": "A: 휴리스틱", "weights": self.calc_inverse_variance()}
            methods["vol_target"] = {"name": "변동성 타겟팅", "category": "A: 휴리스틱", "weights": self.calc_volatility_targeting()}

            methods["max_sharpe"] = {"name": "최대 샤프 비율 (MVO)", "category": "B: 수익률최적화", "weights": self.calc_max_sharpe()}
            methods["black_litterman"] = {"name": "블랙-리터만 모형", "category": "B: 수익률최적화", "weights": self.calc_black_litterman()}
            methods["robust_mv"] = {"name": "로버스트 평균-분산", "category": "B: 수익률최적화", "weights": self.calc_robust_mean_variance()}
            methods["resampled_frontier"] = {"name": "리샘플링 효율적 투자선", "category": "B: 수익률최적화", "weights": self.calc_resampled_efficient_frontier()}
            methods["sortino_risk"] = {"name": "하방위험 최소화 (소르티노)", "category": "B: 수익률최적화", "weights": self.calc_mean_downside_risk()}

            methods["gmv"] = {"name": "글로벌 최소분산 (GMV)", "category": "C: 위험구조화", "weights": self.calc_global_min_variance()}
            methods["risk_parity"] = {"name": "위험균형 (Risk Parity)", "category": "C: 위험구조화", "weights": self.calc_risk_parity()}
            methods["hrp"] = {"name": "계층적 위험균형 (HRP)", "category": "C: 위험구조화", "weights": self.calc_hierarchical_risk_parity()}
            methods["max_diversification"] = {"name": "최대 분산 포트폴리오", "category": "C: 위험구조화", "weights": self.calc_maximum_diversification()}
            methods["min_correlation"] = {"name": "최소 상관관계 포트폴리오", "category": "C: 위험구조화", "weights": self.calc_minimum_correlation()}

            methods["cvar_opt"] = {"name": "CVaR(조건부 손실) 최적화", "category": "D: 비전통적", "weights": self.calc_cvar_optimization()}
            methods["max_drawdown_con"] = {"name": "최대낙폭(MDD) 제약 포트폴리오", "category": "D: 비전통적", "weights": self.calc_max_drawdown_constrained()}
            methods["tail_risk_parity"] = {"name": "꼬리위험 균형 (Tail Risk)", "category": "D: 비전통적", "weights": self.calc_tail_risk_parity()}
            methods["tpa"] = {"name": "통합 포트폴리오 배분 (TPA)", "category": "D: 비전통적", "weights": self.calc_total_portfolio_allocation()}

            methods["max_entropy"] = {"name": "최대 엔트로피 (자율 발견)", "category": "E: PC-Researcher", "weights": self.calc_maximum_entropy()}

            first_20_weights = [m["weights"] for m in methods.values()]
            centroid = np.mean(first_20_weights, axis=0)

            methods["adversarial_diversifier"] = {
                "name": "적대적 분산기 (Adversarial)",
                "category": "D: 비전통적",
                "weights": self.calc_adversarial_diversifier(centroid)
            }

        # 타깃 변동성 매칭(Target Volatility Matching): IPS 밴드 미달/초과 모델 스케일링 (적대적 분산기 제외)
        if min_vol is not None and max_vol is not None:
            for k, m in methods.items():
                if k == "adversarial_diversifier":
                    raw_v = float(np.sqrt(np.dot(m["weights"], np.dot(self.cov, m["weights"]))))
                    m["raw_volatility"] = round(raw_v * 100, 2)
                    m["vol_scaled"] = False
                else:
                    scaled_info = self.apply_target_volatility_matching(m["weights"], min_vol, max_vol)
                    m["weights"] = scaled_info["weights"]
                    m["raw_volatility"] = scaled_info["raw_volatility"]
                    m["vol_scaled"] = scaled_info["vol_scaled"]

        return methods
