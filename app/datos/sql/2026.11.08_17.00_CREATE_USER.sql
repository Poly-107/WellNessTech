-- Cree el usuario de aplicación con credenciales propias (no versionar secretos).
-- Ejemplo de forma; reemplace <usuario_app> y <password_segura>.
USE wellnesstech_db;

CREATE USER '<usuario_app>'@'localhost' IDENTIFIED BY '<password_segura>';
GRANT SELECT, INSERT, UPDATE, DELETE ON wellnesstech_db.* TO '<usuario_app>'@'localhost';
FLUSH PRIVILEGES;
