# Publicar Minha Estante gratuitamente no PythonAnywhere

Este roteiro publica a versão Flask do Minha Estante no plano Beginner gratuito do PythonAnywhere. O sistema continua usando SQLite; não é necessário migrar para PostgreSQL.

## Limitações do plano gratuito

- 1 aplicação web, 1 worker e 2 consoles.
- 512 MiB de armazenamento para código, ambiente virtual e banco.
- A aplicação web gratuita expira após 1 mês se não for renovada manualmente no painel.
- O acesso de saída à internet é limitado a uma lista de sites permitidos. O domínio `googleapis.com` está na lista oficial, então a integração Google Books deve conseguir fazer consultas.
- Não há MySQL nem tarefas agendadas para novas contas gratuitas criadas a partir de 15/01/2026.

Consulte os limites atuais antes de publicar: https://help.pythonanywhere.com/pages/FreeAccountsFeatures/

## 1. Criar a conta e enviar o projeto

1. Crie uma conta Beginner gratuita em https://www.pythonanywhere.com/
2. Entre no painel e abra **Consoles**.
3. Inicie um console **Bash**.
4. Clone o repositório:

```bash
cd ~
git clone https://github.com/Messinho69/MinhaEstante.git
cd ~/MinhaEstante
```

Se o repositório já existir na sua conta, atualize-o em vez de cloná-lo novamente:

```bash
cd ~/MinhaEstante
git pull origin main
```

## 2. Criar o ambiente Python e instalar dependências

Use Python 3.13 tanto no ambiente virtual quanto na configuração da aplicação web:

```bash
mkvirtualenv --python=/usr/bin/python3.13 minha-estante-venv
pip install -r ~/MinhaEstante/requirements.txt
```

Se o comando informar que o ambiente já existe, ative-o com:

```bash
workon minha-estante-venv
pip install -r ~/MinhaEstante/requirements.txt
```

## 3. Criar a aplicação web

1. Abra a aba **Web** no painel.
2. Clique em **Add a new web app**.
3. Confirme o domínio gratuito `SEU-USUARIO.pythonanywhere.com`.
4. Escolha **Manual configuration** (não escolha o assistente Flask).
5. Selecione **Python 3.13**.
6. Na seção **Virtualenv**, informe `/home/SEU-USUARIO/.virtualenvs/minha-estante-venv` (substitua `SEU-USUARIO` pelo seu usuário real do PythonAnywhere).
7. Na seção **Code**, defina o diretório do projeto como `/home/SEU-USUARIO/MinhaEstante`, se o painel solicitar.

## 4. Configurar o arquivo WSGI

Na aba **Web**, clique no link do arquivo WSGI. Apague o conteúdo de exemplo e cole o código abaixo, substituindo os três campos indicados:

```python
import os
import sys

# Substitua SEU-USUARIO pelo nome da sua conta PythonAnywhere.
PROJECT_HOME = "/home/SEU-USUARIO/MinhaEstante"
if PROJECT_HOME not in sys.path:
    sys.path.insert(0, PROJECT_HOME)

# Configuração de produção.
os.environ["APP_ENV"] = "production"

# O banco fica FORA da pasta do GitHub para começar vazio e não usar
# por engano nenhum banco de desenvolvimento que esteja no repositório.
os.environ["DATABASE"] = "/home/SEU-USUARIO/data/minha_estante.db"

# Gere uma chave com o comando indicado no passo 5 e cole o resultado aqui.
os.environ["SECRET_KEY"] = "COLE_AQUI_A_CHAVE_GERADA"

# Opcional: se tiver uma chave da Google Books API, descomente e informe-a.
# os.environ["GOOGLE_BOOKS_API_KEY"] = "SUA_CHAVE_GOOGLE_BOOKS"

from app import create_app

application = create_app()
```

O código cria automaticamente a pasta `data` e o banco SQLite na primeira inicialização. O arquivo WSGI é uma configuração da sua conta e não deve ser enviado ao GitHub com a chave secreta.

## 5. Gerar e configurar a chave secreta

No console Bash, execute:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Copie o texto gerado e substitua `COLE_AQUI_A_CHAVE_GERADA` no arquivo WSGI. Não publique essa chave no GitHub nem a envie em mensagens.

## 6. Recarregar e testar

1. Salve o arquivo WSGI.
2. Volte à aba **Web** e clique em **Reload**.
3. Abra `https://SEU-USUARIO.pythonanywhere.com/`.
4. Teste cadastro, login, criação de um item, edição, listas e logout.
5. Abra `https://SEU-USUARIO.pythonanywhere.com/health`; a resposta esperada é `{"status":"ok"}`.

O banco usado nessa hospedagem é novo e começa vazio. Não copie os bancos locais para o servidor sem antes decidir quais dados devem ser migrados e fazer um backup.

## 7. Atualizar o site quando houver mudanças no GitHub

No console Bash:

```bash
cd ~/MinhaEstante
git pull origin main
workon minha-estante-venv
pip install -r requirements.txt
```

Depois, na aba **Web**, clique em **Reload**.

## 8. Renovar a aplicação gratuita

A aplicação gratuita tem validade de um mês por vez. Entre no painel antes do vencimento, abra **Web** e use o botão para estender a validade da aplicação por mais um mês (o texto do botão pode aparecer como **Run until 1 month from today**). Sem essa renovação, o site pode parar de funcionar até que seja reativado.

## Observações

- O computador pessoal não precisa ficar ligado: a aplicação roda nos servidores do PythonAnywhere.
- O plano gratuito é adequado para demonstração e uso leve, mas os limites de armazenamento e desempenho não são indicados para muitos usuários simultâneos.
- O repositório contém arquivos de banco SQLite versionados de desenvolvimento. A configuração deste roteiro usa `/home/SEU-USUARIO/data/minha_estante.db`, fora da pasta do projeto, para não usar esses arquivos. Não compartilhe os bancos de desenvolvimento publicamente; se eles contiverem dados pessoais, revise a visibilidade do repositório e planeje a remoção segura do histórico.
- A lista de domínios permitidos pode mudar. Confira https://www.pythonanywhere.com/whitelist/ se uma integração externa falhar.
