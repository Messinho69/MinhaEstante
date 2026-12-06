# Configuração do Gunicorn para Render e Docker.
import os

# O Render informa a porta por PORT; localmente/Docker usamos 8000.
bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"

# SQLite e instâncias pequenas: um worker evita consumo excessivo de memória.
workers = 1
threads = 4
worker_class = "gthread"
timeout = 60
keepalive = 5

accesslog = "-"
errorlog = "-"
loglevel = "info"
