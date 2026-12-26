create extension if not exists pgcrypto;
create extension if not exists pg_trgm;

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('user-documents', 'user-documents', false, 10485760, array['application/pdf','image/jpeg','image/png'])
on conflict (id) do nothing;

create table if not exists public.portal_sources (
  portal_id text primary key,
  category text not null check (category in ('students','farmers','housing','jobs')),
  government_level text not null default '', state text not null default '',
  portal_name text not null, official_url text not null,
  main_use text not null default '', jansathi_use text not null default '',
  portal_role text not null default '', notes text not null default '',
  source_verification_status text not null default 'unverified' check (source_verification_status in ('verified','unverified','outdated','unavailable','discontinued')),
  last_verified_at timestamptz, published boolean not null default true,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);

create table if not exists public.schemes (
  scheme_id text primary key, scheme_name text not null,
  category text not null check (category in ('students','farmers','housing','jobs')),
  government_level text not null, state text not null default '', district text not null default '', department_name text not null default '',
  scheme_description text not null default '', benefits text not null default '', target_beneficiaries text not null default '',
  eligibility_summary text not null default '', age_min numeric, age_max numeric, income_min numeric, income_max numeric,
  occupation text not null default '', education_level text not null default '', land_requirement text not null default '',
  rural_or_urban text not null default '', official_url text not null default '', source_url text not null default '', source_name text not null default '',
  application_url text not null default '', application_method text not null default '', scheme_status text not null default 'unknown',
  effective_from date, effective_to date, last_verified_at timestamptz, language text not null default 'en',
  search_tags text not null default '', source_verification_status text not null default 'unverified' check (source_verification_status in ('verified','unverified','outdated','unavailable','discontinued')),
  published boolean not null default false,
  search_document tsvector generated always as (to_tsvector('simple', coalesce(scheme_name,'') || ' ' || coalesce(scheme_description,'') || ' ' || coalesce(benefits,'') || ' ' || coalesce(target_beneficiaries,'') || ' ' || coalesce(search_tags,''))) stored,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create index if not exists schemes_search_idx on public.schemes using gin(search_document);
create index if not exists schemes_category_state_idx on public.schemes(category,state,district);
create index if not exists schemes_name_trgm_idx on public.schemes using gin(scheme_name gin_trgm_ops);

create or replace function public.search_schemes(search_query text)
returns setof public.schemes
language sql stable security invoker set search_path=public
as $$
  select s.* from public.schemes s
  where s.published and s.source_verification_status='verified'
    and s.search_document @@ websearch_to_tsquery('simple', coalesce(search_query,''))
  order by ts_rank(s.search_document, websearch_to_tsquery('simple', coalesce(search_query,''))) desc
  limit 100
$$;
grant execute on function public.search_schemes(text) to anon, authenticated;

create table if not exists public.eligibility_rules (
  rule_id text primary key, scheme_id text not null references public.schemes(scheme_id) on delete cascade,
  field_name text not null, operator text not null check (operator in ('equals','not_equals','greater_than','greater_than_or_equal','less_than','less_than_or_equal','between','in','contains','boolean')),
  expected_value text not null, unit text not null default '', is_required boolean not null default true,
  rule_description text not null default '', source_url text not null default '', effective_from date, effective_to date,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create index if not exists eligibility_rules_scheme_idx on public.eligibility_rules(scheme_id);

create table if not exists public.scheme_documents (
  document_id text primary key, scheme_id text not null references public.schemes(scheme_id) on delete cascade,
  document_name text not null, is_mandatory boolean not null default false, document_description text not null default '',
  accepted_format text not null default '', official_reference_url text not null default '', created_at timestamptz not null default now()
);
create table if not exists public.application_steps (
  step_id text primary key, scheme_id text not null references public.schemes(scheme_id) on delete cascade,
  step_number integer not null, step_title text not null, instructions text not null,
  official_portal_url text not null default '', action_type text not null default 'information',
  requires_user_confirmation boolean not null default false, created_at timestamptz not null default now(), unique(scheme_id,step_number)
);
create table if not exists public.job_opportunities (
  opportunity_id text primary key, title text not null, organization text not null, category text not null default 'jobs',
  opportunity_type text not null default '', location text not null default '', qualification text not null default '',
  required_skills text not null default '', application_start date, application_deadline date,
  official_url text not null, source_url text not null, last_verified_at timestamptz,
  status text not null default 'unverified', published boolean not null default false, created_at timestamptz not null default now()
);
create table if not exists public.locations (
  state text not null, district text not null, optional_region_type text not null default '', status text not null default 'active',
  source_url text not null default '', last_verified_at timestamptz,
  primary key(state,district)
);
create table if not exists public.data_import_logs (
  id uuid primary key default gen_random_uuid(), source_file text not null, imported_at timestamptz not null default now(),
  dry_run boolean not null default false, records_seen integer not null default 0, records_imported integer not null default 0,
  error_count integer not null default 0, report jsonb not null default '{}'::jsonb
);

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade, preferred_name text, preferred_language text not null default 'en',
  state text, district text, age_range text, occupation text, education_level text, income_range text,
  category_details jsonb not null default '{}'::jsonb, created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create table if not exists public.saved_searches (
  id uuid primary key default gen_random_uuid(), user_id uuid not null references auth.users(id) on delete cascade,
  name text not null, query jsonb not null default '{}'::jsonb, created_at timestamptz not null default now()
);
create table if not exists public.saved_schemes (
  id uuid primary key default gen_random_uuid(), user_id uuid not null references auth.users(id) on delete cascade,
  scheme_id text not null references public.schemes(scheme_id) on delete cascade, created_at timestamptz not null default now(), unique(user_id,scheme_id)
);
create table if not exists public.applications (
  id uuid primary key default gen_random_uuid(), user_id uuid not null references auth.users(id) on delete cascade,
  scheme_id text not null references public.schemes(scheme_id), application_reference text,
  application_status text not null default 'draft', submission_status text not null default 'draft',
  prepared_fields jsonb not null default '{}'::jsonb, next_action text, created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create table if not exists public.application_tasks (
  id uuid primary key default gen_random_uuid(), user_id uuid not null references auth.users(id) on delete cascade,
  application_id uuid references public.applications(id) on delete cascade, title text not null, description text not null default '',
  due_at timestamptz, status text not null default 'pending' check (status in ('pending','completed','cancelled')),
  created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create table if not exists public.user_documents (
  id uuid primary key default gen_random_uuid(), user_id uuid not null references auth.users(id) on delete cascade,
  scheme_id text references public.schemes(scheme_id), application_id uuid references public.applications(id) on delete set null,
  document_name text not null, content_type text not null, storage_path text not null, byte_size bigint not null check(byte_size >= 0),
  analysis_metadata jsonb not null default '{}'::jsonb, created_at timestamptz not null default now()
);
create table if not exists public.notifications (
  id uuid primary key default gen_random_uuid(), user_id uuid not null references auth.users(id) on delete cascade,
  task_id uuid references public.application_tasks(id) on delete set null, title text not null, message text not null,
  due_at timestamptz, status text not null default 'pending' check (status in ('scheduled','pending','delivered','failed','read')),
  delivery_channel text not null default 'in_app', delivered_at timestamptz, created_at timestamptz not null default now()
);
create table if not exists public.workflow_runs (
  id uuid primary key default gen_random_uuid(), user_id uuid references auth.users(id) on delete cascade,
  objective text not null, category text, status text not null default 'active', current_step text,
  state jsonb not null default '{}'::jsonb, pending_user_actions jsonb not null default '[]'::jsonb,
  last_activity_at timestamptz not null default now(), created_at timestamptz not null default now()
);
create table if not exists public.workflow_steps (
  id uuid primary key default gen_random_uuid(), workflow_id uuid not null references public.workflow_runs(id) on delete cascade,
  step_number integer not null, agent_name text not null, status text not null, result_summary text not null default '', started_at timestamptz, completed_at timestamptz
);
create table if not exists public.agent_logs (
  id uuid primary key default gen_random_uuid(), workflow_id uuid references public.workflow_runs(id) on delete cascade,
  user_id uuid references auth.users(id) on delete cascade, agent_name text not null, event_type text not null,
  metadata jsonb not null default '{}'::jsonb, created_at timestamptz not null default now()
);

create index if not exists saved_searches_user_idx on public.saved_searches(user_id);
create index if not exists saved_schemes_user_idx on public.saved_schemes(user_id);
create index if not exists applications_user_idx on public.applications(user_id,updated_at desc);
create index if not exists application_tasks_user_due_idx on public.application_tasks(user_id,due_at);
create index if not exists notifications_user_due_idx on public.notifications(user_id,due_at);
create index if not exists workflow_runs_user_activity_idx on public.workflow_runs(user_id,last_activity_at desc);

create or replace function public.set_updated_at()
returns trigger language plpgsql as $$ begin new.updated_at=now(); return new; end $$;
do $$ declare t text; begin
  foreach t in array array['portal_sources','schemes','eligibility_rules','profiles','applications','application_tasks'] loop
    execute format('drop trigger if exists set_updated_at on public.%I',t);
    execute format('create trigger set_updated_at before update on public.%I for each row execute function public.set_updated_at()',t);
  end loop;
end $$;

do $$ declare t text; begin
  foreach t in array array['portal_sources','schemes','eligibility_rules','scheme_documents','application_steps','job_opportunities','locations','data_import_logs','profiles','saved_searches','saved_schemes','applications','application_tasks','user_documents','notifications','workflow_runs','workflow_steps','agent_logs'] loop
    execute format('alter table public.%I enable row level security', t);
  end loop;
end $$;

create policy "public can read published portal sources" on public.portal_sources for select to anon, authenticated using (published);
create policy "public can read published schemes" on public.schemes for select to anon, authenticated using (published and source_verification_status = 'verified');
create policy "public can read rules for published schemes" on public.eligibility_rules for select to anon, authenticated using (exists(select 1 from public.schemes s where s.scheme_id=eligibility_rules.scheme_id and s.published and s.source_verification_status='verified'));
create policy "public can read documents for published schemes" on public.scheme_documents for select to anon, authenticated using (exists(select 1 from public.schemes s where s.scheme_id=scheme_documents.scheme_id and s.published and s.source_verification_status='verified'));
create policy "public can read steps for published schemes" on public.application_steps for select to anon, authenticated using (exists(select 1 from public.schemes s where s.scheme_id=application_steps.scheme_id and s.published and s.source_verification_status='verified'));
create policy "public can read published jobs" on public.job_opportunities for select to anon, authenticated using (published and status='verified');
create policy "public can read locations" on public.locations for select to anon, authenticated using (status='active');

create policy "profile owner access" on public.profiles for all to authenticated using (id=auth.uid()) with check (id=auth.uid());
create policy "saved searches owner access" on public.saved_searches for all to authenticated using (user_id=auth.uid()) with check (user_id=auth.uid());
create policy "saved schemes owner access" on public.saved_schemes for all to authenticated using (user_id=auth.uid()) with check (user_id=auth.uid());
create policy "applications owner access" on public.applications for all to authenticated using (user_id=auth.uid()) with check (user_id=auth.uid());
create policy "tasks owner access" on public.application_tasks for all to authenticated using (user_id=auth.uid()) with check (user_id=auth.uid());
create policy "documents owner access" on public.user_documents for all to authenticated using (user_id=auth.uid()) with check (user_id=auth.uid());
create policy "notifications owner access" on public.notifications for all to authenticated using (user_id=auth.uid()) with check (user_id=auth.uid());
create policy "workflow owner access" on public.workflow_runs for all to authenticated using (user_id=auth.uid()) with check (user_id=auth.uid());
create policy "workflow steps owner access" on public.workflow_steps for all to authenticated using (exists(select 1 from public.workflow_runs w where w.id=workflow_steps.workflow_id and w.user_id=auth.uid())) with check (exists(select 1 from public.workflow_runs w where w.id=workflow_steps.workflow_id and w.user_id=auth.uid()));
create policy "agent logs owner read" on public.agent_logs for select to authenticated using (user_id=auth.uid());
create policy "agent logs owner insert" on public.agent_logs for insert to authenticated with check (user_id=auth.uid());

create policy "user document owner can upload" on storage.objects for insert to authenticated
  with check (bucket_id='user-documents' and (storage.foldername(name))[1]=auth.uid()::text);
create policy "user document owner can read" on storage.objects for select to authenticated
  using (bucket_id='user-documents' and (storage.foldername(name))[1]=auth.uid()::text);
create policy "user document owner can delete" on storage.objects for delete to authenticated
  using (bucket_id='user-documents' and (storage.foldername(name))[1]=auth.uid()::text);

revoke all on public.data_import_logs from anon, authenticated;
grant select on public.portal_sources, public.schemes, public.eligibility_rules, public.scheme_documents, public.application_steps, public.job_opportunities, public.locations to anon, authenticated;
grant select, insert, update, delete on public.profiles, public.saved_searches, public.saved_schemes, public.applications, public.application_tasks, public.user_documents, public.notifications, public.workflow_runs, public.workflow_steps to authenticated;
grant select, insert on public.agent_logs to authenticated;
