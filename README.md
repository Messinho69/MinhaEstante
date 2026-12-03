# Minha Estante — Gerenciador de HQs, livros e séries

Aplicação web para organizar e acompanhar a leitura de HQs, livros e séries. Cada pessoa tem
conta e acervo próprios, com status, progresso, nota, resenha, listas e busca, e pode preencher
o cadastro automaticamente pelo Google Books.

Projeto integrador do IFAL, Campus Viçosa (Análise e Projeto de Software, Gestão da Qualidade de
Software e Administração de Serviços Web). **Versão atual: 0.4.1.**

## Como acessar

```bash
pip install -r requirements.txt
python run.py
```

Abra http://127.0.0.1:5000. O banco SQLite é criado sozinho em `instance/hqs.db`.

**Para abrir em outros computadores da rede do laboratório**, defina uma chave e ligue o modo rede:

```bash
SECRET_KEY=uma-chave-longa-e-aleatoria HQS_REDE=1 python run.py
```

No Windows (PowerShell): `$env:SECRET_KEY="uma-chave-longa-e-aleatoria"; $env:HQS_REDE="1"; python run.py`

Nos outros computadores, abra `http://IP_DO_COMPUTADOR:5000` (veja o IP com `hostname -I` ou `ipconfig`).
O acesso é em HTTP simples: use só em rede confiável. Detalhes em `deploy/ACESSO_LABORATORIO.md`.

## O que foi feito

| Etapa | Resultado |
|---|---|
| 1 a 3. Problema, requisitos e modelagem | 8 requisitos funcionais e 5 não funcionais com critérios de aceitação; casos de uso; modelo de 6 tabelas SQLite; arquitetura cliente-servidor em camadas (Flask, templates Jinja2, serviço isolado do Google Books) |
| 4. Gestão e versões | Quadro de 32 tarefas; fluxo Git com uma branch por funcionalidade, `merge --no-ff` e 6 tags (v0.1.0 a v0.4.1) |
| 5. Desenvolvimento | RF01 a RF08 funcionando, mais oito extras: favoritos, obra e fase, diário de leitura, estatísticas, perfil público, guias de leitura, ordenação do acervo e sugestão aleatória |
| 6. Qualidade e testes | Plano pela ISO/IEC 25010; **232 testes automatizados** e **98,3% de cobertura**; 22 casos manuais aprovados; 2 defeitos encontrados e corrigidos; p95 de 56,9 ms com 1.000 itens |
| 7. Publicação | Modo rede para o laboratório (sem VM) e instalação completa opcional com nginx, HTTPS e gunicorn, em `deploy/` |
| 8. Segurança e monitoramento | Hash de senha, CSRF, limite de tentativas, cabeçalhos de segurança, firewall, backup diário e restauração simulada |

Recursos sociais (seguir pessoas, curtir, comentar) ficaram de fora por decisão do grupo.

## Funcionalidades

| Requisito | Funcionalidade |
|---|---|
| RF01 | Cadastro, login e logout |
| RF02 | Cadastrar, editar e excluir itens (HQ, livro ou série) |
| RF03 | Status: quero ler, lendo ou lido |
| RF04 | Progresso; ao chegar ao total, o status vira "lido" |
| RF05 | Nota de 1 a 5 e resenha de até 500 caracteres |
| RF06 | Listas personalizadas |
| RF07 | Busca por título (sem diferenciar maiúsculas e acentos) com filtros por tipo, status e nota |
| RF08 | Preenchimento do cadastro pelo Google Books, com cadastro manual sempre disponível |

| Extra | O que faz |
|---|---|
| Favoritos | Marca itens com ♥ e filtra só os favoritos |
| Obra, fase e publicação | Catálogo em três níveis, com formato e editora; página **Obras** |
| Diário de leitura | Datas de início e fim automáticas, mais registro manual e anotações |
| Perfil com estatísticas | Totais por status e tipo, nota média e lidos no ano |
| Perfil e listas públicos | Link com token aleatório; o privado dá 404 |
| Guias de leitura | Listas com descrição, ordem, nota por item e progresso "X de N lidos" |
| Ordenar o acervo | Por título, recentes, melhor avaliados ou aleatório |
| Para explorar agora | Sugestão aleatória entre os itens "quero ler" |

## Configuração

Todas as variáveis são opcionais para rodar localmente.

| Variável | Para quê | Padrão |
|---|---|---|
| `SECRET_KEY` | Assina a sessão. Obrigatória no modo rede e em produção (mínimo de 16 caracteres) | nenhum |
| `HQS_REDE` | `1` abre o sistema para a rede do laboratório | desligado |
| `PORT` | Porta do servidor | `5000` |
| `APP_ENV` | `development` só na máquina local; outro valor liga as proteções de produção | `production` |
| `DATABASE` | Caminho do arquivo SQLite | `instance/hqs.db` |
| `PROXY_HOPS` | Quantos proxies (nginx) ficam à frente do sistema | `0` |
| `GOOGLE_BOOKS_API_KEY` | Chave do Google Books (aumenta o limite de consultas) | vazio |
| `SESSION_COOKIE_SECURE` | `1` envia o cookie só por HTTPS | `1` (`0` em desenvolvimento e no modo rede) |

## Testes

```bash
python -m unittest discover -s tests
```

Os testes do catálogo usam um serviço falso e rodam sem internet.

## Publicação completa e backup (opcional)

- Instalação com nginx, HTTPS, gunicorn e firewall: `deploy/ROTEIRO.md`.
- Backup: `python deploy/backup.py --banco instance/hqs.db --destino backups/`.
- Restauração, com o servidor parado: `python deploy/restaurar.py backups/ARQUIVO.db --banco instance/hqs.db`.

## Estrutura

```
app/        código da aplicação (rotas, banco, serviços, templates e estáticos)
tests/      testes automatizados (232)
deploy/     modo rede, nginx, gunicorn, firewall, backup e roteiros
```

## Git

`main` só recebe merges (`--no-ff`) de branches `feat/` e `fix/`. Commits no formato
`tipo(escopo): resumo (requisito)`, e versões marcadas com tags (`v0.1.0` a `v0.4.1`).
