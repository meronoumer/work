# policy_metadata_engine.py
"""
Uniform Metadata Interpretation Engine for Insurance Regulatory Complexity

IMPORTANT FOR MCP/FASTAPI:
- This module MUST NOT print to stdout or display plots when imported.
- All demonstration/plotting/printing belongs under: if __name__ == "__main__":

Facade/MCP entrypoint:
- query_policies(...) -> JSON-serializable dict (no stdout prints)
"""

from __future__ import annotations

import os
import re
import json
import pickle
from typing import Any, Dict, Optional, List

# Use non-interactive backend for safety in headless environments
import matplotlib
matplotlib.use("Agg")

import numpy as np
import matplotlib.pyplot as plt
import sympy as sp

# Optional heavy deps: keep imports safe (do not hard-fail MCP if absent)
try:
    import faiss  # noqa: F401
except Exception:
    faiss = None

try:
    from sentence_transformers import SentenceTransformer  # noqa: F401
except Exception:
    SentenceTransformer = None


# -----------------------------------------------------------------------------
# 1) Symbolic model (SAFE: defining symbols has no side effects)
# -----------------------------------------------------------------------------
t_sym = sp.symbols("t")
x = sp.Function("x")(t_sym)  # Document consistency state
dec_core = sp.symbols("Declarations_Core")  # Universal truth constant
F_consistency = sp.symbols("F_fairness_consistency")
S_depth = sp.symbols("S_contract_depth")

# PII 'invariant': Multiplicative integrity
PII = F_consistency * S_depth * dec_core

# Discrepancy dynamics (violation deviation)
gamma_disc = sp.symbols("gamma_endorsement_variation")
langevin_disc = gamma_disc * x.diff(t_sym) + (x - dec_core) ** 2  # Pull to Dec truth


# -----------------------------------------------------------------------------
# 2) Core simulation primitives (SAFE: no execution at import)
# -----------------------------------------------------------------------------
DEFAULT_NUM_POLICIES = 400
DEFAULT_TIME_STEPS = 3000
DEFAULT_DT = 0.01

FRICTION_DOC = 1.0
DEC_COMPLIANT = 1.0
DEC_VIOLATOR = 0.5
VIOLATION_FREQ = 0.02
VIOLATION_STRENGTH = 2.5

DEC_TRUTH = 0.0
RADIUS = 2.5


def policy_potential(x_grid: np.ndarray, dec_strength: float = 1.0) -> np.ndarray:
    base = 0.4 * (x_grid) ** 4 - 12 * dec_strength * x_grid**2
    base += 1.2 * np.sin(4 * x_grid)
    base += 0.5 * np.cos(6 * x_grid)
    return base


def policy_force(x_grid: np.ndarray, dec_strength: float = 1.0) -> np.ndarray:
    return -(
        1.6 * x_grid**3
        - 24 * dec_strength * x_grid
        + 4.8 * np.cos(4 * x_grid)
        - 3 * np.sin(6 * x_grid)
    )


def simulate_policies(
    dec_strength: float,
    *,
    num_policies: int = DEFAULT_NUM_POLICIES,
    time_steps: int = DEFAULT_TIME_STEPS,
    dt: float = DEFAULT_DT,
    seed: Optional[int] = 42,
) -> np.ndarray:
    """
    Returns trajectories: shape (num_policies, time_steps).
    SAFE: called only when invoked explicitly.
    """
    if seed is not None:
        np.random.seed(seed)

    trajectories = np.zeros((num_policies, time_steps), dtype=float)
    positions = np.random.uniform(-5, 5, num_policies)
    trajectories[:, 0] = positions

    noise_scale = float(np.sqrt(2 * 0.6 * dt))

    for t in range(1, time_steps):
        pos = trajectories[:, t - 1]
        f = policy_force(pos, dec_strength)

        # Violation events (discrepancies introduced)
        if np.random.rand() < VIOLATION_FREQ:
            violators = np.random.choice(num_policies, size=max(1, int(0.15 * num_policies)), replace=False)
            f[violators] += VIOLATION_STRENGTH * np.random.randn(len(violators))

        noise = np.random.randn(num_policies) * noise_scale
        delta = (f / FRICTION_DOC + noise) * dt
        trajectories[:, t] = pos + delta

    return trajectories


def compute_pii(traj: np.ndarray, dec_strength: float) -> float:
    """
    Policy Integrity Index (PII) for a trajectory set.
    """
    final_pos = traj[:, -1]
    consistent = float(np.mean(np.abs(final_pos - DEC_TRUTH) < RADIUS))
    entropy = float(np.var(final_pos))
    depth = float(dec_strength * 12)
    pii = consistent * depth / (entropy + 0.4)
    return float(pii * 100)


