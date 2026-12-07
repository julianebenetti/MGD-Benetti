#!/usr/bin/env bash
# Edita o .env do robô do Facebook SEM abrir editor. Faz cópia de segurança antes e nunca mostra tokens.
#   bash configurar.sh --mostrar                          mostra as configurações (sem segredos)
#   bash configurar.sh CHAVE=valor [CHAVE=valor ...]      troca/cria as chaves
#   bash configurar.sh --ritmo-hora                       preset: 1 post por hora por Página
#   acrescente --reiniciar para reiniciar o robô depois
set -euo pipefail
APP="${APP:-$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd || echo /opt/facebook-post/facebook-post)}"
[ -f "$APP/.env" ] || APP=/opt/facebook-post/facebook-post
ENV="$APP/.env"
[ -f "$ENV" ] || { echo "Não achei $ENV"; exit 1; }
SEGREDO='TOKEN|SECRET|SENHA|PASSWORD|KEY'
PRESET_HORA=("BOT_JANELA=6-23" "BOT_INTERVALO_MIN=60" "BOT_LIMITE_DIA=17" "BOT_MAX_FILA=80" "BOT_VARIACAO_MIN=10")
MOSTRAR=0; REINICIAR=0; PARES=()
for a in "$@"; do
  case "$a" in
    --mostrar) MOSTRAR=1 ;;
    --reiniciar) REINICIAR=1 ;;
    --ritmo-hora) PARES+=("${PRESET_HORA[@]}") ;;
    *=*) PARES+=("$a") ;;
    *) echo "Não entendi: $a"; exit 1 ;;
  esac
done
mostrar() { grep -E '^[A-Z_]+=' "$ENV" | grep -v -E "^[A-Z_]*($SEGREDO)[A-Z_]*=" | grep -E '^(BOT_|FB_GRAPH|FB_LIMITE|FB_ESPERA|TG_CHAT_ID|TG_FONTE|TG_USUARIOS)' || true; }
if [ ${#PARES[@]} -gt 0 ]; then
  BAK="$ENV.bak-$(date +%Y%m%d-%H%M%S)"
  cp -p "$ENV" "$BAK"; chmod 600 "$BAK"
  for par in "${PARES[@]}"; do
    k="${par%%=*}"; v="${par#*=}"
    [[ "$k" =~ ^[A-Z][A-Z0-9_]*$ ]] || { echo "Chave inválida: $k"; exit 1; }
    [[ "$k" =~ ($SEGREDO) ]] && { echo "Por segurança não altero chaves de segredo ($k). Use o nano para isso."; exit 1; }
    [[ "$v" =~ ^[A-Za-z0-9_.,:/+-]*$ ]] || { echo "Valor com caracteres estranhos em $k"; exit 1; }
    case "$k" in
      TG_CHAT_ID|TG_FONTE_CHAT_ID|TG_FONTE_TOPICO) [[ "$v" =~ ^-?[0-9]+$ ]] || { echo "✖ $k precisa ser um NÚMERO (ex.: -1001234567890 ou 0). Você escreveu: $v"; exit 1; } ;;
      BOT_LIMITE_DIA|BOT_LIMITE_MAX|BOT_AUMENTO_DIA|BOT_INTERVALO_MIN|BOT_VARIACAO_MIN|BOT_MAX_FILA|BOT_MAX_POR_PRODUTO|BOT_MAX_TENTATIVAS|BOT_PAUSA_HORAS|FB_ESPERA_COMENTARIO_SEG|FB_ESPERA_VIDEO_SEG) [[ "$v" =~ ^[0-9]+(\.[0-9]+)?$ ]] || { echo "✖ $k precisa ser um número. Você escreveu: $v"; exit 1; } ;;
      BOT_JANELA) [[ "$v" =~ ^[0-9]{1,2}-[0-9]{1,2}$ ]] || { echo "✖ BOT_JANELA precisa ser assim: 6-23. Você escreveu: $v"; exit 1; } ;;
      BOT_ENVIAR|BOT_CONVERTER_SHOPEE|BOT_ENTRADA_MOVER) [[ "$v" =~ ^(sim|nao)$ ]] || { echo "✖ $k aceita só sim ou nao. Você escreveu: $v"; exit 1; } ;;
      BOT_MOVER_POSTADOS) [[ "$v" =~ ^(mover|copiar|nao)$ ]] || { echo "✖ $k aceita só mover, copiar ou nao. Você escreveu: $v"; exit 1; } ;;
    esac
    if grep -q "^$k=" "$ENV"; then sed -i "s|^$k=.*|$k=$v|" "$ENV"; else printf '%s=%s\n' "$k" "$v" >> "$ENV"; fi
    echo "✔ $k=$v"
  done
  chmod 600 "$ENV"
  echo "Cópia de segurança: $BAK"
fi
if [ "$MOSTRAR" = 1 ] || [ ${#PARES[@]} -gt 0 ]; then echo; echo "— configurações atuais (sem segredos) —"; mostrar; fi
if [ "$REINICIAR" = 1 ]; then
  echo; sudo systemctl restart facebook-bot && sleep 2 && journalctl -u facebook-bot -n 2 --no-pager | tail -2
fi
