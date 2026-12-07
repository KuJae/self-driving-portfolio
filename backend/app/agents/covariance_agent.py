"""
Covariance Agent: Estimates and conditions the asset class covariance matrix.
Applies Ledoit-Wolf shrinkage estimation, FX-hedged KRW conversion, and regime-specific stress adjustments.
Also exposes raw vs shrunk correlation matrices and condition numbers for Stage 3 visualization.
"""

from typing import Dict, List, Any
import numpy as np
from app.config import get_asset_classes
from app.data_loader import get_market_dataset
from app.metrics import ledoit_wolf_constant_corr_intensity

# 추정이 불가능할 때만 쓰는 기본 수축강도
FALLBACK_SHRINKAGE = 0.20


class CovarianceAgent:
    def __init__(self):
        self.role = "Covariance Matrix Estimator"

    def estimate(
        self,
        asset_ids: List[str],
        macro_result: Dict[str, Any],
        mode: str = "nps",
        fx_hedge_pct: float = 50.0,
    ) -> Dict[str, Any]:
        """
        야후 파이낸스 월간 실데이터 표본 공분산에 Ledoit-Wolf(2004) 상수상관 타깃 수축을 적용합니다.
        수축강도 δ*는 고정값이 아니라 표본에서 최적값을 추정하며, 이후 거시 국면별 스트레스를 곱합니다.
        """
        data = get_market_dataset(asset_ids, mode=mode, fx_hedge_pct=fx_hedge_pct)
        base_cov = data["covariance_matrix"]
        base_corr = data["correlation_matrix"]
        vols = data["volatilities"]

        slug = macro_result.get("regime_slug", "overheating")
        macro_regime = macro_result.get("regime", "인플레이션 과열")

        # 시나리오별 차별화된 변동성 스트레스 계수
        stress_map = {
            "recession": 1.22,
            "late-cycle": 1.14,
            "overheating": 1.08,
            "recovery": 1.00,
            "expansion": 0.94,
        }
        regime_factor = stress_map.get(slug, 1.08)

        # Ledoit-Wolf (2004) shrinkage toward constant-correlation target (δ* estimated from data)
        n = len(asset_ids)
        upper_idx = np.triu_indices(n, k=1)
        mean_corr = float(np.mean(base_corr[upper_idx])) if n > 1 else 0.0
        target_corr = np.full((n, n), mean_corr)
        np.fill_diagonal(target_corr, 1.0)

        est = ledoit_wolf_constant_corr_intensity(data["returns_matrix"])
        shrinkage_estimated = est is not None
        shrinkage_intensity = round(est, 3) if shrinkage_estimated else FALLBACK_SHRINKAGE
        shrunk_corr = (1.0 - shrinkage_intensity) * base_corr + shrinkage_intensity * target_corr
        np.fill_diagonal(shrunk_corr, 1.0)

        # Conditioned covariance
        shrunk_vols = vols * np.sqrt(regime_factor)
        shrunk_cov = np.outer(shrunk_vols, shrunk_vols) * shrunk_corr

        # 조건수(Condition Number) 개선 측정 — 수축이 역행렬 안정성에 기여하는 정량 지표
        cond_raw = float(np.linalg.cond(base_cov))
        cond_shrunk = float(np.linalg.cond(shrunk_cov))
        avg_corr_raw = round(float(np.mean(base_corr[upper_idx])), 3) if n > 1 else 0.0
        avg_corr_shrunk = round(float(np.mean(shrunk_corr[upper_idx])), 3) if n > 1 else 0.0

        meta_by_id = {a["id"]: a for a in get_asset_classes(mode)}
        asset_labels = [
            {
                "id": aid,
                "ticker": meta_by_id.get(aid, {}).get("ticker", aid),
                "name": meta_by_id.get(aid, {}).get("name", aid),
                "category": meta_by_id.get(aid, {}).get("category", ""),
                "vol_pct": round(float(shrunk_vols[i]) * 100, 2),
            }
            for i, aid in enumerate(asset_ids)
        ]

        return {
            "covariance_matrix": shrunk_cov,
            "correlation_matrix": shrunk_corr,
            "raw_correlation_matrix": base_corr,
            "volatilities": shrunk_vols,
            "shrinkage_intensity": shrinkage_intensity,
            "shrinkage_estimated": shrinkage_estimated,
            "regime_stress_factor": regime_factor,
            "fx_hedge_pct": fx_hedge_pct if mode == "nps" else 0.0,
            "sample_months": data.get("sample_months"),
            "period_start": data.get("period_start"),
            "period_end": data.get("period_end"),
            "data_source": data.get("source", "Yahoo Finance 월간 실데이터"),
            "cond_number_raw": round(cond_raw, 1),
            "cond_number_shrunk": round(cond_shrunk, 1),
            "avg_corr_raw": avg_corr_raw,
            "avg_corr_shrunk": avg_corr_shrunk,
            "asset_labels": asset_labels,
            "raw_corr_list": [[round(float(x), 2) for x in row] for row in base_corr],
            "shrunk_corr_list": [[round(float(x), 2) for x in row] for row in shrunk_corr],
            "narrative": (
                f"{data.get('source', 'Yahoo Finance 월간 실데이터')} 표본 공분산에 "
                f"Ledoit-Wolf 상수상관 수축({'표본 추정 최적강도' if shrinkage_estimated else '기본값'} "
                f"δ*={shrinkage_intensity:.2f}, 조건수 {cond_raw:.0f}→{cond_shrunk:.0f}) 및 "
                f"'{macro_regime}' 국면 스트레스({regime_factor:.2f}배)를 적용했습니다."
            ),
        }
