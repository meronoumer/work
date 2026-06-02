-- 0001_schema.sql
-- Go Clarifi MCP Token Ledger (PIU + Grid Tokens) - Schema v1
-- Purpose: multi-tenant, API-key auth, wallet+ledger, reservations, usage events,
--          pricing versions, allowance + alert policies.
-- Notes: SOC2-friendly (no raw payloads stored; metadata only).
-- Run in Supabase SQL editor or via migrations.

-- =========================
-- Extensions
-- =========================
create extension if not exists pgcrypto;

-- =========================
-- 1) TENANCY + AUTH
-- =========================

create table if not exists tenants (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  status text not null default 'active', -- active | suspended
  created_at timestamptz not null default now()
);

create table if not exists tenant_users (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references tenants(id) on delete cascade,
  user_id uuid not null, -- maps to auth.users.id if using Supabase Auth
  role text not null default 'member', -- owner | admin | member | read_only
  created_at timestamptz not null default now(),
  unique (tenant_id, user_id)
);

-- Store hashed API keys only.
create table if not exists api_keys (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references tenants(id) on delete cascade,
  key_hash text not null unique,
  name text,
  status text not null default 'active', -- active | revoked
  created_at timestamptz not null default now(),
  revoked_at timestamptz
);

create index if not exists idx_api_keys_tenant on api_keys(tenant_id);
create index if not exists idx_api_keys_hash on api_keys(key_hash);

-- =========================
-- 2) PRICING (VERSIONED)
-- =========================

create table if not exists pricing_versions (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references tenants(id) on delete cascade,
  version text not null,               -- e.g., "v1", "2026-01"
  is_active boolean not null default false,
  created_at timestamptz not null default now(),
  unique (tenant_id, version)
);

-- Each tool may have a base PIU and token mapping; variable is optional.
create table if not exists tool_pricing (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references tenants(id) on delete cascade,
  pricing_version_id uuid not null references pricing_versions(id) on delete cascade,

  tool_name text not null,

  -- PIU pricing knobs (fidelity-based)
  base_piu integer not null default 1, -- 1 PIU = one physics engine invocation (default)
  -- Grid-token mapping (accounting)
  grid_tokens_per_piu integer not null default 100, -- example: 100 Grid Tokens = $0.01

  -- Variable pricing knobs (optional)
  tokens_per_unit numeric not null default 0, -- e.g., per 1k fields, per 1k rows, etc.
  unit_name text not null default 'unit',     -- e.g., "schema_field", "row", "kb", "complexity"
  min_tokens integer not null default 0,
  max_tokens integer, -- nullable for uncapped

  created_at timestamptz not null default now(),

  unique (tenant_id, pricing_version_id, tool_name)
);

create index if not exists idx_tool_pricing_tool
  on tool_pricing(tenant_id, pricing_version_id, tool_name);

-- Optional: one-row table for global token->USD display rates (informational).
-- Billing settlement can remain off-chain/outside DB; this is for UI/reporting.
create table if not exists token_rate_cards (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references tenants(id) on delete cascade,
  pricing_version_id uuid not null references pricing_versions(id) on delete cascade,

  usd_per_100_grid_tokens numeric not null default 0.01, -- e.g., $0.01 per 100 tokens
  notes text,
  created_at timestamptz not null default now(),

  unique (tenant_id, pricing_version_id)
);

-- =========================
-- 3) TOKEN WALLETS + LEDGER
-- =========================

-- Wallet = mutable balance; Ledger = immutable audit trail.
create table if not exists token_wallets (
  tenant_id uuid primary key references tenants(id) on delete cascade,
  balance_tokens bigint not null default 0,
  reserved_tokens bigint not null default 0,
  updated_at timestamptz not null default now()
);

create table if not exists token_ledger (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references tenants(id) on delete cascade,

  event_type text not null,
  -- grant_monthly | grant_prepaid | reserve | finalize | release | adjust | refund

  delta_tokens bigint not null, -- +credit / -debit
  request_id text,              -- idempotency key from gateway
  tool_name text,
  api_key_id uuid references api_keys(id),

  metadata jsonb not null default '{}'::jsonb, -- no raw payloads
  created_at timestamptz not null default now()
);

create index if not exists idx_token_ledger_tenant_time
  on token_ledger(tenant_id, created_at desc);

create index if not exists idx_token_ledger_request
  on token_ledger(tenant_id, request_id);

-- =========================
-- 4) RESERVATIONS (2-PHASE COMMIT)
-- =========================

create table if not exists token_reservations (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references tenants(id) on delete cascade,
  request_id text not null, -- idempotency across reserve/finalize
  tool_name text not null,

  estimated_tokens bigint not null,
  reserved_tokens bigint not null,
  status text not null default 'reserved', -- reserved | finalized | released | expired
  api_key_id uuid references api_keys(id),

  created_at timestamptz not null default now(),
  finalized_at timestamptz,

  unique (tenant_id, request_id)
);

create index if not exists idx_token_reservations_tenant_status
  on token_reservations(tenant_id, status);

-- =========================
-- 5) USAGE EVENTS (STATEMENTS + ANALYTICS)
-- =========================

create table if not exists usage_events (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references tenants(id) on delete cascade,
  request_id text not null,
  tool_name text not null,
  api_key_id uuid references api_keys(id),

  -- What you billed
  charged_tokens bigint not null,

  -- Fidelity metadata (optional but recommended)
  piu_count integer not null default 0,
  engines jsonb not null default '[]'::jsonb, -- list of engines invoked (names only)

  -- Captured provider usage (transparent; not necessarily billed 1:1)
  llm_provider text,
  llm_model text,
  llm_prompt_tokens integer,
  llm_completion_tokens integer,

  -- SOC2-safe metadata (no raw payloads)
  meta jsonb not null default '{}'::jsonb,

  created_at timestamptz not null default now(),

  unique (tenant_id, request_id)
);

create index if not exists idx_usage_events_tenant_time
  on usage_events(tenant_id, created_at desc);

create index if not exists idx_usage_events_tool_time
  on usage_events(tenant_id, tool_name, created_at desc);

-- =========================
-- 6) ALLOWANCES + ALERTS
-- =========================

create table if not exists monthly_allowances (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references tenants(id) on delete cascade,
  month date not null, -- first day of month
  granted_tokens bigint not null,
  created_at timestamptz not null default now(),
  unique (tenant_id, month)
);

create table if not exists token_alert_policies (
  tenant_id uuid primary key references tenants(id) on delete cascade,
  warn_threshold_pct integer not null default 80,
  hard_cap boolean not null default true,
  created_at timestamptz not null default now()
);

create table if not exists token_alert_events (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references tenants(id) on delete cascade,
  event_type text not null, -- warn | cap_hit
  message text,
  meta jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_token_alert_events_tenant_time
  on token_alert_events(tenant_id, created_at desc);

-- =========================
-- 7) OPTIONAL: BASIC RETENTION HELPERS
-- =========================
-- Supabase/Postgres doesn’t automatically purge rows.
-- For 365-day retention, you can run a scheduled job (pg_cron) later.
-- Example purge statements (do not enable blindly):
-- delete from usage_events where created_at < now() - interval '365 days';
-- delete from token_ledger where created_at < now() - interval '365 days';
-- delete from token_alert_events where created_at < now() - interval '365 days';
