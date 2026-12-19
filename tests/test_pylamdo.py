from __future__ import annotations

from pathlib import Path

import pytest

from pylamdo.geometry import ConeLatticeGeometry
from pylamdo.optimizer import BayesianDesignOptimizer
from pylamdo.runner import ShearExperiment, VibrationExperiment


class _FakeLammpsSession:
    def __init__(self, log: list[dict], natoms_seq: list[int]) -> None:
        self.log = log
        self.natoms_seq = natoms_seq
        self.commands: list[str] = []
        self.files: list[str] = []
        self.closed = False

    def command(self, text: str) -> None:
        self.commands.append(text)

    def file(self, path: str) -> None:
        self.files.append(path)

    def get_natoms(self) -> int:
        return self.natoms_seq.pop(0)

    def close(self) -> None:
        self.closed = True
        self.log.append({"commands": list(self.commands), "files": list(self.files)})


def test_cone_geometry_swaps_and_clamps_radii() -> None:
    spec = ConeLatticeGeometry.build_shear_spec(R_x=0.1, R_y=0.5, h=17.34, n=10.4)
    assert spec.cone_count == 10
    assert spec.rx >= spec.ry >= 1.0
    assert spec.rx == pytest.approx(2.5)
    assert spec.ry == pytest.approx(1.0)
    assert spec.hy == pytest.approx(17.3)
    assert spec.hyplus == pytest.approx(19.3)
    assert spec.hm == pytest.approx(22.3)


def test_vibration_experiment_preserves_decimal_variables() -> None:
    sim_dir = Path("antibiofilm-surface/simulations")
    if not sim_dir.is_dir():
        pytest.skip("Repository simulation decks not present")

    sessions_log: list[dict] = []
    natoms = [1000, 1420]

    def factory() -> _FakeLammpsSession:
        return _FakeLammpsSession(sessions_log, natoms)

    exp = VibrationExperiment(sim_dir=sim_dir, backend_factory=factory)
    score = exp.evaluate(R_x=0.5, R_y=0.3, h=7.5, n=10.2, T=0.025, M=2.2e-6)
    assert score == pytest.approx(-420.0)
    assert len(sessions_log) == 2
    assert "variable rx equal 2.5" in sessions_log[0]["commands"]
    assert "variable ry equal 1.5" in sessions_log[0]["commands"]
    assert sessions_log[0]["files"][0].endswith("geo_vib_10.lammps")
    assert sessions_log[1]["files"][0].endswith("vib_10.lammps")


def test_shear_experiment_runs_all_valid_cone_counts() -> None:
    sim_dir = Path("antibiofilm-surface/simulations")
    if not sim_dir.is_dir():
        pytest.skip("Repository simulation decks not present")

    for cone_n in (5, 6, 7, 8, 9, 10):
        sessions_log: list[dict] = []
        natoms = [500, 625]
        exp = ShearExperiment(sim_dir=sim_dir, backend_factory=lambda l=sessions_log, s=natoms: _FakeLammpsSession(l, s))
        val = exp.evaluate(R_x=0.6, R_y=0.4, h=16.0, n=float(cone_n) + 0.2)
        assert val == pytest.approx(-125.0)
        assert sessions_log[0]["files"][0].endswith(f"geo_{cone_n}.lammps")
        assert sessions_log[1]["files"][0].endswith(f"comp_{cone_n}.lammps")


def test_bayesian_optimizer_finds_quadratic_peak() -> None:
    def objective(x: float, y: float) -> float:
        return -((x - 0.7) ** 2 + (y - 0.3) ** 2)

    opt = BayesianDesignOptimizer(objective, bounds={"x": (0.0, 1.0), "y": (0.0, 1.0)}, seed=4)
    best = opt.maximize(init_points=6, n_iter=14)
    assert best.target > -0.05
