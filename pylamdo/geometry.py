from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ShearGeometrySpec:
    rx: float
    ry: float
    hy: float
    hyplus: float
    hm: float
    cone_count: int


@dataclass(frozen=True)
class VibrationGeometrySpec:
    rx: float
    ry: float
    hx: float
    hy: float
    hyplus: float
    hm: float
    bot_coor: float
    top_coor: float
    period: float
    half_amplitude: float
    cone_count: int


class ConeLatticeGeometry:
    """Convert dimensionless surface design inputs into LAMMPS lattice parameters."""

    DOMAIN_LENGTH_M = 4e-5
    LATTICE_SPACING_M = 4e-7
    VALID_CONE_COUNTS = (5, 6, 7, 8, 9, 10)

    @classmethod
    def _validate_cone_count(cls, n: float) -> int:
        cnum = int(n)
        if cnum not in cls.VALID_CONE_COUNTS:
            raise ValueError(f"cone_count int(n) must be in {cls.VALID_CONE_COUNTS}, got {cnum}")
        return cnum

    @classmethod
    def _convert_radii(cls, r_x: float, r_y: float, cnum: int) -> tuple[float, float]:
        unit_cell_length = cls.DOMAIN_LENGTH_M / cnum
        unit_lattice = unit_cell_length / cls.LATTICE_SPACING_M
        rx_val = float(np.round((float(r_x) * unit_lattice) / 2.0, decimals=1))
        ry_val = float(np.round((float(r_y) * unit_lattice) / 2.0, decimals=1))
        if rx_val < ry_val:
            rx_val, ry_val = ry_val, rx_val
        rx_val = max(rx_val, 1.0)
        ry_val = max(ry_val, 1.0)
        return rx_val, ry_val

    @classmethod
    def build_shear_spec(cls, R_x: float, R_y: float, h: float, n: float) -> ShearGeometrySpec:
        cnum = cls._validate_cone_count(n)
        rx_val, ry_val = cls._convert_radii(R_x, R_y, cnum)
        hy_val = float(np.round(float(h), decimals=1))
        hyplus = float(np.round(hy_val + 2.0, decimals=1))
        hm = float(np.round(hyplus + 3.0, decimals=1))
        return ShearGeometrySpec(
            rx=rx_val,
            ry=ry_val,
            hy=hy_val,
            hyplus=hyplus,
            hm=hm,
            cone_count=cnum,
        )

    @classmethod
    def build_vibration_spec(
        cls, R_x: float, R_y: float, h: float, n: float, T: float, M: float
    ) -> VibrationGeometrySpec:
        cnum = cls._validate_cone_count(n)
        if T <= 0.0 or M <= 0.0:
            raise ValueError("Vibration period T and amplitude M must be positive")
        rx_val, ry_val = cls._convert_radii(R_x, R_y, cnum)
        h_val = float(np.round(float(h), decimals=1))
        bot_coor = float(np.round(float(M) / cls.LATTICE_SPACING_M, decimals=1))
        top_coor = float(np.round(bot_coor + 10.0, decimals=1))
        hx = top_coor
        hy = float(np.round(hx + h_val, decimals=1))
        hyplus = float(np.round(hy + 5.0, decimals=1))
        hm = float(np.round(hy + 5.0, decimals=1))
        period = float(np.round(float(T), decimals=6))
        half_amp = float(np.round(float(M) / 2.0, decimals=8))
        return VibrationGeometrySpec(
            rx=rx_val,
            ry=ry_val,
            hx=hx,
            hy=hy,
            hyplus=hyplus,
            hm=hm,
            bot_coor=bot_coor,
            top_coor=top_coor,
            period=period,
            half_amplitude=half_amp,
            cone_count=cnum,
        )
