"""Números do acervo de uma pessoa (usados no perfil privado e no perfil público)."""
from . import leituras


def calcular(banco, usuario_id):
    por_status = dict(
        banco.execute(
            "SELECT status, COUNT(*) FROM item WHERE usuario_id = ? GROUP BY status", (usuario_id,)
        ).fetchall()
    )
    por_tipo = dict(
        banco.execute(
            "SELECT tipo, COUNT(*) FROM item WHERE usuario_id = ? GROUP BY tipo", (usuario_id,)
        ).fetchall()
    )
    notas = dict(
        banco.execute(
            "SELECT nota, COUNT(*) FROM item WHERE usuario_id = ? AND nota IS NOT NULL GROUP BY nota",
            (usuario_id,),
        ).fetchall()
    )
    media, favoritos = banco.execute(
        "SELECT AVG(nota), COALESCE(SUM(favorito), 0) FROM item WHERE usuario_id = ?", (usuario_id,)
    ).fetchone()
    ano = leituras.hoje()[:4]
    lidos_no_ano = banco.execute(
        "SELECT COUNT(DISTINCT l.item_id) FROM leitura l JOIN item i ON i.id = l.item_id "
        "WHERE i.usuario_id = ? AND substr(l.fim, 1, 4) = ?",
        (usuario_id, ano),
    ).fetchone()[0]
    total_leituras = banco.execute(
        "SELECT COUNT(*) FROM leitura l JOIN item i ON i.id = l.item_id WHERE i.usuario_id = ?",
        (usuario_id,),
    ).fetchone()[0]
    return {
        "total": sum(por_status.values()),
        "por_status": {s: por_status.get(s, 0) for s in ("quero ler", "lendo", "lido")},
        "por_tipo": {t: por_tipo.get(t, 0) for t in ("HQ", "livro", "série")},
        "notas": {n: notas.get(n, 0) for n in (5, 4, 3, 2, 1)},
        "avaliados": sum(notas.values()),
        "media": round(media, 1) if media is not None else None,
        "favoritos": favoritos,
        "ano": ano,
        "lidos_no_ano": lidos_no_ano,
        "leituras": total_leituras,
    }
