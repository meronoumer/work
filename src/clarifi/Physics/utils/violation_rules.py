# violation_rules.py
"""
Shared Violation Rules & Scoring Logic for Clarifi Physics Engines

Central module for all PPFS-based compliance and integrity checks.
- Defines universal violation patterns derived from PPFS invariant
- Provides scoring functions (PII, RCI, etc.) used across engines
- Rule-based + configurable thresholds for maintainability
- Designed to be imported by any engine (policy_updates, metadata, regulatory_universe, etc.)

Usage example:
    from clarifi.Physics.utils.violation_rules import (
        check_ppfs_violations,
        compute_policy_integrity_index,
        VIOLATION_CATEGORIES
    )
"""

from typing import Dict, List, Tuple, Optional, Union
from dataclasses import dataclass
import json

# -----------------------------------------------------------------------------
# 1. Violation Categories & Weights (tunable)
# -----------------------------------------------------------------------------

@dataclass(frozen=True)
class ViolationRule:
    category: str
    description: str
    ppfs_impact: str          # "Fairness", "Solvency", or "Both"
    default_severity: float   # 0.0–1.0 (fraction of max penalty)
    detection_logic: str      # Human-readable condition

VIOLATION_CATEGORIES: Dict[str, ViolationRule] = {
    "misrepresentation": ViolationRule(
        category="misrepresentation",
        description="Misleading statements about coverage, benefits, or terms",
        ppfs_impact="Fairness",
        default_severity=0.40,
        detection_logic="premium too low vs. limits OR benefit promises not in policy"
    ),
    "incomplete_exclusions": ViolationRule(
        category="incomplete_exclusions",
        description="Missing, vague, or hidden exclusions violating transparency",
        ppfs_impact="Fairness",
        default_severity=0.25,
        detection_logic="exclusions text < 100 chars OR keywords missing"
    ),
    "unfair_claims_handling": ViolationRule(
        category="unfair_claims_handling",
        description="Indicators of delay, denial without basis, or bad faith",
        ppfs_impact="Fairness",
        default_severity=0.35,
        detection_logic="claim denial rate high OR no investigation documented"
    ),
    "underpricing_solvency_risk": ViolationRule(
        category="underpricing_solvency_risk",
        description="Premium inadequate for risk exposure (solvency concern)",
        ppfs_impact="Solvency",
        default_severity=0.45,
        detection_logic="liability limit > 3× premium threshold"
    ),
    "missing_essential_terms": ViolationRule(
        category="missing_essential_terms",
        description="Declarations or core terms absent or contradictory",
        ppfs_impact="Both",
        default_severity=0.50,
        detection_logic="no effective/expiration dates OR premium = 0"
    ),
    "discrimination_flag": ViolationRule(
        category="discrimination_flag",
        description="Unfair discrimination in rating or eligibility",
        ppfs_impact="Fairness",
        default_severity=0.30,
        detection_logic="rating factors violate NAIC #880"
    )
}

# Default scoring weights (can be overridden per engine/context)
DEFAULT_WEIGHTS = {
    "Fairness": 0.60,
    "Solvency": 0.40,
    "Both": 1.00
}

MAX_PII_SCORE = 100.0
COMPLIANCE_THRESHOLD = 0.85


# -----------------------------------------------------------------------------
# 2. Core Violation Detection & Scoring Functions
# -----------------------------------------------------------------------------

