"""Regras do diário de leitura (sem rotas, para o módulo de itens poder usá-las)."""

from datetime import date


def hoje():
    """Data de hoje no formato AAAA-MM-DD (função à parte para os testes poderem trocá-la)."""
    return date.today().isoformat()


def sincronizar(banco, item_id, status_antigo, status_novo):
    """Mantém o diário em dia quando o status muda.

    Passar a *lendo* abre uma leitura; passar a *lido* fecha a leitura aberta (ou registra uma
    leitura de um dia só, se o item foi marcado como lido direto).
    """
    if status_antigo == status_novo:
        return
    aberta = banco.execute(
        "SELECT id FROM leitura WHERE item_id = ? AND fim IS NULL ORDER BY id DESC LIMIT 1",
        (item_id,),
    ).fetchone()
    if status_novo == "lendo" and aberta is None:
        banco.execute("INSERT INTO leitura (item_id, inicio) VALUES (?, ?)", (item_id, hoje()))
    elif status_novo == "lido":
        if aberta is not None:
            banco.execute("UPDATE leitura SET fim = ? WHERE id = ?", (hoje(), aberta["id"]))
        else:
            banco.execute(
                "INSERT INTO leitura (item_id, inicio, fim) VALUES (?, ?, ?)",
                (item_id, hoje(), hoje()),
            )
