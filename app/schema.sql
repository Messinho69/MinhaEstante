-- Esquema do banco (Etapa 3: modelo de dados). Seguro de executar várias vezes.

CREATE TABLE IF NOT EXISTS usuario (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nome        TEXT NOT NULL,
    email       TEXT NOT NULL UNIQUE,
    senha_hash  TEXT NOT NULL,
    criado_em   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS item (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id  INTEGER NOT NULL REFERENCES usuario(id) ON DELETE CASCADE,
    tipo        TEXT NOT NULL CHECK (tipo IN ('HQ', 'livro', 'série')),
    titulo      TEXT NOT NULL,
    autor       TEXT,
    sinopse     TEXT,
    capa_url    TEXT,
    status      TEXT NOT NULL DEFAULT 'quero ler'
                CHECK (status IN ('quero ler', 'lendo', 'lido')),
    total       INTEGER CHECK (total IS NULL OR total > 0),
    progresso   INTEGER NOT NULL DEFAULT 0 CHECK (progresso >= 0),
    nota        INTEGER CHECK (nota IS NULL OR nota BETWEEN 1 AND 5),
    resenha     TEXT
);

CREATE INDEX IF NOT EXISTS idx_item_usuario ON item(usuario_id);

CREATE TABLE IF NOT EXISTS lista (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id  INTEGER NOT NULL REFERENCES usuario(id) ON DELETE CASCADE,
    nome        TEXT NOT NULL,
    UNIQUE (usuario_id, nome)
);

CREATE TABLE IF NOT EXISTS item_lista (
    lista_id    INTEGER NOT NULL REFERENCES lista(id) ON DELETE CASCADE,
    item_id     INTEGER NOT NULL REFERENCES item(id) ON DELETE CASCADE,
    PRIMARY KEY (lista_id, item_id)
);

-- Tentativas recentes (login, cadastro, busca no catálogo) para limitar abuso e força bruta.
CREATE TABLE IF NOT EXISTS tentativa (
    chave       TEXT NOT NULL,
    criado_em   REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tentativa_chave ON tentativa(chave, criado_em);
CREATE INDEX IF NOT EXISTS idx_tentativa_tempo ON tentativa(criado_em);
