# Publicar Minha Estante no Render

Este projeto usa Flask e SQLite. O Render executa o servidor na nuvem, então o computador do desenvolvedor não precisa ficar ligado.

## Antes de começar

- O código precisa estar no GitHub e a branch de publicação é `main`.
- Entre em [Render](https://render.com/) e conecte sua conta GitHub.
- **Atenção ao custo:** o SQLite precisa de armazenamento persistente. O plano gratuito do Render não aceita discos persistentes. O Blueprint configura o menor plano pago de web service (`0.5c-512mb`) e um disco de 1 GB. Consulte [os preços atuais](https://render.com/pricing) antes de criar o serviço; o valor do serviço e do disco é cobrado pelo Render.

## Criar o serviço

1. No painel do Render, escolha **New → Blueprint**.
2. Selecione o repositório `Messinho69/MinhaEstante` e a branch `main`.
3. No campo **Blueprint Path**, informe `deploy/render.yaml`.
4. Confira o plano e os recursos apresentados pelo Render. Só confirme a criação se estiver de acordo com a cobrança.
5. O Render vai instalar as dependências, iniciar o Gunicorn e testar a rota `/health`.
6. Aguarde o deploy ficar com status **Live**. O Render exibirá o endereço público `https://minha-estante.onrender.com` (o nome pode variar se já estiver ocupado).

## Variáveis configuradas

O Blueprint configura automaticamente:

- `APP_ENV=production` para ativar as proteções de produção.
- `SECRET_KEY` gerada pelo próprio Render.
- `DATABASE=/var/data/minha_estante.db`, dentro do disco persistente.
- `GOOGLE_BOOKS_API_KEY` como opcional. Se tiver uma chave, informe-a na tela de configuração do Render; sem ela, o cadastro manual continua disponível.

## Atualizações futuras

Com o Auto Deploy ativado, cada commit enviado à branch `main` inicia uma nova publicação. Não é necessário iniciar o Flask pelo terminal nem manter o computador ligado.

## Verificação

Abra o endereço público, crie uma conta de teste, entre, cadastre um item e atualize a página. O item deve continuar lá. A rota `/health` deve responder com status HTTP 200 e `{"status":"ok"}`.

## Observações importantes

- O banco de dados novo começa vazio; não copie bancos locais para o repositório. Para migrar dados antigos, faça backup e planeje uma importação segura.
- Mantenha o repositório privado se ele contiver arquivos de banco ou outros dados de desenvolvimento.
- O disco persistente pertence a uma única instância do serviço; esta configuração mantém uma instância e usa um worker Gunicorn para reduzir conflitos de escrita no SQLite.
