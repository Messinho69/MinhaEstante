"""Limite de tentativas contra força bruta e abuso (checklist de segurança, item 17).

As contagens ficam no próprio banco, então valem para todos os processos do servidor
(o gunicorn costuma rodar vários). Cada tentativa vira uma linha, e só contam as que
caem dentro da janela de tempo da regra.
"""

import time

from flask import request

from .db import get_db

# (máximo de tentativas, janela em segundos)
LOGIN_POR_CONTA = (5, 15 * 60)  # falhas de uma mesma conta, vindas do mesmo IP
LOGIN_POR_IP = (30, 15 * 60)  # falhas de qualquer conta, vindas do mesmo IP
CADASTRO_POR_IP = (10, 60 * 60)
CATALOGO_POR_USUARIO = (30, 60)

GUARDAR_POR = 24 * 60 * 60  # linhas mais velhas que isso são apagadas


def agora():
    return time.time()


def ip_do_cliente():
    return request.remote_addr or "desconhecido"


def excedeu(chave, regra):
    maximo, janela = regra
    total = (
        get_db()
        .execute(
            "SELECT COUNT(*) FROM tentativa WHERE chave = ? AND criado_em > ?",
            (chave, agora() - janela),
        )
        .fetchone()[0]
    )
    return total >= maximo


def registrar(chave):
    banco = get_db()
    banco.execute("DELETE FROM tentativa WHERE criado_em < ?", (agora() - GUARDAR_POR,))
    banco.execute("INSERT INTO tentativa (chave, criado_em) VALUES (?, ?)", (chave, agora()))
    banco.commit()


def esquecer(chave):
    banco = get_db()
    banco.execute("DELETE FROM tentativa WHERE chave = ?", (chave,))
    banco.commit()
