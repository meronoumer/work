-- 0002_rpc.sql
-- Go Clarifi MCP Token Ledger (PIU + Grid Tokens) - RPC Functions v1
-- Purpose: resolve API key -> tenant, reserve/finalize tokens with hard caps,
--          grant tokens, pricing lookup, and usage statements.
-- Notes: SOC2-friendly (metadata only; no raw payload storage).
-- Idempotency: request_id is required for reserve/finalize.

-- =========================
-- 0) Helpers
-- =========================

-- Resolve API key hash to tenant + api_key_id (stable)
create or replace function resolve_tenant_by_key(p_key_hash text)
returns table(tenant_id uuid, api_key_id uuid, status text)
language sql
stable
as $$
  select ak.tenant_id, ak.id as api_key_id, ak.status
  from api_keys ak
  where ak.key_hash = p_key_hash;
$$;

-- Get active pricing_version_id for tenant (stable)
create or replace function get_active_pricing_version(p_tenant_id uuid)
returns uuid
language sql
stable
as $$
  select pv.id
  from pricing_versions pv
  where pv.tenant_id = p_tenant_id
    and pv.is_active = true
  order by pv.created_at desc
  limit 1;
$$;

-- Get pricing row for a tool under active pricing version (stable)
create or replace function get_tool_pricing_active(
  p_tenant_id uuid,
  p_tool_name text
) returns tool_pricing
language sql
stable
as $$
  select tp.*
  from tool_pricing tp
  where tp.tenant_id = p_tenant_id
    and tp.pricing_version_id = get_active_pricing_version(p_tenant_id)
    and tp.tool_name = p_tool_name
  limit 1;
$$;

-- =========================
-- 1) Reserve Tokens (2-phase commit)
-- =========================

create or replace function reserve_tokens(
  p_tenant_id uuid,
  p_api_key_id uuid,
  p_request_id text,
  p_tool_name text,
  p_estimated_tokens bigint,
  p_metadata jsonb default '{}'::jsonb
) returns jsonb
language plpgsql
as $$
declare
  v_wallet token_wallets%rowtype;
  v_exists token_reservations%rowtype;
  v_policy token_alert_policies%rowtype;
  v_available bigint;
begin
  if p_request_id is null or length(trim(p_request_id)) = 0 then
    return jsonb_build_object('ok', false, 'error', 'REQUEST_ID_REQUIRED');
  end if;

  -- Idempotency: already reserved/finalized/released => return state
  select * into v_exists
  from token_reservations
  where tenant_id = p_tenant_id and request_id = p_request_id;

  if found then
    return jsonb_build_object(
      'ok', true,
      'status', v_exists.status,
      'reservation_id', v_exists.id,
      'reserved_tokens', v_exists.reserved_tokens
    );
  end if;

  -- Ensure wallet exists
  insert into token_wallets(tenant_id) values (p_tenant_id)
  on conflict (tenant_id) do nothing;

  -- Ensure policy exists (defaults)
  insert into token_alert_policies(tenant_id) values (p_tenant_id)
  on conflict (tenant_id) do nothing;

  select * into v_policy
  from token_alert_policies
  where tenant_id = p_tenant_id;

  -- Lock wallet row
  select * into v_wallet
  from token_wallets
  where tenant_id = p_tenant_id
  for update;

  v_available := v_wallet.balance_tokens - v_wallet.reserved_tokens;

  -- Hard cap enforcement
  if v_policy.hard_cap and v_available < p_estimated_tokens then
    insert into token_alert_events(tenant_id, event_type, message, meta)
    values (
      p_tenant_id,
      'cap_hit',
      'Token cap hit: reserve denied',
      jsonb_build_object(
        'request_id', p_request_id,
        'tool', p_tool_name,
        'need', p_estimated_tokens,
        'available', v_available
      )
    );

    return jsonb_build_object('ok', false, 'error', 'INSUFFICIENT_TOKENS', 'available', v_available);
  end if;

  -- Reserve tokens (increase reserved)
  update token_wallets
  set reserved_tokens = reserved_tokens + p_estimated_tokens,
      updated_at = now()
  where tenant_id = p_tenant_id;

  insert into token_reservations(
    tenant_id, request_id, tool_name,
    estimated_tokens, reserved_tokens, status, api_key_id
  ) values (
    p_tenant_id, p_request_id, p_tool_name,
    p_estimated_tokens, p_estimated_tokens, 'reserved', p_api_key_id
  );

  -- Ledger record (reservation is a hold, represented as negative delta)
  insert into token_ledger(
    tenant_id, event_type, delta_tokens, request_id, tool_name, api_key_id, metadata
  ) values (
    p_tenant_id, 'reserve', -p_estimated_tokens, p_request_id, p_tool_name, p_api_key_id, p_metadata
  );

  return jsonb_build_object('ok', true, 'status', 'reserved', 'reserved_tokens', p_estimated_tokens, 'available_before', v_available);
