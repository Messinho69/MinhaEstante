#!/usr/bin/env bash
# Testes de comunicação pela rede (Etapa 7). Rode de OUTRA máquina do laboratório:
#   bash verificar_rede.sh hqs.lab.local
# Usa curl -k porque o certificado do laboratório é autoassinado.
HOST="${1:?informe o nome ou IP do servidor}"
ok=0; falha=0
confere() {  # descrição, comando que deve dar certo
  if eval "$2" >/dev/null 2>&1; then echo "OK    $1"; ok=$((ok+1)); else echo "FALHA $1"; falha=$((falha+1)); fi
}
confere "DNS/hosts resolve $HOST"                      "getent hosts $HOST"
confere "porta 443 aberta"                             "timeout 5 bash -c '</dev/tcp/$HOST/443'"
confere "porta 80 aberta"                              "timeout 5 bash -c '</dev/tcp/$HOST/80'"
confere "porta 8000 (gunicorn) NÃO exposta"            "! timeout 3 bash -c '</dev/tcp/$HOST/8000'"
confere "HTTP redireciona para HTTPS (301)"            "curl -s -o /dev/null -w '%{http_code} %{redirect_url}' http://$HOST/ | grep -q '^301 https://'"
confere "HTTPS responde 200 na página inicial"         "[ \"\$(curl -ks -o /dev/null -w '%{http_code}' https://$HOST/)\" = 200 ]"
confere "TLS 1.2 ou superior"                          "curl -ks --tlsv1.2 -o /dev/null https://$HOST/"
confere "cabeçalho HSTS presente"                      "curl -ksI https://$HOST/ | grep -qi '^strict-transport-security'"
confere "cabeçalho Content-Security-Policy presente"   "curl -ksI https://$HOST/ | grep -qi '^content-security-policy'"
confere "versão do nginx não é anunciada"              "! curl -ksI https://$HOST/ | grep -i '^server:' | grep -q '/'"
confere "cookie de sessão com Secure"                  "curl -ks -D - -o /dev/null https://$HOST/entrar | grep -i '^set-cookie' | grep -qi 'secure'"
confere "arquivo estático carrega (CSS)"               "[ \"\$(curl -ks -o /dev/null -w '%{http_code}' https://$HOST/static/style.css)\" = 200 ]"
confere "página inexistente dá 404 sem rastreio"       "[ \"\$(curl -ks -o /tmp/hqs404 -w '%{http_code}' https://$HOST/nao-existe)\" = 404 ] && ! grep -qi traceback /tmp/hqs404"
confere "rota privada sem login redireciona (302)"     "[ \"\$(curl -ks -o /dev/null -w '%{http_code}' https://$HOST/acervo)\" = 302 ]"
echo; echo "Resumo: $ok ok, $falha falha(s)"
[ "$falha" -eq 0 ]
