from __future__ import annotations

from pathlib import Path
from typing import Protocol


class LammpsBackend(Protocol):
    """Minimal LAMMPS session protocol enabling live runs and unit testing."""

    def command(self, text: str) -> None: ...
    def file(self, path: str) -> None: ...
    def get_natoms(self) -> int: ...
    def close(self) -> None: ...


class LiveLammpsBackend:
    """Factory wrapping the official LAMMPS Python module when installed."""

    def __call__(self) -> LammpsBackend:
        try:
            from lammps import lammps
        except ImportError as exc:
            raise ImportError(
                "The LAMMPS Python package is required for live simulations. "
                "Install LAMMPS with Python bindings or inject a custom backend."
            ) from exc
        return lammps()


class _BaseLammpsExperiment:
    """Shared LAMMPS deck lookup and atom-count validation."""

    def __init__(
        self,
        sim_dir: str | Path = "antibiofilm-surface/simulations",
        backend_factory: object | None = None,
    ) -> None:
        self.sim_dir = Path(sim_dir)
        self.backend_factory = backend_factory if backend_factory is not None else LiveLammpsBackend()

    def _resolve_required(self, candidates: tuple[str, ...]) -> str:
        for filename in candidates:
            path = self.sim_dir / filename
            if path.is_file():
                return str(path)
        raise FileNotFoundError(f"None of {candidates} found in {self.sim_dir}")

    def _resolve_optional(self, filename: str) -> str | None:
        path = self.sim_dir / filename
        return str(path) if path.is_file() else None

    @staticmethod
    def _neg_bacteria_count(total_atoms: int, substrate_atoms: int) -> float:
        bacteria_count = total_atoms - substrate_atoms
        if bacteria_count < 0:
            raise ValueError(f"Total atoms ({total_atoms}) cannot be less than substrate atoms ({substrate_atoms})")
        return float(-bacteria_count)


class ShearExperiment(_BaseLammpsExperiment):
    """Evaluate biofilm retention under shear flow for a cone-patterned surface."""

    def evaluate(self, R_x: float, R_y: float, h: float, n: float) -> float:
        from pylamdo.geometry import ConeLatticeGeometry

        spec = ConeLatticeGeometry.build_shear_spec(R_x=R_x, R_y=R_y, h=h, n=n)

        lmp = self.backend_factory()
        try:
            lmp.command(f"variable rx equal {spec.rx:.1f}")
            lmp.command(f"variable ry equal {spec.ry:.1f}")
            lmp.command(f"variable hy equal {spec.hy:.1f}")
            lmp.command(f"variable hm equal {spec.hm:.1f}")
            lmp.file(self._resolve_required((f"geo_{spec.cone_count}.lammps",)))
            substrate_atoms = int(lmp.get_natoms())
        finally:
            lmp.close()

        lmp = self.backend_factory()
        try:
            lmp.command(f"variable rx equal {spec.rx:.1f}")
            lmp.command(f"variable ry equal {spec.ry:.1f}")
            lmp.command(f"variable hy equal {spec.hy:.1f}")
            lmp.command(f"variable hm equal {spec.hm:.1f}")
            lmp.command(f"variable hyplus equal {spec.hyplus:.1f}")
            lmp.file(self._resolve_required((f"comp_{spec.cone_count}.lammps",)))
            flow_deck = self._resolve_optional("shearflow.lammps")
            if flow_deck is not None:
                lmp.file(flow_deck)
            total_atoms = int(lmp.get_natoms())
        finally:
            lmp.close()

        return self._neg_bacteria_count(total_atoms, substrate_atoms)


class VibrationExperiment(_BaseLammpsExperiment):
    """Evaluate biofilm retention under lateral surface vibration with exact float formatting."""

    def evaluate(self, R_x: float, R_y: float, h: float, n: float, T: float, M: float) -> float:
        from pylamdo.geometry import ConeLatticeGeometry

        spec = ConeLatticeGeometry.build_vibration_spec(R_x=R_x, R_y=R_y, h=h, n=n, T=T, M=M)
        var_cmds = [
            f"variable rx equal {spec.rx:.1f}",
            f"variable ry equal {spec.ry:.1f}",
            f"variable hy equal {spec.hy:.1f}",
            f"variable hy_plus equal {spec.hyplus:.1f}",
            f"variable hm equal {spec.hm:.1f}",
            f"variable hx equal {spec.hx:.1f}",
            f"variable subcor equal {spec.bot_coor:.1f}",
            f"variable topcor equal {spec.top_coor:.1f}",
        ]

        lmp = self.backend_factory()
        try:
            for cmd in var_cmds:
                lmp.command(cmd)
            lmp.file(self._resolve_required((f"geo_vib_{spec.cone_count}.lammps", f"geo_{spec.cone_count}.lammps")))
            substrate_atoms = int(lmp.get_natoms())
        finally:
            lmp.close()

        lmp = self.backend_factory()
        try:
            for cmd in var_cmds:
                lmp.command(cmd)
            lmp.file(self._resolve_required((f"vibration_{spec.cone_count}_perio.lammps", f"vib_{spec.cone_count}.lammps")))
            lmp.command(f"variable Tpe equal {spec.period:.6f}")
            lmp.command(f"variable Mag equal {spec.half_amplitude:.8f}")
            lat_deck = self._resolve_optional("vibration_lat.lammps")
            if lat_deck is not None:
                lmp.file(lat_deck)
            total_atoms = int(lmp.get_natoms())
        finally:
            lmp.close()

        return self._neg_bacteria_count(total_atoms, substrate_atoms)


def biofilm_shear(
    R_x: float,
    R_y: float,
    h: float,
    n: float,
    sim_dir: str | Path = "antibiofilm-surface/simulations",
    backend_factory: object | None = None,
) -> float:
    """Backward-compatible wrapper matching antibiofilm-surface/optimizations/shear.py."""
    return ShearExperiment(sim_dir=sim_dir, backend_factory=backend_factory).evaluate(R_x, R_y, h, n)


def biofilm_vib(
    R_x: float,
    R_y: float,
    h: float,
    n: float,
    T: float,
    M: float,
    sim_dir: str | Path = "antibiofilm-surface/simulations",
    backend_factory: object | None = None,
) -> float:
    """Backward-compatible wrapper matching antibiofilm-surface/optimizations/vibration_lat.py."""
    return VibrationExperiment(sim_dir=sim_dir, backend_factory=backend_factory).evaluate(R_x, R_y, h, n, T, M)
