"""
token_meter.py
Go Clarifi MCP — Grid Tokens + PIU Metering (v1)

Purpose
-------
A small, clean module that:
1) Estimates PIUs and Grid Tokens for a tool request (base + variable).
2) Reserves tokens via Supabase RPC (hard cap enforcement).
3) Finalizes tokens with actuals + (optional) LLM provider usage.
4) Releases tokens on failure.

Design Principles
-----------------
- PIU is the fidelity primitive (how many physics engine invocations).
- Grid Tokens are the ledger unit (wallet balance + audit trail).
- Provider token usage is captured for transparency, not primary billing.
- Idempotency is enforced by request_id across reserve/finalize/release.

Security / SOC2 Notes
---------------------
- Do NOT store raw payloads in metadata; only safe metadata:
  sizes, counts, hashes, engine names, versions, durations.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Tuple

# If you already construct a supabase client elsewhere, pass it in.
# This module assumes a Supabase client that supports .rpc(name, args).execute()
# e.g., from supabase import create_client


# -------------------------
# Constants (v1 defaults)
# -------------------------
DEFAULT_GRID_TOKENS_PER_PIU = int(os.getenv("GRID_TOKENS_PER_PIU", "100"))
DEFAULT_PRICING_VERSION = os.getenv("PRICING_VERSION", "v1")

# You can define "unit" scaling by tool in a pricing table. For v1, keep it simple.
# Variable tokens = ceil(tokens_per_unit * units) + base_tokens
# This module accepts tokens_per_unit from the DB pricing row or tool config.


# -------------------------
# Data Models
# -------------------------
@dataclass(frozen=True)
class ProviderUsage:
    """Transparent LLM token usage capture (not necessarily billed 1:1)."""
    provider: Optional[str] = None
    model: Optional[str] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None


@dataclass(frozen=True)
class MeterEstimate:
    """Pre-execution estimate for reservation."""
    request_id: str
    tool_name: str
    engines: List[str]  # engines invoked (names only)
    piu_count: int
    grid_tokens_estimated: int
    pricing_version: str
    # Safe metadata (no raw payloads)
    meta: Dict[str, Any]


@dataclass(frozen=True)
class MeterFinalize:
    """Post-execution settlement details."""
    request_id: str
    tool_name: str
    engines: List[str]
    piu_count: int
    grid_tokens_actual: int
    provider_usage: ProviderUsage
    meta: Dict[str, Any]


# -------------------------
# Utilities
# -------------------------
def new_request_id(prefix: str = "req") -> str:
    """Creates an idempotent request id for reserve/finalize. Store this with the workflow."""
    return f"{prefix}_{uuid.uuid4().hex}"


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def safe_meta(
    *,
    payload_bytes: Optional[int] = None,
    payload_hash: Optional[str] = None,
    units: Optional[float] = None,
    unit_name: Optional[str] = None,
    engine_versions: Optional[Dict[str, str]] = None,
    duration_ms: Optional[int] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build SOC2-safe metadata record (no raw payload)."""
    meta: Dict[str, Any] = {
        "pricing_version": DEFAULT_PRICING_VERSION,
        "timestamp_unix": int(time.time()),
    }
    if payload_bytes is not None:
        meta["payload_bytes"] = int(payload_bytes)
    if payload_hash is not None:
        meta["payload_hash"] = payload_hash
    if units is not None:
        meta["units"] = float(units)
    if unit_name is not None:
        meta["unit_name"] = unit_name
    if engine_versions is not None:
        meta["engine_versions"] = engine_versions
    if duration_ms is not None:
        meta["duration_ms"] = int(duration_ms)
    if extra:
        # Ensure extra contains only safe metadata; caller is responsible
        meta.update(extra)
    return meta


# -------------------------
# Pricing / Estimation
# -------------------------
class TokenPolicy:
    """
    TokenPolicy:
    - Converts engine invocations (PIU) + workload units into Grid Tokens.
    - Designed to be replaced by a DB-driven pricing policy.
    """

    def __init__(self, grid_tokens_per_piu: int = DEFAULT_GRID_TOKENS_PER_PIU):
        self.grid_tokens_per_piu = int(grid_tokens_per_piu)

    def estimate(
        self,
        tool_name: str,
        engines: List[str],
        *,
        base_piu: Optional[int] = None,
        base_tokens: Optional[int] = None,
        units: float = 0.0,
        tokens_per_unit: float = 0.0,
        min_tokens: int = 0,
        max_tokens: Optional[int] = None,
        pricing_version: str = DEFAULT_PRICING_VERSION,
        meta: Optional[Dict[str, Any]] = None,
        request_id: Optional[str] = None,
    ) -> MeterEstimate:
 