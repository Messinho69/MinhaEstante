# Roteiro de publicação (Etapa 7)

Máquina virtual Linux (Debian 12 ou Ubuntu Server 22.04+), com rede em modo **bridge** (ou
NAT com redirecionamento das portas 443 e 22) para que outros computadores do laboratório
acessem. Arquitetura: navegador → **nginx** (HTTPS, porta 443) → socket Unix → **gunicorn** →
Flask → SQLite.

## 1. Preparar a máquina
```bash
sudo apt update && sudo apt install -y python3 python3-venv nginx nftables openssl git
sudo useradd --system --create-home --home-dir /opt/hqs --shell /usr/sbin/nologin hqs
sudo usermod -aG hqs www-data              # o nginx precisa ler o socket do gunicorn
sudo mkdir -p /var/lib/hqs /var/backups/hqs /etc/hqs /etc/ssl/hqs
sudo chown hqs:hqs /var/lib/hqs /var/backups/hqs && sudo chmod 700 /var/lib/hqs /var/backups/hqs
```

## 2. Instalar a aplicação
```bash
sudo -u hqs git clone <repositório> /opt/hqs        # ou descompacte o zip do projeto em /opt/hqs
sudo -u hqs python3 -m venv /opt/hqs/venv
sudo -u hqs /opt/hqs/venv/bin/pip install -r /opt/hqs/requirements.txt
sudo cp /opt/hqs/deploy/hqs.env.example /etc/hqs/hqs.env
sudo nano /etc/hqs/hqs.env                           # coloque a SECRET_KEY (instruções no arquivo)
sudo chown root:hqs /etc/hqs/hqs.env && sudo chmod 640 /etc/hqs/hqs.env
sudo cp /opt/hqs/deploy/hqs.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now hqs
systemctl status hqs                                  # deve estar "active (running)"
```

## 3. Certificado e nginx
Certificado autoassinado para o laboratório (em produção real, use Let's Encrypt):
```bash
sudo openssl req -x509 -nodes -newkey rsa:2048 -days 90 \
  -keyout /etc/ssl/hqs/hqs.key -out /etc/ssl/hqs/hqs.crt -subj "/CN=hqs.lab.local" \
  -addext "subjectAltName=DNS:hqs.lab.local"
sudo chmod 600 /etc/ssl/hqs/hqs.key
sudo cp /opt/hqs/deploy/nginx-hqs.conf /etc/nginx/sites-available/hqs
sudo ln -s /etc/nginx/sites-available/hqs /etc/nginx/sites-enabled/hqs
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

## 4. Nome (DNS) e firewall
- Com DNS do laboratório: peça um registro A `hqs.lab.local` → IP da VM.
- Sem DNS: em cada computador de teste, acrescente `IP_DA_VM  hqs.lab.local` ao arquivo `hosts`
  (`/etc/hosts` no Linux/macOS; `C:\Windows\System32\drivers\etc\hosts` no Windows).
- Firewall (só 22, 80 e 443): `sudo nft -f /opt/hqs/deploy/firewall.nft`. Confira com
  `sudo nft list ruleset`; para manter após reiniciar, copie para `/etc/nftables.conf` e rode
  `sudo systemctl enable --now nftables`. **Teste o SSH em outra janela antes de fechar a sessão.**

## 5. Backup diário (RNF05)
```bash
sudo cp /opt/hqs/deploy/backup.service /opt/hqs/deploy/backup.timer /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now backup.timer
sudo systemctl start backup.service && ls -l /var/backups/hqs     # gera a primeira cópia agora
```
Restauração (com o serviço parado):
```bash
sudo systemctl stop hqs
sudo -u hqs /opt/hqs/venv/bin/python /opt/hqs/deploy/restaurar.py /var/backups/hqs/ARQUIVO.db --banco /var/lib/hqs/hqs.db
sudo systemctl start hqs
```

## 6. Testar a comunicação (de OUTRO computador do laboratório)
```bash
bash verificar_rede.sh hqs.lab.local        # o script está em deploy/
```
Além do script, abra `https://hqs.lab.local` no navegador (aceite o aviso do certificado
autoassinado), faça cadastro, cadastre um item e confirme que aparece após recarregar.
Logs: `journalctl -u hqs -f` (aplicação), `/var/log/nginx/hqs.access.log` e `hqs.error.log`.

## Problemas comuns
| Sintoma | Causa provável | O que fazer |
|---|---|---|
| 502 Bad Gateway | gunicorn parado ou nginx sem acesso ao socket | `systemctl status hqs`; confirme `usermod -aG hqs www-data` e reinicie o nginx |
| `hqs` não sobe e cita SECRET_KEY | chave ausente ou menor que 16 caracteres | corrija `/etc/hqs/hqs.env` |
| Login não "gruda" | acesso por `http://` com cookie Secure | use sempre `https://` |
| Todos os acessos aparecem com o mesmo IP | `PROXY_HOPS` ausente | `PROXY_HOPS=1` em `/etc/hqs/hqs.env` |
| Outro computador não acessa | firewall ou rede da VM | `sudo nft list ruleset`; use bridge; ping e `curl -k` a partir da própria VM |
