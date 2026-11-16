# ==============================================================================
# Dockerfile — Minha Estante (Gerenciador de HQs, Livros e Séries)
# ==============================================================================
FROM python:3.11-slim

# Evita criação de arquivos .pyc e força flush imediato de stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_APP=app.py \
    APP_ENV=production \
    DATABASE=/app/instance/minha_estante.db

# Diretório de trabalho na imagem
WORKDIR /app

# Instala dependências do sistema necessárias para compilação eventual
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copia requirements e instala dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Copia o código da aplicação
COPY . .

# Cria pasta para o banco SQLite e define permissões
RUN mkdir -p /app/instance && chmod 777 /app/instance

# Cria usuário não-root por segurança
RUN adduser --disabled-password --gecos '' appuser && \
    chown -R appuser:appuser /app
USER appuser

# Expõe porta padrão da aplicação
EXPOSE 8000

# Health check nativo do container
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Comando de inicialização via Gunicorn (4 workers, 2 threads)
CMD ["gunicorn", "--config", "deploy/gunicorn.conf.py", "app:create_app()"]
