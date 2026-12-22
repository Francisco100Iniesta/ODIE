#!/usr/bin/env python3
"""Evaluation Engine — punto de entrada (stdlib únicamente).

Ejemplos:
  python3 ee.py fingerprint
  python3 ee.py run experiments/2026-12-18-ee-selftest/experiment.json
  python3 ee.py report experiments/2026-12-18-ee-selftest/experiment.json
  python3 ee.py baseline make --out baselines/baseline-v0-20261218.json --label v0-20261218
  python3 ee.py baseline check --baseline baselines/baseline-v0-20261218.json
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ee.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
