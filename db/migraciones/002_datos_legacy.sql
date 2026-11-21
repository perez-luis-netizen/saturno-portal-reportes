-- Migra legacy/datos/motivos_rechazo.json y notas_up.json (estado al 16/11/2026).
-- Generado desde los JSON; ver tests/test_almacen.py, que verifica que coinciden.
insert into portal.motivos_rechazo (ciclo, up_code, motivo, creado_por, origen) values
  ('742cb71b', 'G20', 'Aflatoxina', 'migración legacy', 'legacy 16/11/2026'),
  ('742cb71b', 'G01', 'Aflatoxina', 'migración legacy', 'legacy 16/11/2026'),
  ('742cb71b', 'G05', 'Aflatoxina', 'migración legacy', 'legacy 16/11/2026'),
  ('742cb71b', 'G07', 'Aflatoxina', 'migración legacy', 'legacy 16/11/2026'),
  ('742cb71b', 'G22', 'Aflatoxina', 'migración legacy', 'legacy 16/11/2026'),
  ('742cb71b', 'G14', 'Granos dañados totales', 'migración legacy', 'legacy 16/11/2026'),
  ('742cb71b', 'G15', 'Granos dañados totales', 'migración legacy', 'legacy 16/11/2026'),
  ('742cb71b', 'P02', 'Aflatoxina', 'migración legacy', 'legacy 16/11/2026'),
  ('742cb71b', 'B01', 'Aflatoxina', 'migración legacy', 'legacy 16/11/2026'),
  ('742cb71b', 'Y03', 'Aflatoxina', 'migración legacy', 'legacy 16/11/2026');
-- por_ticket: vacío; por_defecto: null; notas_up.json: vacío → nada que migrar.
