"""Pure deterministic cash simulation library.

Module boundary rule (ADR-0001):
- Zero database, filesystem, HTTP, randomness, or ML/pandas imports.
"""

from vyaparsetu.cash_engine.models import CashEvent, CashSimulationResult, Provenance
from vyaparsetu.cash_engine.simulate import simulate

__all__ = ["CashEvent", "CashSimulationResult", "Provenance", "simulate"]
