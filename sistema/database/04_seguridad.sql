CREATE USER clinica_app WITH PASSWORD 'ClinicaApp#2026';
GRANT CONNECT ON DATABASE clinica_alfabaluarte TO clinica_app;
GRANT USAGE ON SCHEMA clinica TO clinica_app;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA clinica TO clinica_app;
GRANT DELETE ON clinica.personal_servicios, clinica.horarios_personal TO clinica_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA clinica TO clinica_app;
