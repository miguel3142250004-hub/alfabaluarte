-- =====================================================================
-- Alfa Baluarte · Script COMPLETO de la base de datos (PostgreSQL 14+)
-- =====================================================================
-- Crea desde cero el esquema "clinica" con todas sus tablas, índices y
-- datos de ejemplo, ya con los ajustes pedidos por la clínica
-- (Psicoterapeuta, servicio opcional en citas, índices de agenda).
--
-- Uso (base de datos nueva y vacía):
--   1. createdb -U postgres alfabaluarte
--   2. psql -U postgres -d alfabaluarte -f database/alfabaluarte_completo.sql
--   (o en pgAdmin: Query Tool sobre la base alfabaluarte -> abrir este
--    archivo -> Ejecutar)
--
-- ¡CUIDADO! La primera línea borra el esquema "clinica" si ya existe.
-- Para actualizar una base que ya tiene datos usa las migraciones
-- 05_migracion_indices_persistencia.sql y 06_ajustes_clinica.sql.
--
-- Usuarios de demostración (contraseña de todos: Clinica2026):
--   mibarra   -> Administración     lquintero -> Recepción
--   avilla, sbarraza, dcuevas, pherrera -> Profesional de salud
-- Cambien estas contraseñas antes de usar el sistema con datos reales.
--
-- Este archivo junta 01_ddl.sql + 02_dml.sql; si se modifican, hay que
-- volver a generarlo.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. Estructura (01_ddl.sql)
-- ---------------------------------------------------------------------
DROP SCHEMA IF EXISTS clinica CASCADE;
CREATE SCHEMA clinica;
SET search_path TO clinica, public;

CREATE SEQUENCE seq_folio_paciente START 1;
CREATE SEQUENCE seq_folio_cita START 1;
CREATE SEQUENCE seq_num_empleado START 1;

