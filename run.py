"""Ponto de entrada.

`python run.py` sobe o servidor de desenvolvimento, só na máquina local.
Em produção use o gunicorn (`gunicorn run:app`) com SECRET_KEY definida no ambiente.
"""
import os

if __name__ == "__main__":
    os.environ.setdefault("APP_ENV", "development")  # vale só para o servidor local

from app import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    # O depurador interativo permite executar código no servidor: só liga se for pedido
    # de propósito (FLASK_DEBUG=1) e nunca deve ser usado fora da sua máquina.
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
