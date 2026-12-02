-- Cuentas de Willo. Una fila por persona: todo lo suyo va en `datos` y se borra con su cuenta.

-- 1. Toda tabla nueva de `public` nace con RLS (función de la documentación de Supabase).
create or replace function public.rls_auto_enable()
returns event_trigger
language plpgsql
security definer
set search_path = pg_catalog
as $$
declare
  cmd record;
begin
  for cmd in
    select * from pg_event_trigger_ddl_commands()
    where command_tag in ('CREATE TABLE', 'CREATE TABLE AS', 'SELECT INTO')
      and object_type in ('table', 'partitioned table')
  loop
    if cmd.schema_name = 'public' then
      execute format('alter table if exists %s enable row level security', cmd.object_identity);
    end if;
  end loop;
end;
$$;
revoke execute on function public.rls_auto_enable() from public, anon, authenticated;

drop event trigger if exists ensure_rls;
create event trigger ensure_rls on ddl_command_end
  when tag in ('CREATE TABLE', 'CREATE TABLE AS', 'SELECT INTO')
  execute function public.rls_auto_enable();

-- 2. Los datos de cada persona.
create table public.personas (
  id uuid primary key references auth.users (id) on delete cascade,
  datos jsonb not null,
  version integer not null default 1,  -- dos móviles a la vez: no se pisa lo que guardó el otro
  actualizado timestamptz not null default now()
);

-- Sin políticas y sin permisos para el navegador: solo entra el backend de Willo.
alter table public.personas enable row level security;
revoke all on table public.personas from anon, authenticated;
grant select, insert, update, delete on table public.personas to service_role;
