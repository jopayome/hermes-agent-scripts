-- Esquema Maestro SQLite: finanzas.db
-- Proyecto: Skill de Finanzas Personales (Hermes + Anti)

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- 1. Cuentas bancarias, billeteras y tarjetas de credito
CREATE TABLE IF NOT EXISTS cuentas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    tipo TEXT NOT NULL CHECK(tipo IN ('ahorros', 'corriente', 'billetera', 'tarjeta_credito', 'efectivo', 'inversion', 'otro')),
    moneda TEXT NOT NULL DEFAULT 'COP',
    saldo_inicial REAL NOT NULL DEFAULT 0.0,
    cupo REAL NOT NULL DEFAULT 0.0,
    dia_corte INTEGER CHECK(dia_corte IS NULL OR (dia_corte BETWEEN 1 AND 31)),
    dia_pago INTEGER CHECK(dia_pago IS NULL OR (dia_pago BETWEEN 1 AND 31)),
    ultimos_4 TEXT DEFAULT '',
    activa INTEGER NOT NULL DEFAULT 1,
    creado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- 2. Categorias de ingresos, gastos y transferencias
CREATE TABLE IF NOT EXISTS categorias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    tipo TEXT NOT NULL CHECK(tipo IN ('ingreso', 'gasto', 'transferencia')),
    grupo TEXT NOT NULL DEFAULT 'General',
    activa INTEGER NOT NULL DEFAULT 1
);

-- 3. Movimientos financieros con deduplicacion estricta
CREATE TABLE IF NOT EXISTS movimientos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    monto REAL NOT NULL CHECK(monto > 0),
    tipo TEXT NOT NULL CHECK(tipo IN ('ingreso', 'gasto', 'transferencia')),
    cuenta_id INTEGER NOT NULL REFERENCES cuentas(id),
    cuenta_destino_id INTEGER REFERENCES cuentas(id),
    categoria_id INTEGER REFERENCES categorias(id),
    comercio TEXT NOT NULL DEFAULT '',
    descripcion TEXT NOT NULL DEFAULT '',
    origen TEXT NOT NULL DEFAULT 'manual' CHECK(origen IN ('telegram', 'gmail', 'manual', 'extracto')),
    hash_unico TEXT NOT NULL UNIQUE,
    gmail_msg_id TEXT UNIQUE,
    estado TEXT NOT NULL DEFAULT 'confirmado' CHECK(estado IN ('confirmado', 'por_clasificar', 'anulado')),
    es_ajuste INTEGER NOT NULL DEFAULT 0,
    creado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- 4. Presupuestos mensuales por categoria
CREATE TABLE IF NOT EXISTS presupuestos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    anio_mes TEXT NOT NULL,
    categoria_id INTEGER NOT NULL REFERENCES categorias(id),
    monto_tope REAL NOT NULL CHECK(monto_tope > 0),
    alerta_80_enviada INTEGER NOT NULL DEFAULT 0,
    alerta_100_enviada INTEGER NOT NULL DEFAULT 0,
    creado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE(anio_mes, categoria_id)
);

-- 5. Obligaciones fijas, cuotas y vencimientos recurrentes
CREATE TABLE IF NOT EXISTS obligaciones_fijas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    cuenta_id INTEGER REFERENCES cuentas(id),
    categoria_id INTEGER REFERENCES categorias(id),
    monto_estimado REAL NOT NULL DEFAULT 0.0 CHECK(monto_estimado >= 0),
    dia_vencimiento INTEGER NOT NULL CHECK(dia_vencimiento BETWEEN 1 AND 31),
    frecuencia TEXT NOT NULL DEFAULT 'mensual' CHECK(frecuencia IN ('mensual', 'quincenal', 'bimestral', 'trimestral', 'semestral', 'anual')),
    activa INTEGER NOT NULL DEFAULT 1,
    notas TEXT NOT NULL DEFAULT '',
    creado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- 6. Estado de sincronizacion (Gmail, Google Sheets, Cron, Obsidian)
CREATE TABLE IF NOT EXISTS sync_state (
    clave TEXT PRIMARY KEY,
    valor TEXT NOT NULL,
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- 7. Motor de aprendizaje: reglas de categorizacion automatica por comercio
CREATE TABLE IF NOT EXISTS reglas_categorizacion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patron TEXT NOT NULL UNIQUE,
    comercio_ejemplo TEXT NOT NULL DEFAULT '',
    categoria_id INTEGER NOT NULL REFERENCES categorias(id),
    tipo TEXT NOT NULL DEFAULT 'gasto',
    confianza REAL NOT NULL DEFAULT 1.0,
    veces_origen INTEGER NOT NULL DEFAULT 0,
    veces_usada INTEGER NOT NULL DEFAULT 0,
    creado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- Indices de rendimiento
CREATE INDEX IF NOT EXISTS idx_movimientos_fecha ON movimientos(fecha);
CREATE INDEX IF NOT EXISTS idx_movimientos_cuenta ON movimientos(cuenta_id);
CREATE INDEX IF NOT EXISTS idx_movimientos_categoria ON movimientos(categoria_id);
CREATE INDEX IF NOT EXISTS idx_movimientos_estado ON movimientos(estado);
CREATE INDEX IF NOT EXISTS idx_presupuestos_mes ON presupuestos(anio_mes);
CREATE INDEX IF NOT EXISTS idx_reglas_patron ON reglas_categorizacion(patron);