# -----------------------------------------------------------------------------
# 3) MCP/Facade entrypoint (NO prints, NO plots)
# -----------------------------------------------------------------------------
def query_policies(
    db_path: Optional[str] = None,
    policy_id: Optional[str] = None,
    limit: int = 25,
    mode: str = "simulate",
    include_demo_metrics: bool = True,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Facade/MCP-safe policy metadata query engine.

    Current implementation:
    - "simulate" mode returns deterministic demo metrics (no external DB required).
    - Designed to be extended to real DB/document ingestion without breaking contract.

    Rules:
    - MUST NOT print to stdout
    - MUST return JSON-serializable dict
    """
    try:
        result: Dict[str, Any] = {
            "status": "success",
            "engine": "policy_metadata_engine",
            "mode": mode,
            "db_path": db_path,
            "policy_id": policy_id,
            "limit": int(limit),
            "result": [],
        }

        if mode == "simulate":
            if include_demo_metrics:
                traj_c = simulate_policies(DEC_COMPLIANT, num_policies=min(DEFAULT_NUM_POLICIES, 200), time_steps=1500, dt=DEFAULT_DT, seed=42)
                traj_v = simulate_policies(DEC_VIOLATOR, num_policies=min(DEFAULT_NUM_POLICIES, 200), time_steps=1500, dt=DEFAULT_DT, seed=43)
                pii_c = compute_pii(traj_c, DEC_COMPLIANT)
                pii_v = compute_pii(traj_v, DEC_VIOLATOR)

                result["demo_metrics"] = {
                    "pii_compliant": round(pii_c, 2),
                    "pii_violator": round(pii_v, 2),
                    "interpretation": {
                        "declarations_core": "Anchors universal truth",
                        "discrepancies_flag": "Endorsements/applications deviating from declarations indicate PPFS risk",
                        "pii_meaning": "Higher = greater alignment with declarations-centric guardrails",
                    },
                }

            # Provide a small, stable placeholder list that matches "query" semantics
            result["result"] = [
                {"policy_id": "SIM-0001", "pii_estimate": "high", "flags": []},
                {"policy_id": "SIM-0002", "pii_estimate": "low", "flags": ["declarations_discrepancy"]},
            ][: int(limit)]

            return result

        # Future modes (stub)
        return {
            "status": "error",
            "engine": "policy_metadata_engine",
            "message": f"Unsupported mode: {mode}. Use mode='simulate' for now.",
        }

    except Exception as e:
        return {"status": "error", "engine": "policy_metadata_engine", "message": str(e), "error_type": type(e).__name__}


# -----------------------------------------------------------------------------
# 4) Demo / visualization (ONLY under __main__)
# -----------------------------------------------------------------------------
def _run_demo() -> None:
    """
    Runs the symbolic prints + simulation + plots.
    This is intentionally separated so importing the module is side-effect free.
    """
    print("Policy Metadata Interpretation Engine - Declarations Core Model")
    print("Symbolic PII Invariant (Declarations-Centric):")
    sp.pprint(PII)
    print("\nDiscrepancy Dynamics (Deviation from Declarations Truth):")
    sp.pprint(langevin_disc)

    traj_compliant = simulate_policies(DEC_COMPLIANT, seed=42)
    traj_violator = simulate_policies(DEC_VIOLATOR, seed=43)

    pii_compliant = compute_pii(traj_compliant, DEC_COMPLIANT)
    pii_violator = compute_pii(traj_violator, DEC_VIOLATOR)

    x_grid = np.linspace(-7, 7, 1000)
    V_compliant = policy_potential(x_grid, DEC_COMPLIANT)
    V_violator = policy_potential(x_grid, DEC_VIOLATOR)

    fig, axs = plt.subplots(2, 2, figsize=(15, 12))

    # Potential landscapes
    axs[0, 0].plot(x_grid, V_compliant, label="Compliant (Declarations-Aligned)")
    axs[0, 0].plot(x_grid, V_violator, label="Violative (Discrepant)", alpha=0.7)
    axs[0, 0].set_title("Policy Metadata Potential (Declarations Core)")
    axs[0, 0].set_xlabel("Consistency Deviation")
    axs[0, 0].set_ylabel("Risk Energy")
    axs[0, 0].legend()

    # Compliant trajectories
    sample_c = traj_compliant[:25]
    for tr in sample_c:
        axs[0, 1].plot(np.arange(0, DEFAULT_TIME_STEPS * DEFAULT_DT, DEFAULT_DT), tr, alpha=0.5)
    axs[0, 1].axhspan(-RADIUS, RADIUS, alpha=0.2, label="Integrity Bound")
    axs[0, 1].set_title("Compliant Policies (Tight Hierarchy)")

    # Violator trajectories
    sample_v = traj_violator[:25]
    for tr in sample_v:
        axs[1, 0].plot(np.arange(0, DEFAULT_TIME_STEPS * DEFAULT_DT, DEFAULT_DT), tr, alpha=0.5)
    axs[1, 0].axhspan(-RADIUS, RADIUS, alpha=0.2)
    axs[1, 0].set_title("Violative Policies (Discrepancy Escape)")

    # PII comparison
    labels = ["Compliant (Declarations Truth)", "Violative (Misrepresentation)"]
    pii_vals = [pii_compliant, pii_violator]
    axs[1, 1].bar(labels, pii_vals, alpha=0.7)
    axs[1, 1].set_title("Policy Integrity Index (PII)")
    axs[1, 1].set_ylabel("PII Score (Higher = Greater PPFS Alignment)")

    plt.tight_layout()

    # Save instead of show (headless safe)
    out_dir = os.path.join(os.getcwd(), "output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "policy_metadata_engine_demo.png")
    plt.savefig(out_path, dpi=160)
    plt.close(fig)

    print("\nPolicy Metadata Engine Results:")
    print(f"- Compliant PII: {pii_compliant:.1f}")
    print(f"- Violative PII: {pii_violator:.1f}")
    print("- Declarations Page as core constant: Anchors universal truth")
    print("- Discrepancies (endorsements/applications) flag PPFS breaches")
    print(f"- Demo plot saved to: {out_path}")


if __name__ == "__main__":
    _run_demo()