CREATE TABLE personal (
    id_personal INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    num_empleado VARCHAR(20) NOT NULL UNIQUE DEFAULT 'EMP-' || LPAD(nextval('seq_num_empleado')::TEXT, 3, '0'),
    nombre VARCHAR(80) NOT NULL,
    primer_apellido VARCHAR(60) NOT NULL,
    segundo_apellido VARCHAR(60),
    puesto VARCHAR(30) NOT NULL CHECK (puesto IN ('Administración', 'Recepción', 'Psicoterapeuta', 'Médico', 'Nutriólogo', 'Fisioterapeuta', 'Enfermería', 'Trabajo social')),
    tipo_vinculacion VARCHAR(25) NOT NULL DEFAULT 'Empleado' CHECK (tipo_vinculacion IN ('Empleado', 'Prestador de servicios', 'Colaborador')),
    cedula_profesional VARCHAR(20),
    especialidad VARCHAR(80),
    estatus BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE UNIQUE INDEX ux_personal_cedula_activa
    ON personal (lower(btrim(cedula_profesional)))
    WHERE estatus
      AND cedula_profesional IS NOT NULL
      AND btrim(cedula_profesional) <> '';

CREATE TABLE usuarios (
    id_usuario INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_personal INT NOT NULL UNIQUE,
    rol VARCHAR(20) NOT NULL CHECK (rol IN ('administracion', 'recepcion', 'profesional')),
    nombre_usuario VARCHAR(50) NOT NULL UNIQUE,
    contrasena_hash VARCHAR(100) NOT NULL,
    estatus BOOLEAN NOT NULL DEFAULT TRUE,
    FOREIGN KEY (id_personal) REFERENCES personal(id_personal) ON DELETE RESTRICT ON UPDATE NO ACTION
);

CREATE TABLE pacientes (
    id_paciente INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    folio VARCHAR(12) NOT NULL UNIQUE DEFAULT 'PAC-' || LPAD(nextval('seq_folio_paciente')::TEXT, 6, '0'),
    nombre VARCHAR(80) NOT NULL,
    primer_apellido VARCHAR(60) NOT NULL,
    segundo_apellido VARCHAR(60) CHECK (segundo_apellido IS NULL OR segundo_apellido <> ''),
    fecha_nacimiento DATE NOT NULL CHECK (fecha_nacimiento <= CURRENT_DATE),
    sexo CHAR(1) CHECK (sexo IN ('F', 'M', 'O')),
    estatus BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE UNIQUE INDEX ux_pacientes_identidad ON pacientes (nombre, primer_apellido, COALESCE(segundo_apellido, ''), fecha_nacimiento);

CREATE TABLE contactos_pacientes (
    id_contacto INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_paciente INT NOT NULL,
    nombre VARCHAR(120) NOT NULL,
    parentesco VARCHAR(40),
    telefono VARCHAR(10) NOT NULL CHECK (telefono ~ '^[0-9]{10}$'),
    es_tutor BOOLEAN NOT NULL DEFAULT FALSE,
    FOREIGN KEY (id_paciente) REFERENCES pacientes(id_paciente) ON DELETE RESTRICT ON UPDATE NO ACTION
);

CREATE TABLE consentimientos_pacientes (
    id_consentimiento INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_paciente INT NOT NULL,
    version_aviso VARCHAR(20) NOT NULL,
    fecha_aceptacion DATE NOT NULL DEFAULT CURRENT_DATE,
    UNIQUE (id_paciente, version_aviso),
    FOREIGN KEY (id_paciente) REFERENCES pacientes(id_paciente) ON DELETE RESTRICT ON UPDATE NO ACTION
);

CREATE TABLE medios_contacto (
    id_medio INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_paciente INT,
    id_personal INT,
    tipo VARCHAR(10) NOT NULL CHECK (tipo IN ('telefono', 'correo')),
    valor VARCHAR(100) NOT NULL,
    es_principal BOOLEAN NOT NULL DEFAULT FALSE,
    estatus BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_registro DATE NOT NULL DEFAULT CURRENT_DATE,
    CHECK (NUM_NONNULLS(id_paciente, id_personal) = 1),
    CHECK (tipo <> 'telefono' OR valor ~ '^[0-9]{10}$'),
    CHECK (tipo <> 'correo' OR valor ~ '^[^@ ]+@[^@ ]+\.[^@ ]+$'),
    CHECK (estatus OR NOT es_principal),
    FOREIGN KEY (id_paciente) REFERENCES pacientes(id_paciente) ON DELETE RESTRICT ON UPDATE NO ACTION,
    FOREIGN KEY (id_personal) REFERENCES personal(id_personal) ON DELETE RESTRICT ON UPDATE NO ACTION
);

CREATE UNIQUE INDEX ux_medios_principal_paciente ON medios_contacto (id_paciente, tipo) WHERE es_principal AND estatus AND id_paciente IS NOT NULL;
CREATE UNIQUE INDEX ux_medios_principal_personal ON medios_contacto (id_personal, tipo) WHERE es_principal AND estatus AND id_personal IS NOT NULL;

CREATE TABLE servicios (
    id_servicio INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL UNIQUE,
    duracion_minutos INT NOT NULL CHECK (duracion_minutos BETWEEN 15 AND 240),
    estatus BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE personal_servicios (
    id_personal_servicio INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_personal INT NOT NULL,
    id_servicio INT NOT NULL,
    UNIQUE (id_personal, id_servicio),
    FOREIGN KEY (id_personal) REFERENCES personal(id_personal) ON DELETE CASCADE ON UPDATE NO ACTION,
    FOREIGN KEY (id_servicio) REFERENCES servicios(id_servicio) ON DELETE CASCADE ON UPDATE NO ACTION
);

CREATE TABLE horarios_personal (
    id_horario INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_personal INT NOT NULL,
    dia_semana INT NOT NULL CHECK (dia_semana BETWEEN 1 AND 7),
    hora_inicio TIME NOT NULL,
    hora_fin TIME NOT NULL,
    estatus BOOLEAN NOT NULL DEFAULT TRUE,
    CHECK (hora_fin > hora_inicio),
    UNIQUE (id_personal, dia_semana, hora_inicio),
    FOREIGN KEY (id_personal) REFERENCES personal(id_personal) ON DELETE CASCADE ON UPDATE NO ACTION
);

CREATE TABLE citas (
    id_cita INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    folio VARCHAR(12) NOT NULL UNIQUE DEFAULT 'CIT-' || LPAD(nextval('seq_folio_cita')::TEXT, 6, '0'),
    id_paciente INT NOT NULL,
    id_personal INT NOT NULL,
    id_servicio INT,
    consultorio VARCHAR(40),
    modalidad VARCHAR(10) NOT NULL DEFAULT 'Presencial' CHECK (modalidad IN ('Presencial', 'En línea')),
    fecha DATE NOT NULL,
    hora_inicio TIME NOT NULL,
    hora_fin TIME NOT NULL,
    estado VARCHAR(15) NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente', 'confirmada', 'completada', 'cancelada', 'no_asistio', 'reprogramada')),
    motivo_cancelacion VARCHAR(200),
    id_cita_origen INT,
    CHECK (hora_fin > hora_inicio),
    CHECK (estado <> 'cancelada' OR motivo_cancelacion IS NOT NULL),
    FOREIGN KEY (id_paciente) REFERENCES pacientes(id_paciente) ON DELETE RESTRICT ON UPDATE NO ACTION,
    FOREIGN KEY (id_personal) REFERENCES personal(id_personal) ON DELETE RESTRICT ON UPDATE NO ACTION,
    FOREIGN KEY (id_servicio) REFERENCES servicios(id_servicio) ON DELETE RESTRICT ON UPDATE NO ACTION,
    FOREIGN KEY (id_cita_origen) REFERENCES citas(id_cita) ON DELETE RESTRICT ON UPDATE NO ACTION
);

CREATE UNIQUE INDEX ux_citas_personal ON citas (id_personal, fecha, hora_inicio) WHERE estado IN ('pendiente', 'confirmada', 'completada', 'reprogramada');
CREATE UNIQUE INDEX ux_citas_paciente ON citas (id_paciente, fecha, hora_inicio) WHERE estado IN ('pendiente', 'confirmada', 'completada', 'reprogramada');

CREATE TABLE antecedentes_pacientes (
    id_antecedente INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_paciente INT NOT NULL,
    tipo VARCHAR(20) NOT NULL,
    descripcion TEXT NOT NULL,
    estatus BOOLEAN NOT NULL DEFAULT TRUE,
    FOREIGN KEY (id_paciente) REFERENCES pacientes(id_paciente) ON DELETE RESTRICT ON UPDATE NO ACTION
);

CREATE TABLE consultas (
    id_consulta INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_cita INT NOT NULL UNIQUE,
    motivo_consulta TEXT NOT NULL,
    diagnostico VARCHAR(300),
    FOREIGN KEY (id_cita) REFERENCES citas(id_cita) ON DELETE RESTRICT ON UPDATE NO ACTION
);

CREATE TABLE notas_clinicas (
    id_nota INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_consulta INT NOT NULL,
    tipo VARCHAR(20) NOT NULL,
    id_personal INT NOT NULL,
    contenido TEXT NOT NULL,
    id_nota_corregida INT,
    estatus BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_hora TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_consulta) REFERENCES consultas(id_consulta) ON DELETE RESTRICT ON UPDATE NO ACTION,
    FOREIGN KEY (id_personal) REFERENCES personal(id_personal) ON DELETE RESTRICT ON UPDATE NO ACTION,
    FOREIGN KEY (id_nota_corregida) REFERENCES notas_clinicas(id_nota) ON DELETE RESTRICT ON UPDATE NO ACTION
);

CREATE TABLE bitacora (
    id_bitacora INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_usuario INT,
    accion VARCHAR(20) NOT NULL,
    tabla VARCHAR(40),
    id_registro INT,
    descripcion VARCHAR(300),
    fecha_hora TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario) ON DELETE SET NULL ON UPDATE NO ACTION
);

CREATE TABLE respaldos (
    id_respaldo INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tipo VARCHAR(12) NOT NULL,
    archivo VARCHAR(500) NOT NULL,
    exitoso BOOLEAN NOT NULL,
    id_usuario INT,
    fecha_hora TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario) ON DELETE SET NULL ON UPDATE NO ACTION
);

