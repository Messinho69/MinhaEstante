#!/bin/bash
# ==============================================================================
# Script de Backup Automatizado do Banco SQLite
# Mantem historico dos ultimos 7 dias
# ==============================================================================
set -e

DIR_PROJETO="/app"
DIR_DB="$DIR_PROJETO/instance"
DIR_BACKUP="$DIR_PROJETO/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
ARQUIVO_BACKUP="$DIR_BACKUP/minha_estante_$TIMESTAMP.db.gz"

mkdir -p "$DIR_BACKUP"

if [ -f "$DIR_DB/minha_estante.db" ]; then
    echo "[$(date)] Iniciando backup do banco SQLite..."
    # Faz copia consistente usando gzip
    gzip -c "$DIR_DB/minha_estante.db" > "$ARQUIVO_BACKUP"
    echo "[$(date)] Backup concluido: $ARQUIVO_BACKUP"

    # Rotatividade: remove backups mais antigos que 7 dias
    find "$DIR_BACKUP" -type f -name "*.db.gz" -mtime +7 -delete
    echo "[$(date)] Rotatividade concluida."
else
    echo "[ERRO] Arquivo de banco nao encontrado em $DIR_DB/minha_estante.db"
    exit 1
fi