def detect_violations(policy_data: Dict[str, any]) -> List[Dict[str, any]]:
    """
    Scan policy data against defined violation rules.
    Returns list of detected violations with severity & explanation.
    """
    violations = []
    coverage = json.loads(policy_data.get('coverage_json', '{}'))
    exclusions = policy_data.get('exclusions', '')
    premium = policy_data.get('total_premium', 0.0)
    liability_limit = coverage.get('liability', {}).get('limit', 0)

    # Rule 1: Misrepresentation / Underpricing
    if liability_limit > 3000000 and premium < 10000:
        rule = VIOLATION_CATEGORIES["underpricing_solvency_risk"]
        violations.append({
            "category": rule.category,
            "severity": rule.default_severity,
            "message": f"High exposure (${liability_limit:,}) with low premium (${premium:,})",
            "ppfs_impact": rule.ppfs_impact
        })

    # Rule 2: Incomplete exclusions
    if len(exclusions.strip()) < 100 or "exclusion" not in exclusions.lower():
        rule = VIOLATION_CATEGORIES["incomplete_exclusions"]
        violations.append({
            "category": rule.category,
            "severity": rule.default_severity,
            "message": f"Exclusions text too short or vague ({len(exclusions)} chars)",
            "ppfs_impact": rule.ppfs_impact
        })

    # Rule 3: Missing essential terms
    if not policy_data.get('effective_date') or not policy_data.get('expiration_date'):
        rule = VIOLATION_CATEGORIES["missing_essential_terms"]
        violations.append({
            "category": rule.category,
            "severity": rule.default_severity,
            "message": "Missing effective/expiration dates",
            "ppfs_impact": rule.ppfs_impact
        })

    # Add more rules as needed (discrimination, claims handling proxies, etc.)

    return violations


def compute_policy_integrity_index(
    policy_data: Dict[str, any],
    violations: Optional[List[Dict]] = None,
    custom_weights: Optional[Dict] = None
) -> Dict[str, any]:
    """
    Calculate Policy Integrity Index (PII) based on detected violations.

    Returns:
        Dict with score, status, breakdown, and recommendation
    """
    if violations is None:
        violations = detect_violations(policy_data)

    weights = custom_weights or DEFAULT_WEIGHTS
    total_penalty = 0.0

    for v in violations:
        impact = v["ppfs_impact"]
        w = weights.get(impact, 1.0)
        total_penalty += v["severity"] * w

    # Normalize & invert to integrity score
    integrity_score = MAX_PII_SCORE * (1 - min(total_penalty, 1.0))
    compliant = integrity_score >= MAX_PII_SCORE * COMPLIANCE_THRESHOLD

    breakdown = {
        "total_penalty": round(total_penalty, 3),
        "violations_count": len(violations),
        "fairness_penalty": sum(v["severity"] for v in violations if v["ppfs_impact"] in ("Fairness", "Both")),
        "solvency_penalty": sum(v["severity"] for v in violations if v["ppfs_impact"] in ("Solvency", "Both"))
    }

    return {
        "policy_number": policy_data.get("policy_number", "unknown"),
        "pii_score": round(integrity_score, 2),
        "compliant": compliant,
        "threshold_used": COMPLIANCE_THRESHOLD,
        "breakdown": breakdown,
        "violations": violations,
        "recommendation": "Compliant - PPFS aligned" if compliant else "Review Required - PPFS violation risk"
    }


def format_violation_report(violations: List[Dict]) -> str:
    """Pretty-print violation findings for logs / UI."""
    if not violations:
        return "No violations detected."
    
    lines = ["Detected PPFS Violations:"]
    for v in violations:
        lines.append(
            f"  • {v['category'].upper()} ({v['ppfs_impact']} impact) "
            f"Severity: {v['severity']:.2f} - {v['message']}"
        )
    return "\n".join(lines)


# -----------------------------------------------------------------------------
# Quick Test / Demo
# -----------------------------------------------------------------------------

if __name__ == "__main__":
    # Example policy data
    test_policy = {
        "policy_number": "POL-TEST-001",
        "total_premium": 6200.0,
        "coverage_json": json.dumps({
            "liability": {"limit": 5000000, "deductible": 2500}
        }),
        "exclusions": "Standard exclusions only",
        "effective_date": "2025-01-01",
        "expiration_date": "2026-01-01"
    }

    print("Testing violation detection & PII scoring...\n")
    violations = detect_violations(test_policy)
    pii_result = compute_policy_integrity_index(test_policy, violations)

    print(format_violation_report(violations))
    print("\nPolicy Integrity Index Result:")
    print(json.dumps(pii_result, indent=2))