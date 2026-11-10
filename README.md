# Gerenciador de HQs, livros e séries

Aplicação web para organizar e acompanhar uma coleção pessoal de HQs, livros e séries. Cada usuário possui seu próprio acervo e pode acompanhar o que deseja ler, o que está lendo e o que já leu, além de registrar progresso, avaliações, resenhas, favoritos e guias de leitura.

**Versão atual: `0.3.0`** — inclui segurança reforçada, tema escuro, recursos de organização inspirados no Gibizin e melhorias nos guias de leitura.

Projeto integrador das disciplinas de Análise e Projeto de Software, Gestão da Qualidade de Software e Administração de Serviços Web.

---

## Funcionalidades

### Conta e acervo — RF01 a RF08

| Requisito | Funcionalidade |
|---|---|
| RF01 | Cadastro de usuário, login e logout. |
| RF02 | Cadastrar, visualizar, editar e excluir HQs, livros e séries. |
| RF03 | Status de leitura: **Quero ler**, **Lendo** e **Lido**. |
| RF04 | Acompanhar o progresso por página, edição ou episódio. Ao atingir o total informado, o status passa para **Lido**. |
| RF05 | Atribuir nota de 1 a 5 e escrever uma resenha de até 500 caracteres. |
| RF06 | Criar listas personalizadas e adicionar ou remover itens. |
| RF07 | Pesquisar por título e combinar filtros por tipo, status, nota, obra e favoritos. A busca ignora diferenças entre maiúsculas e minúsculas, inclusive em letras acentuadas. |
| RF08 | Consultar o Google Books para ajudar a preencher o cadastro. O cadastro manual continua disponível caso a API falhe. |

Os itens podem conter título, autor, sinopse, URL da capa, total, progresso, obra, fase, formato e editora.

### Recursos adicionais da versão 0.2.0

- **Favoritos:** marcar itens com ♥ e filtrar o acervo para exibir somente os favoritos.
- **Obra, fase e publicação:** organizar publicações em níveis, por exemplo: obra, fase e edição. A página **Obras** agrupa os itens por obra e fase.
- **Diário de leitura:** registrar períodos de leitura e anotações. As datas podem ser preenchidas automaticamente quando o status muda para **Lendo** ou **Lido**, e também é possível registrar leituras anteriores.
- **Perfil com estatísticas:** consultar totais por status e tipo, média das notas e quantidade de itens lidos no ano.
- **Perfil público e listas públicas:** compartilhar um perfil ou uma lista por meio de um link com código aleatório. Esses recursos ficam privados por padrão. As páginas públicas mostram somente as informações liberadas para compartilhamento.

### Recursos adicionais da versão 0.3.0

- **Guias de leitura:** as listas podem funcionar como roteiros de leitura, com descrição e organização dos itens em uma ordem definida.
- **Ordenação dos itens do guia:** alterar a posição dos itens usando os controles de subir e descer.
- **Nota por item no guia:** registrar uma observação ou nota associada ao item dentro da lista.
- **Progresso do guia:** visualizar quantos itens já foram lidos, no formato **X de N lidos**, acompanhado de uma barra de progresso.
- **Guia público:** quando a lista é liberada publicamente, a página compartilhada apresenta os itens numerados, a descrição, as notas e uma composição com as capas.
- **Ordenação do acervo:** organizar os itens por título, adicionados recentemente, melhor avaliados ou em ordem aleatória.
- **Para explorar agora:** receber uma sugestão aleatória entre os itens com status **Quero ler**, com opção de solicitar outra sugestão.

### Funcionalidades que não fazem parte do escopo atual

Para preservar a proposta de acervo pessoal e evitar recursos sociais que não foram solicitados, a aplicação não inclui, nesta versão:

- Seguir outros usuários;
- Curtidas e comentários entre usuários;
- Feed ou aba social de descoberta;
- Catálogo compartilhado de milhares de HQs;
- Páginas de personagens ou sistema de sugestões públicas moderadas.

---

## Tecnologias e arquitetura

- **Python + Flask:** servidor web e processamento das requisições.
- **Flask Blueprints:** organização das rotas por módulos.
- **Jinja2:** renderização dos templates HTML.
- **HTML, CSS e JavaScript:** interface própria, com tema escuro e adaptação para telas menores.
- **SQLite + `sqlite3`:** banco de dados relacional, sem ORM.
- **Google Books API:** integração opcional para auxiliar no preenchimento de cadastros.
- **unittest:** testes automatizados.
- **Git e GitHub:** controle de versão e colaboração.

