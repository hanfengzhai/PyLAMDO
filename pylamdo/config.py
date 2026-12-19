from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ShearDesignBounds:
    """Parameter bounds for antimicrobial cone geometry under shear flow."""

    r_x: tuple[float, float] = (0.1, 0.9)
    r_y: tuple[float, float] = (0.1, 0.9)
    height: tuple[float, float] = (15.0, 20.0)
    cone_count: tuple[float, float] = (5.0, 10.9)

    def as_dict(self) -> dict[str, tuple[float, float]]:
        return {
            "R_x": self.r_x,
            "R_y": self.r_y,
            "h": self.height,
            "n": self.cone_count,
        }


@dataclass(frozen=True)
class VibrationDesignBounds:
    """Parameter bounds for antimicrobial cone geometry under lateral vibration."""

    r_x: tuple[float, float] = (0.1, 0.9)
    r_y: tuple[float, float] = (0.1, 0.9)
    height: tuple[float, float] = (5.0, 10.0)
    cone_count: tuple[float, float] = (5.0, 10.9)
    period: tuple[float, float] = (1e-5, 1.0)
    amplitude: tuple[float, float] = (8e-7, 4e-6)

    def as_dict(self) -> dict[str, tuple[float, float]]:
        return {
            "R_x": self.r_x,
            "R_y": self.r_y,
            "h": self.height,
            "n": self.cone_count,
            "T": self.period,
            "M": self.amplitude,
        }
