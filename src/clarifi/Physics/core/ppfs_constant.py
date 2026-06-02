# ppfs_constant.py
"""
PPFS Constant Module - Core Invariant for Insurance Regulation Universe

PPFS = Policyholder Protection via Fairness and Solvency
       = Fair Claims & Trade Practices × Solvency Assurance

This file defines the central, universal "physics constant" that all insurance providers in the US
must respect, regardless of state, line of business, or carrier size.

Like c (speed of light) in physics, PPFS is treated as an invariant:
- It cannot be violated without triggering enforcement or systemic instability.
- All other regulatory constructs (state codes, endorsements, claims handling) orbit around it.
- Used as the anchor for violation detection, integrity scoring (PII/RCI), and MCP constraint enforcement.

Exported constants and functions:
- PPFS_INVARIANT: Symbolic and numeric representation
- FAIRNESS_COMPONENTS: List of universal unfair trade/claims prohibitions
- SOLVENCY_GUARDRAILS: Key solvency requirements
- check_ppfs_compliance(): Simple rule-based violation scanner
"""

import sympy as sp
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

# -----------------------------------------------------------------------------
# 1. Symbolic Definition of the PPFS Invariant
# -----------------------------------------------------------------------------

# Core symbolic variables
F_fair = sp.symbols('F_fair')          # Fairness force (unfair practices prohibition)
S_solv  = sp.symbols('S_solv')          # Solvency assurance strength
PPFS = F_fair * S_solv                 # The multiplicative constant (E=mc² equivalent)

# Deviation from PPFS creates regulatory "energy" / instability
x_dev = sp.Function('x_dev')(sp.symbols('t'))  # Compliance deviation over time
gamma_reg = sp.symbols('gamma_reg')            # State-level friction / variation
regulatory_force = gamma_reg * x_dev.diff(sp.symbols('t')) + (1 - PPFS) * x_dev

# -----------------------------------------------------------------------------
# 2. Numeric & Human-Readable Constants
# -----------------------------------------------------------------------------

@dataclass(frozen=True)
class PPFSInvariant:
    name: str = "PPFS"
    description: str = (
        "Policyholder Protection via Fairness and Solvency: "
        "The universal invariant ensuring all US insurers protect consumers through "
        "fair treatment and financial stability. "
        "Breaches lead to enforcement, license revocation, or systemic risk."
    )
    symbolic_form: sp.Expr = PPFS
    components: Tuple[str, str] = ("Fair Claims & Trade Practices", "Solvency Assurance")
    strength_scale: float = 1.0  # Normalized; can be tuned per context

PPFS_CONSTANT = PPFSInvariant()

# Universal Fairness Components (derived from NAIC Model #880 & #900 + common law)
FAIRNESS_COMPONENTS: List[Dict[str, str]] = [
    {"rule": "Prohibition of misrepresentation", "source": "NAIC #880", "impact": "High"},
    {"rule": "No false advertising or twisting", "source": "NAIC #880", "impact": "High"},
    {"rule": "Unfair discrimination prohibited", "source": "NAIC #880", "impact": "High"},
    {"rule": "Prompt & reasonable claims investigation", "source": "NAIC #900", "impact": "Critical"},
    {"rule": "No unfair claim denial or delay", "source": "NAIC #900", "impact": "Critical"},
    {"rule": "Duty of utmost good faith (uberrimae fidei)", "source": "Common law", "impact": "Fundamental"},
]

# Universal Solvency Guardrails (NAIC RBC + state adoption)
SOLVENCY_GUARDRAILS: List[Dict[str, str]] = [
    {"rule": "Minimum capital & surplus requirements", "source": "NAIC RBC Model", "impact": "Critical"},
    {"rule": "Risk-Based Capital (RBC) monitoring", "source": "NAIC RBC Model", "impact": "Critical"},
    {"rule": "Annual/quarterly financial reporting", "source": "State adoption", "impact": "High"},
    {"rule": "State Guaranty Association protection", "source": "All 50 states", "impact": "High"},
    {"rule": "Licensing & continuing authority", "source": "State DOI", "impact": "Gatekeeper"},
]

# -----------------------------------------------------------------------------
# 3. Utility Functions for PPFS Compliance Checking
# -----------------------------------------------------------------------------

def check_ppfs_compliance(
    policy_data: Dict[str, any],
    threshold: float = 0.85
) -> Dict[str, any]:
    """
    Basic PPFS compliance scanner.

    Args:
        policy_data: Dict with keys like 'coverage_json', 'exclusions', 'premium',
                     'claim_settlement_terms', etc.
        threshold: Minimum compliance score to be considered "PPFS-aligned"

    Returns:
        Dict with score, flags, and explanation
    """
    score = 1.0
    flags = []

    # Fairness checks
    if 'misrepresentation_risk' in policy_data and policy_data['misrepresentation_risk']:
        score -= 0.30
        flags.append("Potential misrepresentation of benefits")

    if 'exclusions' not in policy_data or len(policy_data.get('exclusions', '')) < 50:
        score -= 0.20
        flags.append("Incomplete or missing exclusions")

    # Solvency / pricing sanity
    premium = policy_data.get('total_premium', 0)
    liability_limit = policy_data.get('liability_limit', 0)
    if liability_limit > 5000000 and premium < 8000:
        score -= 0.35
        flags.append("Potential underpricing / solvency concern")

    compliant = score >= threshold

    return {
        "ppfs_compliant": compliant,
        "compliance_score": round(score, 3),
        "flags": flags,
        "recommendation": "PPFS-aligned" if compliant else "Review required"
    }


def get_ppfs_summary() -> str:
    """Human-readable summary of the PPFS invariant for docs / logging."""
    return (
        f"{PPFS_CONSTANT.name}: {PPFS_CONSTANT.description}\n"
        f"Symbolic form: {sp.pretty(PPFS_CONSTANT.symbolic_form)}\n"
        f"Core components: {', '.join(PPFS_CONSTANT.components)}\n"
        f"Strength scale: {PPFS_CONSTANT.strength_scale}"
    )


# -----------------------------------------------------------------------------
# 4. Module Exports & Quick Demo
# -----------------------------------------------------------------------------

if __name__ == "__main__":
    print(get_ppfs_summary())
    print("\nExample compliance check:")
    example_policy = {
        "total_premium": 4500,
        "liability_limit": 10000000,
        "exclusions": "War, nuclear, intentional acts",
        "misrepresentation_risk": False
    }
    result = check_ppfs_compliance(example_policy)
    print(result)