end;
$$;

-- =========================
-- 2) Finalize Tokens (charge actual, release remainder)
-- =========================

create or replace function finalize_tokens(
  p_tenant_id uuid,
  p_api_key_id uuid,
  p_request_id text,
  p_tool_name text,
  p_actual_tokens bigint,

  -- Optional transparency fields
  p_piu_count integer default 0,
  p_engines jsonb default '[]'::jsonb,

  p_llm_provider text default null,
  p_llm_model text default null,
  p_prompt_tokens int default null,
  p_completion_tokens int default null,

  p_meta jsonb default '{}'::jsonb
) returns jsonb
language plpgsql
as $$
declare
  v_wallet token_wallets%rowtype;
  v_res token_reservations%rowtype;
  v_release bigint;
begin
  if p_request_id is null or length(trim(p_request_id)) = 0 then
    return jsonb_build_object('ok', false, 'error', 'REQUEST_ID_REQUIRED');
  end if;

  -- Idempotency: if already finalized (usage event exists), return OK
  if exists (
    select 1 from usage_events
    where tenant_id = p_tenant_id and request_id = p_request_id
  ) then
    return jsonb_build_object('ok', true, 'status', 'already_finalized');
  end if;

  -- Lock reservation
  select * into v_res
  from token_reservations
  where tenant_id = p_tenant_id and request_id = p_request_id
  for update;

  if not found then
    return jsonb_build_object('ok', false, 'error', 'NO_RESERVATION');
  end if;

  if v_res.status <> 'reserved' then
    return jsonb_build_object('ok', true, 'status', v_res.status);
  end if;

  -- Lock wallet
  select * into v_wallet
  from token_wallets
  where tenant_id = p_tenant_id
  for update;

  -- release = reserved - actual (positive means refund to availability)
  v_release := v_res.reserved_tokens - p_actual_tokens;

  -- Apply settlement:
  -- - remove reserved hold fully
  -- - debit actual from balance
  update token_wallets
  set reserved_tokens = reserved_tokens - v_res.reserved_tokens,
      balance_tokens  = balance_tokens  - p_actual_tokens,
      updated_at = now()
  where tenant_id = p_tenant_id;

  -- mark reservation
  update token_reservations
  set status = 'finalized',
      finalized_at = now()
  where id = v_res.id;

  -- ledger: finalize (debit actual)
  insert into token_ledger(
    tenant_id, event_type, delta_tokens, request_id, tool_name, api_key_id, metadata
  ) values (
    p_tenant_id, 'finalize', -p_actual_tokens, p_request_id, p_tool_name, p_api_key_id, p_meta
  );

  -- ledger: release (credit back remainder)
  if v_release > 0 then
    insert into token_ledger(
      tenant_id, event_type, delta_tokens, request_id, tool_name, api_key_id, metadata
    ) values (
      p_tenant_id, 'release', v_release, p_request_id, p_tool_name, p_api_key_id, p_meta
    );
  end if;

  -- usage event for statements/export
  insert into usage_events(
    tenant_id, request_id, tool_name, api_key_id,
    charged_tokens, piu_count, engines,
    llm_provider, llm_model, llm_prompt_tokens, llm_completion_tokens,
    meta
  ) values (
    p_tenant_id, p_request_id, p_tool_name, p_api_key_id,
    p_actual_tokens, coalesce(p_piu_count, 0), coalesce(p_engines, '[]'::jsonb),
    p_llm_provider, p_llm_model, p_prompt_tokens, p_completion_tokens,
    p_meta
  );

  return jsonb_build_object(
    'ok', true,
    'status', 'finalized',
    'charged_tokens', p_actual_tokens,
    'released_tokens', greatest(v_release, 0)
  );
end;
$$;

-- =========================
-- 3) Release Reservation (if engine fails before finalize)
-- =========================

create or replace function release_tokens(
  p_tenant_id uuid,
  p_api_key_id uuid,
  p_request_id text,
  p_tool_name text,
  p_meta jsonb default '{}'::jsonb
) returns jsonb
language plpgsql
as $$
declare
  v_wallet token_wallets%rowtype;
  v_res token_reservations%rowtype;
