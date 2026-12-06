"""
Covariance Agent: Estimates and conditions the asset class covariance matrix.
Applies shrinkage estimation and regime adjustments as described in Section 3.1 & 3.2.
"""

from typing import Dict, List, Any
import numpy as np
from app.data_loader import get_market_dataset

class CovarianceAgent:
    def __init__(self):
        self.role = "Covariance Matrix Estimator"

    def estimate(self, asset_ids: List[str], macro_regime: str, mode: str = "nps") -> Dict[str, Any]:
        """
        159개월 야후 파이낸스 실데이터 표본 공분산에 Ledoit-Wolf 수축(20%) 및 거시 국면 조정을 적용합니다.
        """
        data = get_market_dataset(asset_ids, mode=mode)
        base_cov = data["covariance_matrix"]
        base_corr = data["correlation_matrix"]
        vols = data["volatilities"]

        # Regime adjustment factor (후기 사이클 / 침체 / 인플레 과열 시 변동성 10% 스트레스 반영)
        is_stressed = any(k in macro_regime for k in ("후기", "침체", "과열", "Late-Cycle", "Recession"))
        regime_factor = 1.10 if is_stressed else 1.0

        # Ledoit-Wolf-style shrinkage toward structured constant-correlation target
        n = len(asset_ids)
        mean_corr = np.mean(base_corr[np.triu_indices(n, k=1)])
        target_corr = np.full((n, n), mean_corr)
        np.fill_diagonal(target_corr, 1.0)
        
        shrinkage_intensity = 0.20
        shrunk_corr = (1 - shrinkage_intensity) * base_corr + shrinkage_intensity * target_corr
        
        # Conditioned covariance
        shrunk_vols = vols * np.sqrt(regime_factor)
        shrunk_cov = np.outer(shrunk_vols, shrunk_vols) * shrunk_corr

        return {
            "covariance_matrix": shrunk_cov,
            "correlation_matrix": shrunk_corr,
            "volatilities": shrunk_vols,
            "shrinkage_intensity": shrinkage_intensity,
            "regime_stress_factor": regime_factor,
            "sample_months": data.get("sample_months", 159),
            "data_source": data.get("source", "Yahoo Finance 159개월 실데이터"),
            "narrative": (
                f"{data.get('source', 'Yahoo Finance 159개월 실데이터')} 표본 공분산에 "
                f"Ledoit-Wolf 수축({int(shrinkage_intensity*100)}%) 및 '{macro_regime}' 국면 스트레스({regime_factor:.2f}배)를 적용했습니다."
            ),
        }