-- ---------------------------------------------------------------------
-- 2. Datos de ejemplo (02_dml.sql)
-- ---------------------------------------------------------------------
SET search_path TO clinica, public;

INSERT INTO servicios (nombre, duracion_minutos) VALUES
('Primera consulta de psicología', 60),
('Sesión individual de psicología', 50),
('Terapia de pareja', 60),
('Consulta de medicina general', 30),
('Consulta de nutrición', 45),
('Sesión de fisioterapia', 45),
('Psiquiatría', 50),
('Terapia familiar', 60),
('Evaluación psicométrica', 90),
('Consulta de seguimiento', 30);

INSERT INTO personal (nombre, primer_apellido, segundo_apellido, puesto, tipo_vinculacion, cedula_profesional, especialidad) VALUES
('Marcela', 'Ibarra', 'Soto', 'Administración', 'Empleado', NULL, NULL),
('Laura', 'Quintero', 'Pérez', 'Recepción', 'Empleado', NULL, NULL),
('Andrés', 'Villa', 'Ruiz', 'Psicoterapeuta', 'Empleado', 'CED-100003', 'Psicología clínica'),
('Sofía', 'Barraza', NULL, 'Psicoterapeuta', 'Empleado', 'CED-100004', 'Psicología infantil'),
('Diego', 'Cuevas', 'Lara', 'Psicoterapeuta', 'Prestador de servicios', 'CED-100005', 'Terapia de pareja'),
('Patricia', 'Herrera', 'Mora', 'Médico', 'Empleado', 'CED-100006', 'Medicina general'),
('Ricardo', 'Salas', 'Vega', 'Nutriólogo', 'Colaborador', 'CED-100007', 'Nutrición clínica'),
('Elena', 'Rangel', 'Cruz', 'Trabajo social', 'Empleado', NULL, NULL),
('Mario', 'Gómez', 'Díaz', 'Fisioterapeuta', 'Prestador de servicios', 'CED-100009', 'Rehabilitación'),
('Carla', 'Díaz', 'Núñez', 'Enfermería', 'Empleado', 'CED-100010', 'Enfermería general');

