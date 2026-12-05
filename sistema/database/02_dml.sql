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
