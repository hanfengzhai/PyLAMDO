# PyLAMDO

**Py**thon-**LA**MMPS toolkit for **M**ultiscale, **M**ultiphysics, **M**aterials **D**esign and **O**ptimization.

![The schematic for PyLAMDO](/doc/pylammdo.001.jpeg)

## Modern Python Package

The repository now includes a clean, installable Python package (`pylamdo/`) that replaces legacy `bayesian-optimization` 1.x imports, fixes integer truncation of floating-point geometry variables in vibration simulations, validates all LAMMPS input decks (`n = 5..10`), and provides a pluggable LAMMPS session interface for testing and reproducible optimization. All original LAMMPS scripts and MATLAB post-processing files remain preserved in `antibiofilm-surface/` and `porous-material/`.

### Installation

```bash
pip install -e .
```

### Quick Start

```bash
python -m pylamdo.cli --mode shear --sim-dir antibiofilm-surface/simulations --init-points 10 --n-iter 90
```

For lateral vibration optimization:

```bash
python -m pylamdo.cli --mode vibration --sim-dir antibiofilm-surface/simulations --init-points 10 --n-iter 90
```

### Run Tests

```bash
pytest -v
```

## Repository Layout

- `pylamdo/`: modern Python package (`config.py`, `geometry.py`, `runner.py`, `optimizer.py`, `cli.py`).
- `tests/`: automated unit tests verifying cone lattice conversions, exact float variable passing, LAMMPS deck resolution, and GP-UCB Bayesian optimization.
- `antibiofilm-surface/`: LAMMPS input decks (`geo_*.lammps`, `comp_*.lammps`, `vibration_*.lammps`) and archival scripts.
- `porous-material/`: MATLAB post-processing utilities and data.
- `doc/`: supplementary PDF and schematic figures.

Copyright &copy; 2022, Hanfeng Zhai, Cornell University

## References

1. [Computational Design of Antimicrobial Active Surfaces via Automated Bayesian Optimization](https://doi.org/10.1021/acsbiomaterials.2c01079)

```bibtex
@article{Zhai2022,
  doi = {10.1021/acsbiomaterials.2c01079},
  url = {https://doi.org/10.1021/acsbiomaterials.2c01079},
  year = {2022},
  month = dec,
  publisher = {American Chemical Society ({ACS})},
  volume = {9},
  number = {1},
  pages = {269--279},
  author = {Hanfeng Zhai and Jingjie Yeo},
  title = {Computational Design of Antimicrobial Active Surfaces via Automated Bayesian Optimization},
  journal = {{ACS} Biomaterials Science {\&} Engineering}
}
```

2. [Controlling biofilm transport with porous metamaterials designed with Bayesian learning](https://doi.org/10.1016/j.jmbbm.2023.106127)

```bibtex
@article{Zhai2023,
  doi = {10.1016/j.jmbbm.2023.106127},
  url = {https://doi.org/10.1016/j.jmbbm.2023.106127},
  year = {2023},
  month = sep,
  publisher = {Elsevier {BV}},
  pages = {106127},
  author = {Hanfeng Zhai and Jingjie Yeo},
  title = {Controlling biofilm transport with porous metamaterials designed with Bayesian learning},
  journal = {Journal of the Mechanical Behavior of Biomedical Materials}
}
```
