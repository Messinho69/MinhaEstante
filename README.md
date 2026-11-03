# 📚 Minha Estante — Gerenciador de HQs, Livros e Séries

Projeto Integrador de Software unindo as três disciplinas:
- **Análise e Projeto de Software:** Requisitos, Modelagem UML, Modelo Entidade-Relacionamento, Arquitetura MVC e Telas.
- **Gestão da Qualidade de Software:** Plano de Testes, 32 Casos de Teste (Pytest com 100% de aprovação), Registro de Defeitos e Rastreabilidade.
- **Administração de Serviços Web:** Servidor Gunicorn + Nginx, Docker, Deploy no Render, HTTPS, Segurança OWASP, Backups com Retenção e Monitoramento com `/health` e UptimeRobot.

---

## 🚀 Como Executar o Projeto Localmente

### 1. Pré-requisitos
- Python 3.10 ou superior instalado.

### 2. Instalação e Execução
```bash
# Entrar no diretório do projeto
cd c:\Messi\minha-estante

# Instalar as dependências
pip install -r requirements.txt

# Executar a aplicação
python app.py
```
Acesse no seu navegador: `http://localhost:5000`

### Configurar a busca do Google Books no Render

No painel do Render, abra o serviço **minha-estante** → **Environment** e adicione a variável `GOOGLE_BOOKS_API_KEY` com uma chave criada no Google Cloud, com a **Books API** habilitada. A chave é opcional para executar o projeto, mas é recomendada para que as chamadas usem a cota do seu próprio projeto em vez de depender de chamadas sem chave. Não coloque a chave no código nem publique-a no GitHub.

A busca agora mantém resultados por 15 minutos em cache, identifica as chamadas por usuário com `quotaUser`, impede cliques simultâneos na interface e mostra mensagens específicas quando o Google retorna HTTP 429. O cache em memória é local a cada worker do Gunicorn; ele reduz chamadas repetidas, mas não substitui a cota configurada no Google Cloud.

---

## 🧪 Como Executar os Testes Automatizados (Pytest)

A suíte conta com **30 testes unitários e de integração** automatizados, cobrindo autenticação, CRUD de itens, regras de progresso, cálculos de porcentagem, resenhas e integração com API externa.

```bash
cd c:\Messi\minha-estante
python -m pytest tests -v
```

---

## 📁 Estrutura do Projeto

```
minha-estante/
├── app.py                    # Ponto de entrada (Application Factory)
├── config.py                 # Configurações de ambiente e banco
├── requirements.txt          # Dependências do Python
├── instance/
│   └── minha_estante.db      # Banco de dados SQLite
├── models/                   # Camada MODEL (SQLAlchemy)
│   ├── usuario.py            # Autenticação e hash de senha
│   ├── item.py               # Item (HQ/Livro/Série) e RegistroLeitura
│   └── lista.py              # Listas personalizadas e relação N:N
├── routes/                   # Camada CONTROLLER (Blueprints Flask)
│   ├── auth.py               # Registro, login e logout
│   ├── itens.py              # CRUD, status, progresso e notas
│   └── listas.py             # Gerenciamento de listas
├── services/                 # Camada SERVICE
│   └── catalogo.py           # Integração com API Google Books
├── templates/                # Camada VIEW (Jinja2 Templates)
│   ├── base.html             # Layout padrão com navegação e alertas
│   ├── index.html            # Landing page informativa
│   ├── login.html            # Tela de autenticação
│   ├── cadastro.html         # Criação de conta
│   ├── colecao.html          # Dashboard com cards e filtros
│   ├── novo_item.html        # Formulário + busca na API
│   ├── editar_item.html      # Edição de dados
│   ├── detalhes.html         # Progresso, avaliação e listas
│   └── listas.html           # Gestão de listas
├── static/
│   └── css/
│       └── style.css         # Tema Dark Aesthetic Geek
├── tests/                    # Suíte de Testes Automatizados
│   ├── conftest.py           # Fixtures e SQLite em memória
│   ├── test_auth.py          # Testes de autenticação e hash
│   ├── test_itens.py         # Testes de regras de negócio
│   ├── test_listas.py        # Testes de listas e N:N
│   ├── test_busca.py         # Testes de filtros e queries
│   └── test_api.py           # Testes com mock da API Google Books
└── deploy/                   # Infraestrutura e Serviços Web
    ├── Dockerfile            # Container Python 3.11-slim
    ├── docker-compose.yml    # Orquestração App + Nginx
    ├── nginx.conf            # Proxy reverso, gzip e rate limiting
    ├── gunicorn.conf.py      # Configuração WSGI com workers
    ├── render.yaml           # Blueprint para deploy gratuito
    ├── backup.sh             # Script de backup diário (Linux)
    ├── backup.ps1            # Script de backup diário (Windows)
    └── systemd/              # Serviço systemd para VPS
```

---

## 📄 Documentação Completa das 3 Disciplinas

Os artefatos completos estão gerados nos arquivos de documentação técnica:
1. **Análise e Projeto de Software:** `Etapa_3_Modelagem_Arquitetura.md` e protótipo interativo `Prototipos_Minha_Estante.html`.
2. **Gestão da Qualidade de Software:** `Etapa_Qualidade_Relatorio_Testes.md`.
3. **Administração de Serviços Web:** `Etapa_Implantacao_Servicos_Web.md`.
