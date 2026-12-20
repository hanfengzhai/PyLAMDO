from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from scipy.spatial.distance import cdist


@dataclass(frozen=True)
class OptimizationRecord:
    params: dict[str, float]
    target: float


class BayesianDesignOptimizer:
    """Gaussian-process Upper Confidence Bound optimizer with jitter-safe linear solves."""

    def __init__(
        self,
        objective: Callable[..., float],
        bounds: dict[str, tuple[float, float]],
        kappa: float = 2.5,
        noise_alpha: float = 1e-3,
        length_scale: float = 0.35,
        seed: int = 1,
    ) -> None:
        if not bounds:
            raise ValueError("bounds must not be empty")
        for key, (lo, hi) in bounds.items():
            if hi <= lo:
                raise ValueError(f"Upper bound must exceed lower bound for {key!r}")
        if kappa < 0.0 or noise_alpha <= 0.0 or length_scale <= 0.0:
            raise ValueError("kappa must be non-negative and noise_alpha, length_scale positive")
        self.objective = objective
        self.keys = list(bounds.keys())
        self.lower = np.array([bounds[k][0] for k in self.keys], dtype=np.float64)
        self.upper = np.array([bounds[k][1] for k in self.keys], dtype=np.float64)
        self.kappa = float(kappa)
        self.noise_alpha = float(noise_alpha)
        self.length_scale = float(length_scale)
        self.rng = np.random.default_rng(seed)
        self.records: list[OptimizationRecord] = []

    def _to_unit(self, x: np.ndarray) -> np.ndarray:
        return (x - self.lower) / (self.upper - self.lower)

    def _from_unit(self, u: np.ndarray) -> np.ndarray:
        return self.lower + u * (self.upper - self.lower)

    def _kernel(self, u1: np.ndarray, u2: np.ndarray) -> np.ndarray:
        sq_dist = cdist(u1, u2, metric="sqeuclidean")
        return np.exp(-0.5 * sq_dist / (self.length_scale ** 2))

    @staticmethod
    def _stable_solve(base_k: np.ndarray, rhs: np.ndarray, alpha: float) -> np.ndarray:
        n = base_k.shape[0]
        eye = np.eye(n)
        for scale in (1.0, 10.0, 100.0, 1e4):
            try:
                return np.linalg.solve(base_k + (alpha * scale) * eye, rhs)
            except np.linalg.LinAlgError:
                continue
        return np.linalg.lstsq(base_k + alpha * eye, rhs, rcond=None)[0]

    def _suggest_unit(self, n_candidates: int = 512) -> np.ndarray:
        candidates = self.rng.random((n_candidates, len(self.keys)))
        if len(self.records) < 2:
            return candidates[0]

        x_obs = np.array([[rec.params[k] for k in self.keys] for rec in self.records], dtype=np.float64)
        y_obs = np.array([rec.target for rec in self.records], dtype=np.float64)
        u_obs = self._to_unit(x_obs)

        y_mean = float(np.mean(y_obs))
        y_std = float(np.std(y_obs))
        y_norm = (y_obs - y_mean) / (y_std if y_std > 1e-12 else 1.0)

        base_k = self._kernel(u_obs, u_obs)
        k_cross = self._kernel(candidates, u_obs)
        alpha_vec = self._stable_solve(base_k, y_norm, self.noise_alpha)
        v_mat = self._stable_solve(base_k, k_cross.T, self.noise_alpha)
        mean_pred = k_cross @ alpha_vec
        var_pred = np.maximum(1.0 - np.sum(k_cross.T * v_mat, axis=0), 1e-12)
        ucb = mean_pred + self.kappa * np.sqrt(var_pred)
        return candidates[int(np.argmax(ucb))]

    def maximize(self, init_points: int = 10, n_iter: int = 30) -> OptimizationRecord:
        if init_points < 1 or n_iter < 0:
            raise ValueError("init_points must be >= 1 and n_iter >= 0")
        for _ in range(init_points):
            self._evaluate_unit(self.rng.random(len(self.keys)))
        for _ in range(n_iter):
            self._evaluate_unit(self._suggest_unit())
        return self.best_record()

    def _evaluate_unit(self, u_pt: np.ndarray) -> OptimizationRecord:
        raw = self._from_unit(u_pt)
        params = {k: float(v) for k, v in zip(self.keys, raw)}
        target = float(self.objective(**params))
        rec = OptimizationRecord(params=params, target=target)
        self.records.append(rec)
        return rec

    def best_record(self) -> OptimizationRecord:
        if not self.records:
            raise ValueError("No evaluations have been recorded")
        return max(self.records, key=lambda r: r.target)
