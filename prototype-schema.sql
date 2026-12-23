-- Proposed migration only; not executed.
create table public.speech_profiles (id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users(id) on delete cascade, label text not null check(char_length(label) between 1 and 40), revision bigint not null default 0, snapshot jsonb not null default '{}'::jsonb);
alter table public.speech_profiles enable row level security;
create policy owner_select on public.speech_profiles for select to authenticated using (owner_id=auth.uid());
create policy owner_insert on public.speech_profiles for insert to authenticated with check (owner_id=auth.uid());
create policy owner_update on public.speech_profiles for update to authenticated using (owner_id=auth.uid()) with check (owner_id=auth.uid());
create policy owner_delete on public.speech_profiles for delete to authenticated using (owner_id=auth.uid());
-- Before activation: validate snapshot schema server-side, use atomic revision compare-and-swap, test RLS with two accounts, restrict grants, establish consent/deletion/retention. Never store audio.
