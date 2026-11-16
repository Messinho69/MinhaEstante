"""Cópia de segurança do banco SQLite (RNF05).

Uso:  python deploy/backup.py --banco /var/lib/hqs/hqs.db --destino /var/backups/hqs --dias 14

Usa a API de backup do SQLite, que copia com o app rodando sem corromper o arquivo, confere a
cópia com PRAGMA integrity_check e apaga as cópias mais velhas que --dias. Sai com código 1 se
algo falhar, para o systemd/cron registrar a falha.
"""
import argparse
import os
import sqlite3
import sys
import time
from datetime import datetime


def fazer_backup(banco, destino, dias=14, agora=None):
    """Cria <destino>/hqs-AAAAMMDD-HHMMSS.db e devolve o caminho."""
    if not os.path.isfile(banco):
        raise FileNotFoundError(f"banco não encontrado: {banco}")
    os.makedirs(destino, mode=0o700, exist_ok=True)
    agora = agora or datetime.now()
    caminho = os.path.join(destino, agora.strftime("hqs-%Y%m%d-%H%M%S.db"))

    origem = sqlite3.connect(banco)
    copia = sqlite3.connect(caminho)
    try:
        origem.backup(copia)
        resultado = copia.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        copia.close()
        origem.close()
    if resultado != "ok":
        os.remove(caminho)
        raise RuntimeError(f"a cópia falhou na verificação de integridade: {resultado}")
    os.chmod(caminho, 0o600)
    apagar_antigos(destino, dias, agora.timestamp())
    return caminho


def apagar_antigos(destino, dias, agora_ts):
    limite = agora_ts - dias * 86400
    for nome in os.listdir(destino):
        if nome.startswith("hqs-") and nome.endswith(".db"):
            caminho = os.path.join(destino, nome)
            if os.path.getmtime(caminho) < limite:
                os.remove(caminho)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--banco", default=os.environ.get("DATABASE", "instance/hqs.db"))
    ap.add_argument("--destino", default="backups")
    ap.add_argument("--dias", type=int, default=14, help="quantos dias de cópias manter")
    args = ap.parse_args(argv)
    try:
        caminho = fazer_backup(args.banco, args.destino, args.dias)
    except Exception as erro:  # noqa: BLE001 - qualquer falha deve aparecer no log e no código de saída
        print(f"ERRO: {erro}", file=sys.stderr)
        return 1
    print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} backup ok: {caminho}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
