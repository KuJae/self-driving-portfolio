"""
공통 위험 지표 계산 모듈.

후보 모델(CRO), 최종안(CIO), 벤치마크가 모두 같은 공식을 쓰도록 한곳에 모았습니다.
  - 예상 MDD: 정규분포 근사 -2.2σ (화면·보고서 전체 동일 규칙)
  - 유효 자산수: 비중 기준(가중치 엔트로피)과 위험기여 기준(위험기여 엔트로피) 두 가지
  - Ledoit-Wolf(2004) 상수상관 타깃 최적 수축강도 추정
"""

from typing import Optional
import numpy as np

# 예상 최대낙폭(MDD) = -k·σ (정규분포 근사). 후보·최종안·벤치마크 모두 같은 k를 씁니다.
MDD_SIGMA_MULTIPLIER = 2.2


def estimate_mdd(vol: float) -> float:
    """연 변동성(소수)으로 예상 MDD(소수, 음수)를 추정합니다."""
    return -float(vol) * MDD_SIGMA_MULTIPLIER


def effective_n_weights(weights: np.ndarray) -> float:
    """비중 기준 유효 자산수 = exp(-Σ w·ln w). 비중이 고르게 퍼질수록 자산 수에 가까워집니다."""
    w = np.asarray(weights, dtype=float)
    w = w[w > 1e-8]
    if w.size == 0:
        return 0.0
    w = w / w.sum()
    return float(np.exp(-np.sum(w * np.log(w))))


def risk_contributions(weights: np.ndarray, cov: np.ndarray) -> np.ndarray:
    """자산별 위험기여도(합계 1)."""
    w = np.asarray(weights, dtype=float)
    port_var = float(w @ cov @ w)
    if port_var <= 0:
        return np.zeros_like(w)
    return w * (cov @ w) / port_var


def effective_n_risk(weights: np.ndarray, cov: np.ndarray) -> float:
    """위험기여 기준 유효 자산수 = exp(엔트로피(위험기여도)). 음(-)의 위험기여는 0으로 처리합니다."""
    rc = np.maximum(risk_contributions(weights, cov), 0.0)
    rc = rc[rc > 1e-10]
    if rc.size == 0:
        return 0.0
    rc = rc / rc.sum()
    return float(np.exp(-np.sum(rc * np.log(rc))))


def ledoit_wolf_constant_corr_intensity(returns: np.ndarray) -> Optional[float]:
    """
    Ledoit & Wolf (2004) "Honey, I Shrunk the Sample Covariance Matrix"의
    상수상관 타깃 최적 수축강도 δ* = max(0, min(1, κ/T))를 추정합니다.
    returns: (T × N) 월간 수익률 행렬
    """
    X = np.asarray(returns, dtype=float)
    T, N = X.shape
    if T < 3 or N < 2:
        return None
    X = X - X.mean(axis=0)
    S = X.T @ X / T
    var = np.diag(S).reshape(-1, 1)
    sd = np.sqrt(var)
    rbar = (np.sum(S / (sd @ sd.T)) - N) / (N * (N - 1))
    F = rbar * (sd @ sd.T)
    np.fill_diagonal(F, var.ravel())

    Y = X ** 2
    phi_mat = Y.T @ Y / T - 2 * (X.T @ X) * S / T + S ** 2
    phi = phi_mat.sum()

    term1 = ((X ** 3).T @ X) / T
    help_ = X.T @ X / T
    help_diag = np.diag(help_).reshape(-1, 1)
    theta_mat = term1 - help_diag * S - help_ * var + var * S
    np.fill_diagonal(theta_mat, 0.0)
    rho = np.diag(phi_mat).sum() + rbar * np.sum(((1.0 / sd) @ sd.T) * theta_mat)

    gamma = np.linalg.norm(S - F, "fro") ** 2
    if gamma <= 0:
        return None
    kappa = (phi - rho) / gamma
    return float(max(0.0, min(1.0, kappa / T)))
