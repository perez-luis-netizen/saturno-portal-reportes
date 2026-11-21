-- BD auxiliar del Portal de Reportes grAIn (D2: Supabase propio, distinto del de grAIn).
-- Todo vive en el esquema `portal`, que PostgREST no expone; el portal accede solo desde el
-- servidor. RLS activado sin políticas: ningún rol anónimo/autenticado de Supabase puede leer.

create schema if not exists portal;

-- Impide UPDATE/DELETE/TRUNCATE en tablas de solo agregar.
create or replace function portal.prohibir_cambios() returns trigger
language plpgsql as $$
begin
  raise exception 'La tabla portal.% es de solo agregar: no se permite %.', tg_table_name, lower(tg_op)
    using errcode = 'insufficient_privilege';
end $$;

-- ---------------------------------------------------------------------------------------
-- Motivos de rechazo (R03). SOLO AGREGAR: un motivo por UP (o por ticket) y ciclo; nunca se
-- sobrescribe ni se borra. Equivale a `legacy/datos/motivos_rechazo.json`.
create table portal.motivos_rechazo (
  id          bigint generated always as identity primary key,
  ciclo       text not null,
  up_code     text,
  ticket_sap  text,
  motivo      text not null check (length(btrim(motivo)) > 0),
  creado_por  text not null,
  creado_at   timestamptz not null default now(),
  origen      text not null default 'portal',
  constraint motivo_por_up_o_ticket check ((up_code is null) <> (ticket_sap is null))
);
create unique index motivos_rechazo_up on portal.motivos_rechazo (ciclo, up_code) where up_code is not null;
create unique index motivos_rechazo_ticket on portal.motivos_rechazo (ciclo, ticket_sap) where ticket_sap is not null;
create trigger motivos_rechazo_solo_agregar before update or delete on portal.motivos_rechazo
  for each row execute function portal.prohibir_cambios();
create trigger motivos_rechazo_sin_truncate before truncate on portal.motivos_rechazo
  for each statement execute function portal.prohibir_cambios();

-- ---------------------------------------------------------------------------------------
-- Notas por UP (R02). Historial de solo agregar: vale la última; nota vacía = sin nota.
create table portal.notas_up (
  id          bigint generated always as identity primary key,
  ciclo       text not null,
  up_code     text not null,
  nota        text not null default '',
  creado_por  text not null,
  creado_at   timestamptz not null default now()
);
create index notas_up_vigente on portal.notas_up (ciclo, up_code, id desc);
create trigger notas_up_solo_agregar before update or delete on portal.notas_up
  for each row execute function portal.prohibir_cambios();
create view portal.notas_up_vigentes as
  select distinct on (ciclo, up_code) ciclo, up_code, nota, creado_por, creado_at
  from portal.notas_up order by ciclo, up_code, id desc;

-- ---------------------------------------------------------------------------------------
-- Parámetros de los reportes (precio, umbrales, menciones, motivo por defecto…).
-- Historial de solo agregar: vale el último valor de cada clave.
create table portal.parametros (
  id          bigint generated always as identity primary key,
  clave       text not null,
  valor       jsonb not null,
  creado_por  text not null,
  creado_at   timestamptz not null default now()
);
create trigger parametros_solo_agregar before update or delete on portal.parametros
  for each row execute function portal.prohibir_cambios();
create view portal.parametros_vigentes as
  select distinct on (clave) clave, valor, creado_por, creado_at
  from portal.parametros order by clave, id desc;

-- ---------------------------------------------------------------------------------------
-- Snapshots diarios de la API (R04: comparativo lote a lote). Uno por día, ciclo y recurso.
create table portal.snapshots (
  fecha         date not null,
  ciclo         text not null,
  recurso       text not null,           -- p. ej. 'fn_cosecha_por_lote_interna'
  datos         jsonb not null,
  capturado_at  timestamptz not null default now(),
  primary key (fecha, ciclo, recurso)
);

-- Reportes generados (precálculo del "Reporte del día" y generaciones a pedido).
create table portal.reportes_generados (
  id                  bigint generated always as identity primary key,
  fecha               date not null,
  reporte             text not null,     -- 'R01', 'R02', 'R02-agricola', 'R03', 'R05', 'R06'
  parametros          jsonb not null default '{}'::jsonb,
  texto               text not null,
  png                 bytea,
  saturno_updated_at  timestamptz,       -- última sincronización de Saturno vista al generar
  generado_por        text not null,     -- correo o 'cron'
  generado_at         timestamptz not null default now()
);
create index reportes_generados_fecha on portal.reportes_generados (fecha desc, reporte);

-- ---------------------------------------------------------------------------------------
-- Usuarios autorizados (lista blanca) y log de auditoría (solo agregar).
create table portal.usuarios (
  email      text primary key check (email = lower(email)),
  nombre     text,
  activo     boolean not null default true,
  creado_at  timestamptz not null default now()
);

create table portal.log_auditoria (
  id       bigint generated always as identity primary key,
  at       timestamptz not null default now(),
  usuario  text not null,
  accion   text not null,              -- 'generar_reporte', 'agregar_motivo', 'chat', …
  detalle  jsonb not null default '{}'::jsonb
);
create trigger log_auditoria_solo_agregar before update or delete on portal.log_auditoria
  for each row execute function portal.prohibir_cambios();

-- ---------------------------------------------------------------------------------------
-- Seguridad: RLS sin políticas y sin acceso para los roles públicos de Supabase.
alter table portal.motivos_rechazo    enable row level security;
alter table portal.notas_up           enable row level security;
alter table portal.parametros         enable row level security;
alter table portal.snapshots          enable row level security;
alter table portal.reportes_generados enable row level security;
alter table portal.usuarios           enable row level security;
alter table portal.log_auditoria      enable row level security;

do $$
declare r text;
begin
  foreach r in array array['anon', 'authenticated'] loop
    if exists (select 1 from pg_roles where rolname = r) then
      execute format('revoke all on schema portal from %I', r);
      execute format('revoke all on all tables in schema portal from %I', r);
    end if;
  end loop;
end $$;
