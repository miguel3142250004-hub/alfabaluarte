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
    puesto VARCHAR(30) NOT NULL CHECK (puesto IN ('Administración', 'Recepción', 'Terapeuta', 'Médico', 'Nutriólogo', 'Fisioterapeuta', 'Enfermería', 'Trabajo social')),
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
    id_servicio INT NOT NULL,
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
