-- Esquema del Finanzas Staging Buffer (buffer.db)
-- Almacena transacciones CRUDAS (Gmail / OCR / manual) ANTES de entrar a finanzas.db (fuente de verdad).
-- Estado del ciclo: pendiente -> listo -> confirmado | duplicado | rechazado | error

PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS staging_transacciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fuente TEXT NOT NULL CHECK(fuente IN ('gmail', 'ocr', 'manual')),
    gmail_msg_id TEXT UNIQUE,
    raw_snippet TEXT NOT NULL DEFAULT '',
    raw_json TEXT NOT NULL DEFAULT '',
    fecha TEXT NOT NULL DEFAULT '',          -- 'YYYY-MM-DD HH:MM:00' o 'YYYY-MM-DD' si no hay hora
    monto REAL NOT NULL DEFAULT 0 CHECK(monto >= 0),
    tipo TEXT NOT NULL DEFAULT 'gasto' CHECK(tipo IN ('ingreso', 'gasto', 'transferencia')),
    cuenta TEXT NOT NULL DEFAULT '',
    destino TEXT NOT NULL DEFAULT '',
    comercio TEXT NOT NULL DEFAULT '',
    descripcion TEXT NOT NULL DEFAULT '',
    categoria TEXT NOT NULL DEFAULT '',
    estado TEXT NOT NULL DEFAULT 'pendiente'
        CHECK(estado IN ('pendiente', 'listo', 'duplicado', 'confirmado', 'rechazado', 'error')),
    hash_buffer TEXT NOT NULL DEFAULT '',
    match_info TEXT NOT NULL DEFAULT '',     -- JSON con detalle del matching (RIT / hash)
    error_msg TEXT NOT NULL DEFAULT '',
    creado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    procesado_en TEXT
);

CREATE INDEX IF NOT EXISTS idx_staging_estado ON staging_transacciones(estado);
CREATE INDEX IF NOT EXISTS idx_staging_fecha ON staging_transacciones(fecha);
CREATE INDEX IF NOT EXISTS idx_staging_hash ON staging_transacciones(hash_buffer);
CREATE INDEX IF NOT EXISTS idx_staging_msg ON staging_transacciones(gmail_msg_id);
