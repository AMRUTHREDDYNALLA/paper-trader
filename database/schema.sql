-- Future multi-user database sketch. Do not run until a hosted Supabase project is created.
-- A production implementation must use authenticated user IDs and row-level security.
create table if not exists public.paper_profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  starting_balance numeric(18,2) not null default 1000000 check (starting_balance >= 0),
  cash_balance numeric(18,2) not null default 1000000 check (cash_balance >= 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create table if not exists public.paper_trades (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  symbol text not null,
  side text not null check (side in ('BUY','SELL')),
  quantity integer not null check (quantity > 0),
  execution_price numeric(18,4) not null check (execution_price > 0),
  simulated_at timestamptz not null,
  recorded_at timestamptz not null default now()
);
alter table public.paper_profiles enable row level security;
alter table public.paper_trades enable row level security;
create policy "Users read own profile" on public.paper_profiles for select to authenticated using (auth.uid() = user_id);
create policy "Users insert own profile" on public.paper_profiles for insert to authenticated with check (auth.uid() = user_id);
create policy "Users update own profile" on public.paper_profiles for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "Users read own trades" on public.paper_trades for select to authenticated using (auth.uid() = user_id);
create policy "Users insert own trades" on public.paper_trades for insert to authenticated with check (auth.uid() = user_id);
