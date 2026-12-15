USE wellnesstech_db;

CREATE TABLE clientes(
    id_cliente INTEGER AUTO_INCREMENT,
    rut_cliente VARCHAR(12) NOT NULL,
    nombre_cliente VARCHAR(25) NOT NULL,
    apellido_cliente VARCHAR(25) NOT NULL,
    correo_cliente VARCHAR(255) NOT NULL,
    fecha_nacimiento_cliente DATE NULL,
    fecha_incorporacion_cliente DATETIME NOT NULL,
    cliente_habilitado TINYINT NOT NULL DEFAULT 1,
    contrasena_hash VARCHAR(255) NULL,

    CONSTRAINT pk_clientes PRIMARY KEY (id_cliente),
    CONSTRAINT uq_clientes_rut UNIQUE (rut_cliente),
    CONSTRAINT uq_clientes_correo UNIQUE (correo_cliente)
) ENGINE = InnoDB COMMENT = 'Usuarios registrados en WellnessTech.';

CREATE TABLE habitos(
    id_habito INTEGER AUTO_INCREMENT,
    cliente_habito INTEGER NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    descripcion TEXT NULL,
    categoria VARCHAR(20) NOT NULL,
    frecuencia VARCHAR(20) NOT NULL,
    dias_especificos VARCHAR(20) NULL,
    meta DECIMAL(10, 2) NOT NULL,
    unidad VARCHAR(30) NULL,
    fecha_inicio DATE NOT NULL,
    estado VARCHAR(15) NOT NULL DEFAULT 'activo',
    habito_habilitado TINYINT NOT NULL DEFAULT 1,
    fecha_incorporacion DATETIME NOT NULL,

    CONSTRAINT pk_habitos PRIMARY KEY (id_habito),
    CONSTRAINT fk_habitos_clientes FOREIGN KEY (cliente_habito)
        REFERENCES clientes(id_cliente) ON DELETE CASCADE
) ENGINE = InnoDB COMMENT = 'Hábitos de seguimiento de cada usuario.';

CREATE TABLE cumplimientos_habito(
    id_cumplimiento INTEGER AUTO_INCREMENT,
    habito_cumplimiento INTEGER NOT NULL,
    fecha_cumplimiento DATE NOT NULL,
    cantidad DECIMAL(10, 2) NOT NULL DEFAULT 1,
    observacion VARCHAR(255) NULL,
    fecha_registro DATETIME NOT NULL,

    CONSTRAINT pk_cumplimientos PRIMARY KEY (id_cumplimiento),
    CONSTRAINT fk_cumplimientos_habitos FOREIGN KEY (habito_cumplimiento)
        REFERENCES habitos(id_habito) ON DELETE CASCADE,
    CONSTRAINT uq_cumplimiento_fecha UNIQUE (habito_cumplimiento, fecha_cumplimiento)
) ENGINE = InnoDB COMMENT = 'Registros de cumplimiento diario o retroactivo.';
