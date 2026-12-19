from __future__ import annotations

import json

from pylamdo.cli import PyLamdoRunner

if __name__ == "__main__":
    runner = PyLamdoRunner()
    parsed = runner.build_parser().parse_args()
    print(json.dumps(runner.execute(parsed), indent=2))