INSERT INTO usuarios (id_personal, rol, nombre_usuario, contrasena_hash) VALUES
(1, 'administracion', 'mibarra', '$2a$10$.4LTRnbKa4VCPz8PUcdpdeLWynkIKovqcS.ih5hcLAYpzdjbGrbPS'),
(2, 'recepcion', 'lquintero', '$2a$10$.4LTRnbKa4VCPz8PUcdpdeLWynkIKovqcS.ih5hcLAYpzdjbGrbPS'),
(3, 'profesional', 'avilla', '$2a$10$.4LTRnbKa4VCPz8PUcdpdeLWynkIKovqcS.ih5hcLAYpzdjbGrbPS'),
(4, 'profesional', 'sbarraza', '$2a$10$.4LTRnbKa4VCPz8PUcdpdeLWynkIKovqcS.ih5hcLAYpzdjbGrbPS'),
(5, 'profesional', 'dcuevas', '$2a$10$.4LTRnbKa4VCPz8PUcdpdeLWynkIKovqcS.ih5hcLAYpzdjbGrbPS'),
(6, 'profesional', 'pherrera', '$2a$10$.4LTRnbKa4VCPz8PUcdpdeLWynkIKovqcS.ih5hcLAYpzdjbGrbPS');

INSERT INTO pacientes (nombre, primer_apellido, segundo_apellido, fecha_nacimiento, sexo) VALUES
('Ana', 'López', 'García', '1990-04-12', 'F'),
('Carlos', 'Ramírez', 'Torres', '1985-09-30', 'M'),
('Valeria', 'Soto', 'Hernández', '1998-01-22', 'F'),
('Miguel', 'Nava', 'Durán', '1976-11-05', 'M'),
('Fernanda', 'Ríos', 'Campos', '2001-07-18', 'F'),
('José', 'Medina', NULL, '1969-03-02', 'M'),
('Lucía', 'Carrillo', 'Vega', '2012-05-14', 'F'),
('Pablo', 'Arriaga', 'León', '2010-10-09', 'M'),
('Roberto', 'Méndez', 'Paz', '1995-02-11', 'M'),
('Diana', 'Ruiz', 'Solís', '1988-12-01', 'F');

