# billing.md
# Go Clarifi MCP — Billing, Grid Tokens & PIUs

## Purpose
This document defines how usage is measured, metered, and billed within the Go Clarifi MCP using **Grid Tokens** and **Physics Invocation Units (PIUs)**. It is designed to be readable by engineering, finance, procurement, and compliance teams.

---

## Core Concepts

### Physics Invocation Unit (PIU)
A **Physics Invocation Unit (PIU)** represents a single deterministic execution of a domain-specific physics engine within the Go Clarifi MCP.

Each PIU corresponds to:
- One bounded execution of a physics engine
- Deterministic or constrained probabilistic computation
- Governance, audit logging, and integrity checks
- A known cost *before* execution

PIUs are:
- **Atomic** – cannot be subdivided
- **Composable** – multiple PIUs form higher-fidelity reasoning chains
- **Deterministic in cost** – invocation count is known upfront
- **Provider-agnostic** – independent of LLM vendor or model

PIUs are the **fundamental unit of fidelity**.

---

### Grid Tokens
**Grid Tokens** are the normalized accounting unit used to meter and bill PIU-based computation.

Grid Tokens:
- Represent deterministic compute and reasoning effort
- Are anchored to industry-standard token economics for transparency
- Abstract away provider-specific token volatility
- Serve as the ledger unit for wallets, reservations, and usage statements

> Grid Tokens are *not* equivalent to LLM provider tokens.  
> Provider token usage is captured for transparency, but billing is performed in Grid Tokens.

---

## Canonical Mapping (Pricing Version v1)

| Concept | Mapping |
|------|--------|
| 1 PIU | 100 Grid Tokens |
| 100 Grid Tokens | $0.01 USD |
| 1 PIU | **$0.01 fidelity cost** |

This mapping is:
- Versioned
- Adjustable over time
- Published via rate card

---

## Fidelity-Based Pricing Model

Rather than charging by prompt length, Go Clarifi bills by **reasoning fidelity**, defined by the number of physics engines invoked.

### Fidelity Tiers

#### Tier 1 — Baseline Fidelity
- **Engines:** 1–2
- **PIUs:** 1–2
- **Cost:** $0.01–$0.02 per request
- **Use Cases:** Triage, exploration, early signal detection

#### Tier 2 — Operational Fidelity
- **Engines:** 3–5
- **PIUs:** 3–5
- **Cost:** $0.03–$0.05 per request
- **Use Cases:** Production workflows, operational decisions

#### Tier 3 — Strategic Fidelity
- **Engines:** 6–8
- **PIUs:** 6–8
- **Cost:** $0.06–$0.08 per request
- **Use Cases:** High-stakes decisions, executive analysis

#### Tier 4 — Systemic / Macro Fidelity
- **Engines:** 9+
- **PIUs:** 9–12+
- **Cost:** $0.09–$0.12+ per request
- **Use Cases:** System-wide modeling, long-horizon risk analysis

---

## Billing Mechanics

### What Is Billed
- Number of **PIUs executed**
- Converted into **Grid Tokens**
- Settled in USD using the active pricing version

### What Is Captured (Transparency)
- LLM provider
- Model name
- Prompt tokens
- Completion tokens

Captured data is used for:
- Auditability
- Cost attribution
- Performance optimization

Captured data is **not** used as the primary billing unit.

---

## Token Wallets & Allowances

Each tenant has:
- A **token wallet** (balance + reserved)
- **Monthly allowance** (reset each billing cycle)
- Optional **prepaid top-ups**

### Controls
- **Hard caps** prevent overruns
- **Warning thresholds** (e.g., 80%) trigger alerts
- **Reservation model** ensures long-running jobs do not exceed budget

---

## Reservation & Settlement Flow

1. **Estimate**
   - PIUs and Grid Tokens are estimated before execution
2. **Reserve**
   - Tokens are reserved (hard cap enforced)
3. **Execute**
   - Physics engines run
4. **Finalize**
   - Actual tokens are charged
   - Unused tokens are released
5. **Record**
   - Usage event and ledger entries are written

This guarantees:
- Deterministic billing
- Idempotency
- SOC2-grade audit trails

---

## Usage Statements & Reporting

Customers can retrieve:
- Usage by date range
- Usage by tool / engine
- PIUs consumed
- Grid Tokens charged
- Captured provider token usage

Statements are exportable (CSV/JSON) and suitable for finance reconciliation.

---

## Compliance & Data Handling

- No raw prompts, completions, or payloads are stored
- Metadata only (hashes, counts, sizes, engine names)
- Immutable ledger for auditability
- Designed to meet SOC2 logging and traceability expectations

---

## Summary

Go Clarifi bills for **deterministic reasoning fidelity**, not text length.

- **PIUs** measure *what was done*
- **Grid Tokens** measure *how much compute was consumed*
- **USD pricing** is predictable, auditable, and architecture-driven

This model provides clarity for engineering, predictability for finance, and transparency for customers.
