# Gerenciador de HQs, livros e séries

Aplicação web para organizar e acompanhar a leitura de HQs, livros e séries:
cada pessoa tem o próprio acervo, com status, progresso, nota, resenha e listas.

Projeto integrador: Análise e Projeto de Software, Gestão da Qualidade de Software
e Administração de Serviços Web. Versão atual: **0.1.0** (primeira versão executável).

## Como executar

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Abra http://127.0.0.1:5000. O banco SQLite é criado sozinho em `instance/hqs.db`.
`python run.py` liga o modo de desenvolvimento (`APP_ENV=development`) e usa uma chave de teste.

Em produção, defina `SECRET_KEY` antes de subir (o sistema recusa iniciar sem ela) e use o gunicorn:

```bash
export SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
gunicorn run:app
```

Nunca defina `FLASK_DEBUG` em produção.

## O que já funciona

| Requisito | Funcionalidade |
|---|---|
| RF01 | Cadastro, login e logout |
| RF02 | Cadastrar, editar e excluir itens (HQ, livro ou série) |
| RF03 | Status: quero ler, lendo ou lido |
| RF04 | Progresso (página, edição ou episódio); ao chegar ao total, o status vira "lido" |
| RF05 | Nota de 1 a 5 e resenha de até 500 caracteres |
| RF06 | Listas personalizadas |
| RF07 | Busca por título (ignora maiúsculas, inclusive em letras acentuadas) e filtros por tipo, status e nota |
| RF08 | Preenchimento do cadastro a partir do Google Books, com cadastro manual sempre disponível |

## Configuração (variáveis de ambiente)

| Variável | Para quê | Padrão |
|---|---|---|
| `SECRET_KEY` | Assina a sessão. **Obrigatória em produção** (mínimo de 16 caracteres) | nenhum |
| `APP_ENV` | `development` só na máquina local; qualquer outro valor liga as proteções de produção | `production` |
| `DATABASE` | Caminho do arquivo SQLite | `instance/hqs.db` |
| `PROXY_HOPS` | Quantos proxies (Nginx, hospedagem) ficam à frente do sistema | `0` |
| `GOOGLE_BOOKS_API_KEY` | Chave da API do Google Books (opcional; aumenta o limite de consultas) | vazio |
| `SESSION_COOKIE_SECURE` | `1` envia o cookie de sessão só por HTTPS | `1` (`0` em desenvolvimento) |

## Segurança

Limite de tentativas de login (5 por conta e 30 por IP em 15 min), cadastro e busca no catálogo; mensagens de erro genéricas; cabeçalhos de segurança (CSP, HSTS em HTTPS, `nosniff`); cookie `HttpOnly` e `SameSite=Lax`; arquivo do banco com permissão 600.

## Estrutura

```
app/
├── __init__.py        fábrica da aplicação, CSRF, cabeçalhos de segurança, erros
├── db.py, schema.sql  conexão SQLite e esquema do banco (model)
├── auth.py            cadastro, login, logout (controller)
├── itens.py           itens, status, progresso, avaliação, busca e filtros (controller)
├── listas.py          listas personalizadas (controller)
├── catalogo.py        rota JSON de busca no catálogo (controller)
├── services/catalogo.py   integração isolada com o Google Books
├── templates/, static/    telas HTML, CSS e JavaScript (view)
tests/                 testes automatizados (unittest)
```

## Testes

```bash
python -m unittest discover -s tests -v
```

Os testes do catálogo usam um serviço falso, então rodam sem internet.

## Fluxo de trabalho no Git

- `main` guarda apenas versões que funcionam; só recebe merges de branches.
- Cada funcionalidade nasce em `feature/<nome>` e volta para a `main` com `merge --no-ff`.
- Mensagens de commit: `tipo(escopo): resumo (requisito)`, com tipos `feat`, `fix`, `test`, `docs` e `chore`.
- Versões marcadas com tags (`v0.1.0`, `v0.2.0`, ...).