begin
  if p_request_id is null or length(trim(p_request_id)) = 0 then
    return jsonb_build_object('ok', false, 'error', 'REQUEST_ID_REQUIRED');
  end if;

  select * into v_res
  from token_reservations
  where tenant_id = p_tenant_id and request_id = p_request_id
  for update;

  if not found then
    return jsonb_build_object('ok', false, 'error', 'NO_RESERVATION');
  end if;

  if v_res.status <> 'reserved' then
    return jsonb_build_object('ok', true, 'status', v_res.status);
  end if;

  select * into v_wallet
  from token_wallets
  where tenant_id = p_tenant_id
  for update;

  update token_wallets
  set reserved_tokens = reserved_tokens - v_res.reserved_tokens,
      updated_at = now()
  where tenant_id = p_tenant_id;

  update token_reservations
  set status = 'released'
  where id = v_res.id;

  insert into token_ledger(
    tenant_id, event_type, delta_tokens, request_id, tool_name, api_key_id, metadata
  ) values (
    p_tenant_id, 'release', v_res.reserved_tokens, p_request_id, p_tool_name, p_api_key_id, p_meta
  );

  return jsonb_build_object('ok', true, 'status', 'released', 'released_tokens', v_res.reserved_tokens);
end;
$$;

-- =========================
-- 4) Grant Tokens (monthly or prepaid top-ups)
-- =========================

create or replace function grant_tokens(
  p_tenant_id uuid,
  p_amount bigint,
  p_event_type text, -- grant_monthly | grant_prepaid | adjust | refund
  p_metadata jsonb default '{}'::jsonb
) returns jsonb
language plpgsql
as $$
begin
  if p_amount is null or p_amount = 0 then
    return jsonb_build_object('ok', false, 'error', 'AMOUNT_REQUIRED');
  end if;

  insert into token_wallets(tenant_id) values (p_tenant_id)
  on conflict (tenant_id) do nothing;

  update token_wallets
  set balance_tokens = balance_tokens + p_amount,
      updated_at = now()
  where tenant_id = p_tenant_id;

  insert into token_ledger(tenant_id, event_type, delta_tokens, metadata)
  values (p_tenant_id, p_event_type, p_amount, p_metadata);

  return jsonb_build_object('ok', true, 'granted_tokens', p_amount, 'event_type', p_event_type);
end;
$$;

-- =========================
-- 5) Monthly Allowance Grant (idempotent per tenant+month)
-- =========================

create or replace function grant_monthly_allowance(
  p_tenant_id uuid,
  p_month date,
  p_granted_tokens bigint,
  p_metadata jsonb default '{}'::jsonb
) returns jsonb
language plpgsql
as $$
declare
  v_exists monthly_allowances%rowtype;
begin
  select * into v_exists
  from monthly_allowances
  where tenant_id = p_tenant_id and month = p_month;

  if found then
    return jsonb_build_object('ok', true, 'status', 'already_granted', 'month', p_month);
  end if;

  insert into monthly_allowances(tenant_id, month, granted_tokens)
  values (p_tenant_id, p_month, p_granted_tokens);

  -- credit wallet + ledger
  perform grant_tokens(p_tenant_id, p_granted_tokens, 'grant_monthly', p_metadata);

  return jsonb_build_object('ok', true, 'status', 'granted', 'month', p_month, 'tokens', p_granted_tokens);
end;
$$;

-- =========================
-- 6) Usage Statement (export-friendly)
-- =========================

create or replace function get_usage_statement(
  p_tenant_id uuid,
  p_from timestamptz,
  p_to timestamptz
) returns setof usage_events
language sql
stable
as $$
  select *
  from usage_events
  where tenant_id = p_tenant_id
    and created_at >= p_from
    and created_at < p_to
  order by created_at asc;
$$;

-- =========================
-- 7) Wallet Snapshot
-- =========================

create or replace function get_wallet_snapshot(p_tenant_id uuid)
returns jsonb
language plpgsql
as $$
declare
  v_wallet token_wallets%rowtype;
begin
  insert into token_wallets(tenant_id) values (p_tenant_id)
  on conflict (tenant_id) do nothing;

  select * into v_wallet
  from token_wallets
  where tenant_id = p_tenant_id;

  return jsonb_build_object(
    'tenant_id', p_tenant_id,
    'balance_tokens', v_wallet.balance_tokens,
    'reserved_tokens', v_wallet.reserved_tokens,
    'available_tokens', (v_wallet.balance_tokens - v_wallet.reserved_tokens),
    'updated_at', v_wallet.updated_at
  );
end;
$$;