INSERT INTO contactos_pacientes (id_paciente, nombre, parentesco, telefono, es_tutor) VALUES
(1, 'Luis García', 'Hermano', '6181110001', FALSE),
(2, 'Rosa Torres', 'Madre', '6181110002', FALSE),
(3, 'Mario Soto', 'Padre', '6181110003', FALSE),
(4, 'Elena Durán', 'Esposa', '6181110004', FALSE),
(5, 'Juan Ríos', 'Padre', '6181110005', FALSE),
(6, 'Carmen Medina', 'Hija', '6181110006', FALSE),
(7, 'Sandra Vega', 'Madre', '6181110007', TRUE),
(8, 'Jorge Arriaga', 'Padre', '6181110008', TRUE),
(9, 'Alma Paz', 'Madre', '6181110009', FALSE),
(10, 'Raúl Solís', 'Hermano', '6181110010', FALSE);

INSERT INTO consentimientos_pacientes (id_paciente, version_aviso, fecha_aceptacion) VALUES
(1, 'v1.0', '2026-10-20'),
(2, 'v1.0', '2026-10-20'),
(3, 'v1.0', '2026-10-21'),
(4, 'v1.0', '2026-10-21'),
(5, 'v1.0', '2026-10-22'),
(6, 'v1.0', '2026-10-22'),
(7, 'v1.0', '2026-10-23'),
(8, 'v1.0', '2026-10-23'),
(9, 'v1.0', '2026-10-24'),
(10, 'v1.0', '2026-10-24');

INSERT INTO medios_contacto (id_paciente, id_personal, tipo, valor, es_principal, estatus, fecha_registro) VALUES
(1, NULL, 'telefono', '6181230001', TRUE, TRUE, '2026-10-20'),
(1, NULL, 'correo', 'ana.lopez@correo.com', TRUE, TRUE, '2026-10-20'),
(2, NULL, 'telefono', '6181230002', TRUE, TRUE, '2026-10-20'),
(3, NULL, 'telefono', '6181230003', FALSE, FALSE, '2026-10-21'),
(3, NULL, 'telefono', '6181230033', TRUE, TRUE, '2026-10-25'),
(4, NULL, 'telefono', '6181230004', TRUE, TRUE, '2026-10-21'),
(5, NULL, 'correo', 'fernanda.rios@correo.com', TRUE, TRUE, '2026-10-22'),
(6, NULL, 'telefono', '6181230006', TRUE, TRUE, '2026-10-22'),
(9, NULL, 'telefono', '6181230009', TRUE, TRUE, '2026-10-24'),
(10, NULL, 'correo', 'diana.ruiz@correo.com', TRUE, TRUE, '2026-10-24'),
(NULL, 1, 'telefono', '6181240001', TRUE, TRUE, '2026-10-01'),
(NULL, 3, 'correo', 'andres.villa@alfabaluarte.com', TRUE, TRUE, '2026-10-01');

INSERT INTO personal_servicios (id_personal, id_servicio) VALUES
(3, 1), (3, 2), (3, 3), (3, 9), (4, 1), (4, 2), (4, 8), (5, 3), (5, 8), (6, 4), (6, 10), (7, 5), (9, 6);

