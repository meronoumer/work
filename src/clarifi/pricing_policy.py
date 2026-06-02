"""
pricing_policy.py
Go Clarifi MCP — Pricing Policy + Fidelity Tiers (PIU first-class) v1

Purpose
-------
A small policy module that:
- Defines PIU as the primitive (physics engine invocations).
- Maps PIU -> Grid Tokens (accounting).
- Provides a clean, versioned, explainable rate card.
- Supports two modes:
    1) Static in-code defaults (good for pilot)
    2) DB-driven pricing via Supabase (recommended once stable)

This module does NOT debit tokens; it only computes estimates/actuals.

Design
------
- Fidelity is measured by PIU count (how many engines invoked).
- Each engine invocation costs 1 PIU by default (v1).
- Grid Tokens are debited based on PIU count + optional variable work.
- "Variable work" is expressed as additional Grid Tokens derived from:
    - metadata units (e.g., schema_fields, tables, bytes, complexity)
    - per-tool tokens_per_unit policy.

You can keep variable pricing at 0 for early pilots and still have a sound model.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


# -------------------------
# Versioning
# -------------------------
PRICING_VERSION = os.getenv("PRICING_VERSION", "v1")

# PIU -> Grid Tokens mapping (accounting primitive)
GRID_TOKENS_PER_PIU = int(os.getenv("GRID_TOKENS_PER_PIU", "100"))

# Informational settlement mapping (for docs/UI, not required for ledger)
USD_PER_100_GRID_TOKENS = float(os.getenv("USD_PER_100_GRID_TOKENS", "0.01"))


# -------------------------
# Fidelity Tiers (rate card)
# -------------------------
@dataclass(frozen=True)
class FidelityTier:
    name: str
    min_piu: int
    max_piu: Optional[int]  # None = open-ended
    description: str

    def contains(self, piu: int) -> bool:
        if piu < self.min_piu:
            return False
        if self.max_piu is None:
            return True
        return piu <= self.max_piu


FIDELITY_TIERS: List[FidelityTier] = [
    FidelityTier(
        name="Tier 1 — Baseline Fidelity",
        min_piu=1,
        max_piu=2,
        description="Fast, low-cost directional insight (triage, exploration).",
    ),
    FidelityTier(
        name="Tier 2 — Operational Fidelity",
        min_piu=3,
        max_piu=5,
        description="Production-grade decisions with organizational context.",
    ),
    FidelityTier(
        name="Tier 3 — Strategic Fidelity",
        min_piu=6,
        max_piu=8,
        description="High-stakes, high-confidence reasoning for leadership workflows.",
    ),
    FidelityTier(
        name="Tier 4 — Systemic / Macro Fidelity",
        min_piu=9,
        max_piu=None,
        description="System-wide modeling, long-horizon risk analysis, macro simulations.",
    ),
]


def tier_for_piu(piu: int) -> FidelityTier:
    for t in FIDELITY_TIERS:
        if t.contains(piu):
            return t
    # Fallback (should never happen)
    return FIDELITY_TIERS[0]


# -------------------------
# Tool Pricing (static defaults)
# -------------------------
@dataclass(frozen=True)
class ToolPricing:
    """
    Static policy for a tool under a given version.
    - base_piu: how many PIUs are charged regardless of engine list (rare; default None)
    - grid_tokens_per_piu: override mapping (rare; keep default usually)
    - tokens_per_unit/unit_name: variable work pricing (optional)
    - min_tokens/max_tokens: clamps
    """
    tool_name: str
    base_piu: Optional[int] = None
    grid_tokens_per_piu: int = GRID_TOKENS_PER_PIU
    tokens_per_unit: float = 0.0
    unit_name: str = "unit"
    min_tokens: int = 0
    max_tokens: Optional[int] = None


# Pilot-friendly static pricing:
# Start simple: 1 PIU per engine invocation, variable tokens disabled.
# You can progressively add variable pricing per tool as you learn workload drivers.
STATIC_TOOL_PRICING: Dict[str, ToolPricing] = {
    # Insurance-specific examples (rename to your real tools)
    "audit_policy_risk": ToolPricing(tool_name="audit_policy_risk"),
    "audit_claims_entropy": ToolPricing(tool_name="audit_claims_entropy"),
    "audit_underwriting_friction": ToolPricing(tool_name="audit_underwriting_friction"),
    "sim_portfolio_stability": ToolPricing(tool_name="sim_portfolio_stability"),
    # Data substrate (metadata) example
    "ifmi_schema_thermo": ToolPricing(
        tool_name="ifmi_schema_thermo",
        # Optional variable pricing: tokens per schema field (example only)
        tokens_per_unit=0.0,  # keep 0.0 in v1 until you want variability
        unit_name="schema_field",
    ),
}


# -------------------------
# Core API
# -------------------------
def compute_piu(engines: List[str], base_piu: Optional[int] = None) -> int:
    """
    Compute PIU for a request.
    v1: PIU = number of engines invoked (atomic engine executions).
    If base_piu is provided, that overrides (rare).
    """
    if base_piu is not None:
        return int(base_piu)
    return max(1, len(engines))


def compute_grid_tokens(
    engines: List[str],
    tool_name: str,
    *,
    units: float = 0.0,
    override_tokens_per_unit: Optional[float] = None,
    override_unit_name: Optional[str] = None,
    min_tokens: Optional[int] = None,
    max_tokens: Optional[int] = None,
) -> Tuple[int, Dict[str, Any]]:
    """
    Compute Grid Tokens for billing.
    Returns (total_tokens, breakdown_dict).
    """

    pricing = STATIC_TOOL_PRICING.get(tool_name, ToolPricing(tool_name=tool_name))

    piu = compute_piu(engines, pricing.base_piu)

    grid_tokens_per_piu = int(pricing.grid_tokens_per_piu)
    base_tokens = piu * grid_tokens_per_piu

    tokens_per_unit = float(override_tokens_per_unit) if override_tokens_per_unit is not None else float(pricing.tokens_per_unit)
    unit_name = str(override_unit_name) if override_unit_name is not None else str(pricing.unit_name)

    variable_tokens = 0
    if tokens_per_unit > 0 and units and units > 0:
        variable_tokens = int(math.ceil(tokens_per_unit * float(units)))

    total = base_tokens + variable_tokens

    clamp_min = int(min_tokens) if min_tokens is not None else int(pricing.min_tokens)
    clamp_max = int(max_tokens) if max_tokens is not None else (int(pricing.max_tokens) if pricing.max_tokens is not None else None)

    if total < clamp_min:
        total = clamp_min
    if clamp_max is not None and total > clamp_max:
        total = clamp_max

    breakdown = {
        "pricing_version": PRICING_VERSION,
        "tool_name": tool_name,
        "tier": tier_for_piu(piu).name,
        "piu_count": piu,
        "grid_tokens_per_piu": grid_tokens_per_piu,
        "base_tokens": base_tokens,
        "variable_tokens": variable_tokens,
        "units": float(units) if units else 0.0,
        "unit_name": unit_name,
        "tokens_per_unit": tokens_per_unit,
        "min_tokens": clamp_min,
        "max_tokens": clamp_max,
        "total_tokens": total,
        # Informational (display-only)
        "usd_estimate": usd_estimate_from_grid_tokens(total),
    }

    return int(total), breakdown


def usd_estimate_from_grid_tokens(grid_tokens: int) -> float:
    """
    Display-only: estimate USD for UI and rate cards.
    Example mapping: $0.01 per 100 Grid Tokens.
    """
    return round((float(grid_tokens) / 100.0) * USD_PER_100_GRID_TOKENS, 6)


def build_rate_card_md() -> str:
    """
    Generates a markdown snippet showing fidelity tiers and PIU pricing.
    Useful for docs or a README section.
    """
    lines: List[str] = []
    lines.append(f"## Rate Card (Pricing {PRICING_VERSION})")
    lines.append("")
    lines.append(f"- **1 PIU** = one physics engine invocation")
    lines.append(f"- **1 PIU** = **{GRID_TOKENS_PER_PIU} Grid Tokens**")
    lines.append(f"- **{GRID_TOKENS_PER_PIU} Grid Tokens** ≈ **${USD_PER_100_GRID_TOKENS:.2f}** (display-only)")
    lines.append("")
    lines.append("### Fidelity Tiers")
    lines.append("")
    for t in FIDELITY_TIERS:
        rng = f"{t.min_piu}–{t.max_piu}" if t.max_piu is not None else f"{t.min_piu}+"
        min_cost = usd_estimate_from_grid_tokens(t.min_piu * GRID_TOKENS_PER_PIU)
        max_cost = usd_estimate_from_grid_tokens(t.max_piu * GRID_TOKENS_PER_PIU) if t.max_piu is not None else None
        cost_rng = f"${min_cost:.2f}–${max_cost:.2f}" if max_cost is not None else f"${min_cost:.2f}+"
        lines.append(f"**{t.name}**")
        lines.append(f"- PIUs: {rng}")
        lines.append(f"- Estimated Cost: {cost_rng} per request")
        lines.append(f"- {t.description}")
        lines.append("")
    return "\n".join(lines)