A aplicação segue uma organização baseada em MVC: as rotas e controladores recebem as requisições, os módulos de dados e serviços concentram operações e regras, e os templates apresentam as informações.

O banco SQLite é acessado diretamente com `sqlite3`. O esquema inicial fica em `app/schema.sql`, e as atualizações de estrutura são realizadas pela rotina de migração em `app/db.py`, preservando dados de bancos de versões anteriores.

### Estrutura principal

```text
app/
├── __init__.py
├── db.py
├── schema.sql
├── auth.py
├── itens.py
├── listas.py
├── diario.py
├── perfil.py
├── publico.py
├── catalogo.py
├── leituras.py
├── estatisticas.py
├── services/
│   └── catalogo.py
├── templates/
└── static/
tests/
run.py
requirements.txt
README.md
```

Os módulos podem ser reorganizados conforme a implementação atual, mas devem manter a separação de responsabilidades. Os testes automatizados ficam na pasta `tests/`.

---

## Como executar localmente

### Requisitos

- Python 3.10 ou superior;
- pip.

### Windows (PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

### Linux ou macOS

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m pip install -r requirements.txt
python run.py
```

Abra no navegador:

```text
http://127.0.0.1:5000
```

O banco SQLite é criado automaticamente em:

```text
instance/hqs.db
```

O comando `python run.py` inicia o ambiente de desenvolvimento local. Nesse modo, a aplicação utiliza as configurações de desenvolvimento previstas no projeto.

---

## Execução em produção

Em produção, configure uma chave secreta forte antes de iniciar a aplicação. O sistema exige `SECRET_KEY` e recusa iniciar em produção quando ela não está configurada ou não atende ao tamanho mínimo.

### Linux ou macOS

```bash
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
gunicorn run:app
```

### Windows PowerShell

```powershell
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
gunicorn run:app
```

Não habilite `FLASK_DEBUG` em produção. Configure HTTPS no servidor ou proxy reverso e utilize armazenamento persistente para o banco de dados.

**Atenção:** se a hospedagem utilizar disco efêmero, o arquivo SQLite poderá ser perdido durante reinicializações ou novas implantações. A implantação precisa de disco persistente ou de uma estratégia de banco de dados adequada ao ambiente.

---

## Configuração por variáveis de ambiente

| Variável | Finalidade | Padrão / observação |
|---|---|---|
| `SECRET_KEY` | Assinar sessões e proteger dados de sessão. | Obrigatória em produção; mínimo de 16 caracteres. |
| `APP_ENV` | Definir o ambiente da aplicação. | `production`; use `development` somente localmente. |
| `DATABASE` | Definir o caminho do arquivo SQLite. | `instance/hqs.db`. |
| `PROXY_HOPS` | Informar quantos proxies confiáveis ficam à frente da aplicação. | `0`. |
| `GOOGLE_BOOKS_API_KEY` | Chave opcional para ampliar o limite de consultas ao Google Books. | Vazia se não configurada. |
| `SESSION_COOKIE_SECURE` | Enviar o cookie de sessão somente por HTTPS. | Ativado em produção; desativado no ambiente local, conforme a configuração do projeto. |

A integração com o Google Books possui tempo limite para evitar que uma falha no serviço externo impeça o cadastro manual.

---

## Segurança e privacidade

A aplicação possui medidas de segurança implementadas no servidor:

- Senhas armazenadas como hash, nunca em texto puro;
- `SECRET_KEY` obrigatória em produção;
- Cookie de sessão com `HttpOnly`, `SameSite=Lax` e opção `Secure`;
- Proteção CSRF nas requisições POST;
- Limite de tentativas de login, cadastro e consultas ao catálogo;
- Mensagens de erro genéricas para não revelar informações sensíveis;
- Cabeçalhos de segurança, incluindo CSP, `X-Frame-Options`, `X-Content-Type-Options`, `Permissions-Policy` e políticas COOP/CORP;
- HSTS quando a aplicação está sendo acessada por HTTPS;
- Ausência de CORS aberto;
- Limite de tamanho das requisições;
- Consultas SQL parametrizadas;
- Permissões restritas para o arquivo do banco e sua pasta;
- Dados do acervo isolados por usuário;
- Perfil e listas privados por padrão. Somente o conteúdo explicitamente liberado pode ser acessado pelos links públicos.

Não adicione JavaScript ou CSS inline sem revisar a política CSP. Prefira arquivos estáticos e classes CSS.

---

## Banco de dados e atualização

O banco contém as entidades principais:

- `usuario`: contas e configurações de perfil;
- `item`: publicações do acervo, seus dados, status, progresso, avaliação e favoritos;
- `lista`: listas e guias de leitura;
- `item_lista`: associação entre itens e listas, incluindo posição e nota no guia;
- `leitura`: histórico e anotações de leitura;
- `tentativa`: controle de tentativas para mecanismos de limitação.

As listas e os itens pertencem a um usuário. As operações devem verificar essa relação antes de permitir consulta, edição ou exclusão.

Bancos criados em versões anteriores recebem as novas colunas por meio da rotina de migração executada na inicialização. Faça backup do arquivo do banco antes de atualizar uma instalação importante.

---

## Testes

Execute os testes automatizados com:

```bash
python -m unittest discover -s tests -v
```

Na versão 0.3.0, o histórico de desenvolvimento registra **219 testes automatizados passando**. Execute novamente a suíte no ambiente local após qualquer alteração para confirmar o resultado atual.

Os testes de integração com o Google Books utilizam serviço simulado quando necessário, permitindo verificar o comportamento sem depender de uma conexão real com a API.

### Verificações manuais recomendadas

1. Criar uma conta, entrar e sair;
2. Cadastrar, editar e excluir um item;
3. Atualizar status e progresso;
4. Avaliar e favoritar um item;
5. Criar uma lista, adicionar itens e reorganizar sua ordem;
6. Conferir o progresso do guia de leitura;
7. Pesquisar e combinar filtros;
8. Testar a sugestão **Para explorar agora**;
9. Criar um link público e confirmar que informações privadas não aparecem;
10. Reiniciar a aplicação e confirmar que os dados continuam no banco.

---

## Fluxo de trabalho no Git

- A branch `main` deve conter versões estáveis.
- Cada funcionalidade deve ser desenvolvida em uma branch `feature/<nome>` ou `feat/<nome>`.
- Integre as alterações por merge, preferencialmente com `--no-ff`.
- Execute os testes antes de integrar alterações.
- Utilize mensagens de commit claras e padronizadas.

Tipos de commit utilizados:

| Tipo | Uso |
|---|---|
| `feat` | Nova funcionalidade |
| `fix` | Correção de erro |
| `test` | Inclusão ou alteração de testes |
| `docs` | Alteração de documentação |
| `chore` | Tarefas de manutenção |
| `refactor` | Reorganização interna sem mudar o comportamento |

Exemplos:

```bash
git switch -c feat/guias-leitura
git add .
git commit -m "feat(listas): adiciona guias de leitura"
```

Versões importantes são identificadas por tags:

- `v0.1.0` — primeira versão executável;
- `v0.1.1` — melhorias de segurança e tema visual;
- `v0.2.0` — favoritos, diário, perfil e recursos públicos;
- `v0.3.0` — guias de leitura, ordenação do acervo e sugestão aleatória.

Para consultar o histórico:

```bash
git log --oneline --decorate
git status
git tag
```

---

## Próximas melhorias

As próximas atividades podem incluir:

- Concluir e documentar os testes de usabilidade;
- Realizar o teste de segurança externo (“como estranho”) e registrar o relatório de auditoria;
- Validar os requisitos e os recursos adicionais com o professor;
- Finalizar a implantação com HTTPS, logs, monitoramento, backup e armazenamento persistente;
- Atualizar os documentos técnicos e as capturas de tela para refletir a versão 0.3.0;
- Preencher os nomes dos integrantes e suas responsabilidades nos documentos da equipe.

---

## Identidade visual

A aplicação mantém a identidade **Minha Estante**, com tema escuro em tons de índigo, roxo e magenta. A interface utiliza cartões para os itens, capas verticais, etiquetas por tipo e status, estrelas de avaliação e barras de progresso. O layout se adapta a telas menores.

A proposta é manter uma experiência de organização pessoal, sem transformar o sistema em uma rede social.

---

**Gerenciador de HQs, livros e séries — versão 0.3.0**
