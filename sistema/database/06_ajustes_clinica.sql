-- 06_ajustes_clinica.sql
-- Cambios pedidos por la clínica en la reunión del 3 de diciembre de 2026.
-- Se corre UNA vez sobre una base que ya tiene 01_ddl.sql y 02_dml.sql:
--   psql -U postgres -d <tu_base> -f 06_ajustes_clinica.sql
-- (Una base creada desde cero con el 01_ddl.sql actualizado ya trae estos
-- cambios; correr este archivo ahí no hace daño.)

BEGIN;

SET search_path TO clinica;

-- 1. El puesto "Terapeuta" ahora se llama "Psicoterapeuta".
ALTER TABLE personal DROP CONSTRAINT IF EXISTS personal_puesto_check;
UPDATE personal SET puesto = 'Psicoterapeuta' WHERE puesto = 'Terapeuta';
ALTER TABLE personal ADD CONSTRAINT personal_puesto_check CHECK (
    puesto IN ('Administración', 'Recepción', 'Psicoterapeuta', 'Médico',
               'Nutriólogo', 'Fisioterapeuta', 'Enfermería', 'Trabajo social')
);

-- 2. El servicio de una cita ahora es opcional.
ALTER TABLE citas ALTER COLUMN id_servicio DROP NOT NULL;

COMMIT;
