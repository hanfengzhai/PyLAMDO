from __future__ import annotations

import argparse
import json
from pathlib import Path

from pylamdo.config import ShearDesignBounds, VibrationDesignBounds
from pylamdo.optimizer import BayesianDesignOptimizer
from pylamdo.runner import ShearExperiment, VibrationExperiment


class PyLamdoRunner:
    """Command-line entry point for PyLAMDO antimicrobial surface optimization."""

    @staticmethod
    def build_parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(description="Run PyLAMDO Bayesian optimization.")
        parser.add_argument("--mode", choices=["shear", "vibration"], default="shear")
        parser.add_argument("--sim-dir", type=Path, default=Path("antibiofilm-surface/simulations"))
        parser.add_argument("--init-points", type=int, default=10)
        parser.add_argument("--n-iter", type=int, default=90)
        parser.add_argument("--kappa", type=float, default=2.5)
        parser.add_argument("--seed", type=int, default=1)
        parser.add_argument("--output-json", type=Path, default=None)
        return parser

    def execute(self, args: argparse.Namespace) -> dict:
        if args.mode == "shear":
            experiment = ShearExperiment(sim_dir=args.sim_dir)
            bounds = ShearDesignBounds().as_dict()
        else:
            experiment = VibrationExperiment(sim_dir=args.sim_dir)
            bounds = VibrationDesignBounds().as_dict()

        optimizer = BayesianDesignOptimizer(
            objective=experiment.evaluate,
            bounds=bounds,
            kappa=args.kappa,
            seed=args.seed,
        )
        best = optimizer.maximize(init_points=args.init_points, n_iter=args.n_iter)
        payload = {"mode": args.mode, "best_target": best.target, "best_params": best.params}
        if args.output_json is not None:
            args.output_json.parent.mkdir(parents=True, exist_ok=True)
            args.output_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return payload


if __name__ == "__main__":
    runner = PyLamdoRunner()
    parsed = runner.build_parser().parse_args()
    out = runner.execute(parsed)
    print(json.dumps(out, indent=2))
