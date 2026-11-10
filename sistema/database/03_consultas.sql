SET search_path TO clinica, public;

SELECT c.folio AS folio_cita, p.nombre || ' ' || p.primer_apellido AS paciente, doc.nombre || ' ' || doc.primer_apellido AS profesional, s.nombre AS servicio, c.fecha, c.hora_inicio, c.estado
FROM citas c
JOIN pacientes p ON c.id_paciente = p.id_paciente
JOIN personal doc ON c.id_personal = doc.id_personal
JOIN servicios s ON c.id_servicio = s.id_servicio
ORDER BY c.fecha, c.hora_inicio;

SELECT doc.nombre || ' ' || doc.primer_apellido AS profesional, COUNT(c.id_cita) AS total_citas
FROM personal doc
JOIN citas c ON doc.id_personal = c.id_personal
GROUP BY doc.id_personal, doc.nombre, doc.primer_apellido
HAVING COUNT(c.id_cita) >= 2
ORDER BY total_citas DESC;

SELECT p.folio, p.nombre || ' ' || p.primer_apellido AS paciente, c.fecha, con.motivo_consulta, con.diagnostico
FROM consultas con
JOIN citas c ON con.id_cita = c.id_cita
JOIN pacientes p ON c.id_paciente = p.id_paciente
WHERE p.folio = 'PAC-000001'
ORDER BY c.fecha;

SELECT folio, nombre, primer_apellido
FROM pacientes
WHERE id_paciente NOT IN (SELECT id_paciente FROM citas WHERE fecha >= CURRENT_DATE AND estado IN ('pendiente', 'confirmada'));

SELECT s.nombre AS servicio, COUNT(c.id_cita) AS veces_agendado
FROM servicios s
LEFT JOIN citas c ON s.id_servicio = c.id_servicio
GROUP BY s.id_servicio, s.nombre
ORDER BY veces_agendado DESC, s.nombre;

SELECT estado, COUNT(*) AS total
FROM citas
GROUP BY estado
ORDER BY total DESC;

SELECT p.nombre || ' ' || p.primer_apellido AS paciente, n.tipo, n.contenido, n.fecha_hora
FROM notas_clinicas n
JOIN consultas con ON n.id_consulta = con.id_consulta
JOIN citas c ON con.id_cita = c.id_cita
JOIN pacientes p ON c.id_paciente = p.id_paciente
WHERE n.estatus = TRUE
ORDER BY n.fecha_hora DESC;