INSERT INTO horarios_personal (id_personal, dia_semana, hora_inicio, hora_fin) VALUES
(3, 1, '09:00', '14:00'),
(3, 2, '09:00', '14:00'),
(3, 3, '09:00', '14:00'),
(4, 1, '09:00', '13:00'),
(4, 4, '09:00', '13:00'),
(5, 5, '16:00', '19:00'),
(6, 1, '10:00', '15:00'),
(6, 3, '10:00', '15:00'),
(7, 2, '10:00', '14:00'),
(9, 4, '15:00', '19:00');

INSERT INTO citas (id_paciente, id_personal, id_servicio, consultorio, modalidad, fecha, hora_inicio, hora_fin, estado, motivo_cancelacion, id_cita_origen) VALUES
(1, 3, 1, 'Consultorio 1', 'Presencial', '2026-10-26', '09:00', '10:00', 'completada', NULL, NULL),
(2, 3, 2, 'Consultorio 1', 'Presencial', '2026-10-26', '10:00', '10:50', 'completada', NULL, NULL),
(3, 4, 1, 'Consultorio 2', 'Presencial', '2026-10-27', '09:00', '10:00', 'completada', NULL, NULL),
(4, 6, 4, 'Consultorio 3', 'Presencial', '2026-10-27', '11:00', '11:30', 'completada', NULL, NULL),
(5, 7, 5, 'Consultorio 3', 'Presencial', '2026-10-28', '10:00', '10:45', 'completada', NULL, NULL),
(6, 9, 6, 'Sala de terapia', 'Presencial', '2026-10-28', '16:00', '16:45', 'completada', NULL, NULL),
(7, 4, 2, 'Consultorio 2', 'Presencial', '2026-10-29', '12:00', '12:50', 'completada', NULL, NULL),
(9, 5, 3, 'Consultorio 1', 'En línea', '2026-10-29', '17:00', '18:00', 'completada', NULL, NULL),
(10, 6, 10, 'Consultorio 3', 'Presencial', '2026-10-30', '10:00', '10:30', 'completada', NULL, NULL),
(1, 3, 2, 'Consultorio 1', 'Presencial', '2026-10-30', '09:00', '09:50', 'completada', NULL, NULL),
(2, 3, 2, 'Consultorio 1', 'Presencial', '2026-11-03', '10:00', '10:50', 'no_asistio', NULL, NULL),
(8, 5, 8, 'Consultorio 1', 'Presencial', '2026-11-06', '17:00', '18:00', 'reprogramada', NULL, NULL),
(8, 5, 8, 'Consultorio 1', 'Presencial', '2026-11-13', '17:00', '18:00', 'pendiente', NULL, 12),
(3, 4, 2, 'Consultorio 2', 'Presencial', '2026-11-09', '12:00', '12:50', 'cancelada', 'La paciente avisó que no podrá asistir', NULL),
(4, 6, 4, 'Consultorio 3', 'Presencial', '2026-11-10', '11:00', '11:30', 'confirmada', NULL, NULL),
(5, 7, 5, 'Consultorio 3', 'Presencial', '2026-11-11', '10:00', '10:45', 'confirmada', NULL, NULL);

INSERT INTO antecedentes_pacientes (id_paciente, tipo, descripcion) VALUES
(1, 'Personal', 'Ansiedad diagnosticada en 2022'),
(2, 'Familiar', 'Padre con hipertensión'),
(3, 'Alergia', 'Alergia a la penicilina'),
(4, 'Personal', 'Diabetes tipo 2'),
(5, 'Familiar', 'Madre con depresión'),
(6, 'Quirúrgico', 'Cirugía de rodilla en 2019'),
(7, 'Personal', 'Dificultades de aprendizaje'),
(8, 'Alergia', 'Alergia al polen'),
(9, 'Personal', 'Insomnio ocasional'),
(10, 'Familiar', 'Abuela con Alzheimer');

