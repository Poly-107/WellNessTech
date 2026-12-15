# WellnessTech - Seguimiento de Hábitos

Prototipo funcional para la **Evaluación 4** de Ingeniería de Software.

Aplicación de seguimiento de hábitos (salud, estudio, productividad y bienestar)
con metas, frecuencias, rachas, logros, vista "Hoy", resumen semanal, roles
(`Usuario` / `Administrador`) y dos interfaces: **consola** y **escritorio Tkinter**.

## Guía rápida para el evaluador (PowerShell)

Todos los comandos se ejecutan desde la raíz del proyecto:

```powershell
cd "C:\Users\leona\Downloads\MATERIAL COMPLEMENTARIO\proyecto_unittest_python"
```

### 1) Instalar dependencias

```powershell
python -m pip install -r requirements.txt
```

Dependencias externas (el resto es biblioteca estándar, incluido Tkinter):

| Paquete | Uso |
| --- | --- |
| `peewee` | ORM y acceso a datos (SQLite / MySQL) |
| `PyMySQL` | Conector MySQL (opcional; solo si se usa MySQL) |
| `python-decouple` | Lectura de variables de `.env` |
| `prettytable` | Tablas en la interfaz de consola |
| `pytest` | Ejecución alternativa de pruebas (opcional) |

### 2) Ejecutar las 34 pruebas unitarias

```powershell
python -m unittest discover -s tests -v
```

Resultado esperado: `Ran 34 tests ... OK`.

### 3) Poblar datos de demostración

```powershell
python app\datos\poblar_demo.py
```

El script es **idempotente** (se puede ejecutar varias veces sin duplicar datos)
y crea 6 usuarios demo (5 habilitados y 1 deshabilitado), hábitos variados y
cumplimientos recientes. Todos usan la contraseña de prueba `Demo2026!`
(almacenada cifrada con PBKDF2):

| RUT | Nombre | Estado |
| --- | --- | --- |
| `15.432.109-8` | Camila Fernandez | Habilitado |
| `17.890.542-2` | Diego Morales | Habilitado |
| `19.234.567-7` | Valentina Rojas | Habilitado |
| `16.550.821-1` | Matias Gonzalez | Habilitado |
| `20.112.233-3` | Sofia Herrera | Habilitado |
| `18.340.571-3` | Tomas Silva | Deshabilitado |

**Activar el rol Administrador:** defina en `.env` (o en la sesión de
PowerShell) el RUT que será administrador. Ese usuario podrá ver el panel
*Administración*; los demás solo ven sus propios datos.

```powershell
# En .env
WELLNESSTECH_ADMIN_RUT=12.345.678-5

# O solo para la sesión actual de PowerShell
$env:WELLNESSTECH_ADMIN_RUT = "12.345.678-5"
```

### 4) Abrir el prototipo

```powershell
# Interfaz gráfica (Tkinter)
python -m app.gui

# Interfaz de consola
python app\main.py
```

### 5) Documentación, diagramas y evidencias

- `docs/README.md`: índice de entregables de la Evaluación 4.
- `docs/mockup.html`: referencia visual de la interfaz (paleta crema/lavanda,
  tarjetas, tablas con filtros y modales).
- `docs/evidencias/`: capturas y notas de verificación (ver su `README.md`).
- `app/datos/sql/`: scripts SQL de referencia (opcionales si se usa MySQL).

## Funcionamiento sin MySQL (modo local automático)

**No necesita configurar nada para probar:** si no existe `.env` o MySQL no
está instalado/activo, la aplicación usa automáticamente una base local SQLite
(`wellnesstech_local.db` en la raíz). El archivo se crea solo en el primer
arranque. Tanto `python -m app.gui`, `python app\main.py` como las pruebas
funcionan sin `.env` y sin servidor MySQL.

Variables opcionales (ver `.env.example`):

- `WELLNESSTECH_MODO_LOCAL=auto|local|mysql` (por defecto `auto`: intenta MySQL
  y cae a SQLite local si no está disponible).
- `WELLNESSTECH_DB_LOCAL=<ruta del archivo .db>` (por defecto
  `wellnesstech_local.db` en la raíz).
- `WELLNESSTECH_ADMIN_RUT=<RUT>` para habilitar el rol Administrador.
- `host`, `port`, `user`, `password`, `db`: conexión MySQL (solo si se usa).

`.env` está ignorado por Git; use `.env.example` como plantilla.

## Estructura del repositorio

```
proyecto_unittest_python/
├── app/
│   ├── main.py              # Interfaz de consola
│   ├── gui.py               # Interfaz gráfica Tkinter
│   ├── auxiliares/          # Validaciones y mensajes
│   ├── modelos/             # Modelos Peewee (Cliente, Habito, Cumplimiento)
│   ├── datos/               # Conexión, repositorios, inicialización
│   │   ├── poblar_demo.py   # Script idempotente de datos demo
│   │   └── sql/             # Scripts SQL de referencia
│   ├── negocio/             # Lógica de negocio
│   └── presentacion/        # Menús de consola
├── tests/                   # Pruebas unitarias (34)
├── docs/                    # Documentación, mockup y evidencias
│   ├── mockup.html
│   └── evidencias/
├── .env.example             # Variables de entorno de ejemplo
├── .gitignore
├── requirements.txt
└── README.md
```
