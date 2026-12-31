create table if not exists public.incidents (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    target text not null,
    latency_ms double precision not null,
    error_rate double precision not null default 0,
    z_score double precision not null default 0,
    analysis text not null,
    recovery_status text not null
);

alter table public.incidents enable row level security;
