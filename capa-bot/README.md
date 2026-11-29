# capa-bot — capas de Reels "Achei na Shopee" pelo Telegram

Segue o padrão visual documentado (1080×1920, Boogaloo + faixa branca Montserrat ExtraBold, estrelas,
contorno preto, sem overlay, bloco centralizado e 140px acima do centro).

## Como usar (no grupo "Central Post Facebook", tópico "Capas")
- **Vídeo**: o fundo é um frame do vídeo (botão "🖼 Outro frame" troca). O Claude olha o vídeo e sugere 3 textos.
- **Fotos** (várias na mesma mensagem): a **primeira é o fundo**; as demais são prints da Shopee só de contexto.
  Se não parecerem ser do mesmo produto, o bot avisa antes de seguir.
- Escolha uma opção, ou mande **3 linhas** (faixa / gancho / complemento) com o seu texto.
- Qualquer outra mensagem (ex.: "na verdade ele serve para…") é tratada como correção e gera novas sugestões.
- A capa volta como arquivo PNG (sem compressão), **no mesmo tópico**.
- `/id` em qualquer chat/tópico mostra o id do grupo e do tópico.

## Instalar no VPS da Hostinger
```bash
git clone -b claude/sweet-feynman-091l4k https://github.com/julianebenetti/MGD-Benetti.git
cd MGD-Benetti/capa-bot && bash instalar.sh
nano /opt/capa-bot/.env          # preencha (veja abaixo)
systemctl restart capa-bot && journalctl -u capa-bot -f
```

## Colocar o robô no grupo (passo a passo)
1. **Criar um bot novo** no @BotFather: `/newbot` (ex.: "Capas Benetti"). Dois programas não podem usar o
   mesmo token ao mesmo tempo, então **não reuse o token do "Robô Facebook"**. Copie o token para `TELEGRAM_BOT_TOKEN`.
2. **Desligar o modo privacidade** (senão o bot não enxerga vídeos/fotos no grupo):
   @BotFather → `/mybots` → o bot → *Bot Settings* → *Group Privacy* → **Turn off**.
   Faça isso **antes** de adicionar ao grupo (se já adicionou, remova e adicione de novo).
3. **Criar o tópico "Capas"** no grupo e **adicionar o bot** ao grupo (como membro; se preferir, como admin).
4. Mande `/id` dentro do tópico "Capas": o bot responde `chat id: -100… · tópico: N`.
   Coloque no `.env`: `ALLOWED_CHAT_IDS=-100…` e `CAPA_THREAD_ID=N`, e rode `systemctl restart capa-bot`.
5. Teste: mande um vídeo no tópico "Capas".

O bot só responde no tópico configurado, então não interfere nos tópicos Entrada / Postados / BBC / VIP / VEA.
Sem `CAPA_THREAD_ID`, ele responde em todos os tópicos do grupo.

## Ajustar o visual
Constantes no topo de `cover.py` (tamanhos, espaçamentos, cores). Fontes em `fonts/` (licença OFL).
Limite do Telegram: bots só baixam arquivos de até 20 MB.
