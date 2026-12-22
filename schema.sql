PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    login TEXT NOT NULL UNIQUE COLLATE NOCASE,
    salt BLOB NOT NULL,
    password_hash BLOB NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin','expert','viewer')),
    active INTEGER NOT NULL CHECK (active IN (0,1))
);

CREATE TABLE IF NOT EXISTS sections (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL CHECK (kind IN ('ВПП','Рулёжная дорожка','Перрон')),
    pcn TEXT NOT NULL,
    url TEXT NOT NULL,
    note TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS aircraft (
    id INTEGER PRIMARY KEY,
    model TEXT NOT NULL,
    config TEXT NOT NULL,
    UNIQUE (model, config)
);

CREATE TABLE IF NOT EXISTS acn_rows (
    id INTEGER PRIMARY KEY,
    aircraft_id INTEGER NOT NULL REFERENCES aircraft(id),
    mass TEXT NOT NULL,
    mass_unit TEXT NOT NULL CHECK (mass_unit IN ('lb','кг')),
    surface TEXT NOT NULL CHECK (surface IN ('F','R')),
    base TEXT NOT NULL CHECK (base IN ('A','B','C','D')),
    acn TEXT NOT NULL,
    pressure TEXT,
    pressure_unit TEXT NOT NULL CHECK (pressure_unit IN ('psi','МПа','кПа')),
    url TEXT NOT NULL,
    note TEXT NOT NULL,
    UNIQUE (aircraft_id, mass, mass_unit, surface, base)
);

CREATE TABLE IF NOT EXISTS checks (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id),
    section_id INTEGER NOT NULL REFERENCES sections(id),
    acn_id INTEGER REFERENCES acn_rows(id),
    snapshot TEXT NOT NULL
);
