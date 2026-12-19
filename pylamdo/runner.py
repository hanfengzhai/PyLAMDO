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


class ShearExperiment:
    """Evaluate biofilm retention under shear flow for a cone-patterned surface."""

    def __init__(
        self,
        sim_dir: str | Path = "antibiofilm-surface/simulations",
        backend_factory: object | None = None,
    ) -> None:
        self.sim_dir = Path(sim_dir)
        self.backend_factory = backend_factory if backend_factory is not None else LiveLammpsBackend()

    def _resolve_deck(self, candidates: tuple[str, ...], required: bool = True) -> str | None:
        for filename in candidates:
            path = self.sim_dir / filename
            if path.is_file():
                return str(path)
        if required:
            raise FileNotFoundError(f"None of {candidates} found in {self.sim_dir}")
        return None

    def evaluate(self, R_x: float, R_y: float, h: float, n: float) -> float:
        from pylamdo.geometry import ConeLatticeGeometry

        spec = ConeLatticeGeometry.build_shear_spec(R_x=R_x, R_y=R_y, h=h, n=n)

        lmp = self.backend_factory()
        try:
            lmp.command(f"variable rx equal {spec.rx:.1f}")
            lmp.command(f"variable ry equal {spec.ry:.1f}")
            lmp.command(f"variable hy equal {spec.hy:.1f}")
            lmp.command(f"variable hm equal {spec.hm:.1f}")
            geo_deck = self._resolve_deck((f"geo_{spec.cone_count}.lammps",))
            assert geo_deck is not None
            lmp.file(geo_deck)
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
            comp_deck = self._resolve_deck((f"comp_{spec.cone_count}.lammps",))
            assert comp_deck is not None
            lmp.file(comp_deck)
            flow_deck = self._resolve_deck(("shearflow.lammps",), required=False)
            if flow_deck is not None:
                lmp.file(flow_deck)
            total_atoms = int(lmp.get_natoms())
        finally:
            lmp.close()

        bacteria_count = total_atoms - substrate_atoms
        return float(-bacteria_count)


class VibrationExperiment:
    """Evaluate biofilm retention under lateral surface vibration with exact float formatting."""

    def __init__(
        self,
        sim_dir: str | Path = "antibiofilm-surface/simulations",
        backend_factory: object | None = None,
    ) -> None:
        self.sim_dir = Path(sim_dir)
        self.backend_factory = backend_factory if backend_factory is not None else LiveLammpsBackend()

    def _resolve_deck(self, candidates: tuple[str, ...], required: bool = True) -> str | None:
        for filename in candidates:
            path = self.sim_dir / filename
            if path.is_file():
                return str(path)
        if required:
            raise FileNotFoundError(f"None of {candidates} found in {self.sim_dir}")
        return None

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
            geo_deck = self._resolve_deck(
                (f"geo_vib_{spec.cone_count}.lammps", f"geo_{spec.cone_count}.lammps")
            )
            assert geo_deck is not None
            lmp.file(geo_deck)
            substrate_atoms = int(lmp.get_natoms())
        finally:
            lmp.close()

        lmp = self.backend_factory()
        try:
            for cmd in var_cmds:
                lmp.command(cmd)
            vib_deck = self._resolve_deck(
                (f"vibration_{spec.cone_count}_perio.lammps", f"vib_{spec.cone_count}.lammps")
            )
            assert vib_deck is not None
            lmp.file(vib_deck)
            lmp.command(f"variable Tpe equal {spec.period:.6f}")
            lmp.command(f"variable Mag equal {spec.half_amplitude:.8f}")
            lat_deck = self._resolve_deck(("vibration_lat.lammps",), required=False)
            if lat_deck is not None:
                lmp.file(lat_deck)
            total_atoms = int(lmp.get_natoms())
        finally:
            lmp.close()

        bacteria_count = total_atoms - substrate_atoms
        return float(-bacteria_count)