INSERT INTO consultas (id_cita, motivo_consulta, diagnostico) VALUES
(1, 'Primera valoración por ansiedad', 'Trastorno de ansiedad leve'),
(2, 'Estrés laboral crónico', 'Reacción a estrés agudo'),
(3, 'Problemas de conducta en la escuela', 'En observación'),
(4, 'Control de glucosa', 'Diabetes controlada'),
(5, 'Plan de alimentación', 'Sobrepeso grado 1'),
(6, 'Dolor de rodilla posterior a cirugía', 'Rehabilitación en proceso'),
(7, 'Seguimiento escolar', 'Mejoría en atención'),
(8, 'Conflictos de comunicación en pareja', 'Terapia de pareja en curso'),
(9, 'Chequeo general', 'Sin hallazgos relevantes'),
(10, 'Seguimiento de ansiedad', 'Mejoría parcial');

INSERT INTO notas_clinicas (id_consulta, tipo, id_personal, contenido, id_nota_corregida, estatus) VALUES
(1, 'Evolución', 3, 'La paciente refiere nerviosismo frecuente. Se inicia plan de sesiones semanales.', NULL, TRUE),
(2, 'Evolución', 3, 'Paciente con estrés por carga de trabajo. Se enseñan técnicas de respiración.', NULL, TRUE),
(3, 'Evolución', 4, 'Se realiza observación de conducta. Se cita a los padres.', NULL, TRUE),
(4, 'Evolución', 6, 'Glucosa en ayunas de 118 mg/dl. Continúa con su tratamiento.', NULL, TRUE),
(5, 'Evolución', 7, 'Se entrega plan alimenticio de 1800 calorías.', NULL, TRUE),
(6, 'Evolución', 9, 'Se realizan ejercicios de movilidad. Dolor leve al flexionar.', NULL, TRUE),
(7, 'Evolución', 4, 'La menor mejora su atención en clase según la maestra.', NULL, TRUE),
(8, 'Evolución', 5, 'Se trabaja la comunicación asertiva con ambos.', NULL, TRUE),
(9, 'Evolución', 6, 'Signos vitales normales.', NULL, TRUE),
(10, 'Evolución', 3, 'Menos episodios de ansiedad esta semana.', NULL, TRUE),
(1, 'Corrección', 3, 'Se corrige: la paciente refiere nerviosismo desde hace seis meses, no tres.', 1, TRUE);

INSERT INTO bitacora (id_usuario, accion, tabla, id_registro, descripcion) VALUES
(1, 'INSERTAR', 'personal', 3, 'Alta de personal'),
(1, 'INSERTAR', 'usuarios', 3, 'Alta de usuario profesional'),
(2, 'INSERTAR', 'pacientes', 1, 'Alta de paciente'),
(2, 'INSERTAR', 'pacientes', 2, 'Alta de paciente'),
(2, 'INSERTAR', 'citas', 1, 'Cita agendada'),
(2, 'INSERTAR', 'citas', 2, 'Cita agendada'),
(3, 'INSERTAR', 'consultas', 1, 'Consulta registrada'),
(3, 'INSERTAR', 'notas_clinicas', 1, 'Nota clínica registrada'),
(2, 'ACTUALIZAR', 'citas', 14, 'Cita cancelada'),
(1, 'LOGIN', NULL, NULL, 'Inicio de sesión');

INSERT INTO respaldos (tipo, archivo, exitoso, id_usuario) VALUES
('completo', 'respaldos/alfabaluarte_2026-10-26.backup', TRUE, 1),
('completo', 'respaldos/alfabaluarte_2026-10-27.backup', TRUE, 1),
('completo', 'respaldos/alfabaluarte_2026-10-28.backup', TRUE, 1),
('completo', 'respaldos/alfabaluarte_2026-10-29.backup', FALSE, 1),
('completo', 'respaldos/alfabaluarte_2026-10-30.backup', TRUE, 1);

-- ---------------------------------------------------------------------
-- 3. Contraseña de demostración para todos los usuarios: Clinica2026
--    (hash bcrypt; la aplicación compara con bcrypt.checkpw)
-- ---------------------------------------------------------------------
UPDATE clinica.usuarios
   SET contrasena_hash = '$2b$10$T828Gu5OGM8B28vrqdkLFucFPk7a9V1avCZCh9N7JBQ5f1n3hdkaG';
