"""Restaura uma cópia de segurança (RNF05).

Uso (com o serviço PARADO):  python deploy/restaurar.py CAMINHO_DA_COPIA --banco /var/lib/hqs/hqs.db

Confere a cópia antes de usar e guarda o banco atual ao lado, como <banco>.antes-AAAAMMDD-HHMMSS.
"""
import argparse
import os
import shutil
import sqlite3
import sys
from datetime import datetime


def restaurar(copia, banco):
    if not os.path.isfile(copia):
        raise FileNotFoundError(f"cópia não encontrada: {copia}")
    conexao = sqlite3.connect(f"file:{copia}?mode=ro", uri=True)
    try:
        if conexao.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("a cópia está corrompida; escolha outra")
        conexao.execute("SELECT COUNT(*) FROM usuario")  # confirma que é um banco deste sistema
    finally:
        conexao.close()
    guardado = None
    if os.path.isfile(banco):
        guardado = f"{banco}.antes-{datetime.now():%Y%m%d-%H%M%S}"
        shutil.copy2(banco, guardado)
    shutil.copyfile(copia, banco)
    os.chmod(banco, 0o600)
    return guardado


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("copia")
    ap.add_argument("--banco", default=os.environ.get("DATABASE", "instance/hqs.db"))
    args = ap.parse_args(argv)
    try:
        guardado = restaurar(args.copia, args.banco)
    except Exception as erro:  # noqa: BLE001
        print(f"ERRO: {erro}", file=sys.stderr)
        return 1
    print("restaurado." + (f" Banco anterior guardado em {guardado}" if guardado else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
