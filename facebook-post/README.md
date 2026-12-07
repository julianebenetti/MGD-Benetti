# 📘 Robô de postagem na Página do Facebook

Posta **uma foto de produto na Página**, com o **link na legenda**, e depois escreve o **link no 1º comentário**.
Usa a Graph API oficial da Meta (só funciona em **Página**, não em perfil pessoal).

> Por padrão o robô **não envia nada** (modo teste). Só posta de verdade com `--enviar`.

## Como funciona
1. Você (ou outro robô) coloca os produtos na `fila.json`: nome, imagem (arquivo ou URL) e link.
2. O robô pega o próximo da fila, posta a foto, espera ~20 s e comenta o link.
3. Ele anota no `estado.json` o que já postou (não repete) e respeita o limite diário (`FB_LIMITE_DIA`, padrão 3).

`fila.json` (veja `fila.exemplo.json`):
```json
[{"id": "p1", "produto": "Nome do produto", "imagem": "imagens/p1.jpg", "link": "https://..."}]
```
Opcional por item: `"legenda"` e `"comentario"` próprios (senão usa os modelos do `.env`).

## Instalar no VPS
1. Copie a pasta `facebook-post/` para o VPS (Python 3, sem instalar nada extra).
2. `cp .env.example .env` e preencha `FB_PAGE_ID` e `FB_PAGE_TOKEN`.
3. Teste o acesso (não posta): `python3 facebook_post.py --testar-token`
4. Veja o que postaria (não envia): `python3 facebook_post.py`
5. Poste de verdade: `python3 facebook_post.py --enviar`

Para postar sozinho em horários (ex.: 10h, 15h e 20h), no `crontab -e`:
```
0 10,15,20 * * * cd /caminho/facebook-post && python3 facebook_post.py --enviar >> robo.log 2>&1
```

## Como conseguir o token da Página (uma vez só)
Os nomes das telas da Meta mudam; confirme na documentação oficial (developers.facebook.com).
1. No **app da Meta** que você já usa (o do Instagram), adicione o caso de uso para **Páginas** com as permissões
   `pages_manage_posts`, `pages_manage_engagement`, `pages_read_engagement` e `pages_show_list`.
2. No **Explorador da Graph API**, gere um token de usuário com essas permissões, escolhendo a sua Página.
3. Troque-o por um token de **longa duração** e peça `GET /me/accounts` para obter o **token da Página** (e o ID dela).
4. Guarde só no `.env` do VPS. **Nunca** cole o token em chat, e-mail ou GitHub.
5. Com o app em modo **Desenvolvimento** e você como admin do app e da Página, deve funcionar sem App Review.

## Cuidados
- Comece com **2 a 5 posts por dia**, variando imagem e legenda. Conteúdo repetitivo ou copiado perde alcance.
- Prefira imagem própria (a do Gemini com texto seu) em vez de imagem copiada de outro site.
- Mantenha a linha de **divulgação de afiliado** na legenda.
- Se a Meta aposentar a versão da API (`FB_GRAPH_VERSION`), atualize no `.env`.

---

# 🤖 Bot do Telegram: uma aba por Página

Você manda **uma foto com o nome do produto e o link na legenda** numa aba do Telegram; o bot enfileira, posta na Página
certa (foto + link na legenda + link no 1º comentário) e avisa na própria aba. Limites por Página (padrão: 3 posts/dia,
2 h de intervalo, só entre 8h e 22h, fila de até 30, 3 tentativas, pausa de 6 h se a Meta pedir calma).

**Começa em MODO TESTE:** não posta nada de verdade até você colocar `BOT_ENVIAR=sim` no `.env`.

## Passo a passo (uma vez só)
1. **Tokens das Páginas:** gere o token do usuário do sistema (Gerenciador de Negócios), coloque em `FB_SYSTEM_TOKEN` no `.env`
   e rode `node obter-tokens-paginas.js`. Ele cria o `paginas.json` (permissão 600). Depois apague `FB_SYSTEM_TOKEN` do `.env`.
2. **Bot do Telegram:** no @BotFather mande `/newbot`, escolha nome e usuário, e coloque o token em `TG_BOT_TOKEN` no `.env`.
   Ainda no @BotFather: `/setprivacy` → escolha o bot → **Disable** (assim ele enxerga as fotos nas abas).
3. **Grupo:** crie um grupo, ative **Tópicos** (Editar grupo → Tópicos), crie 3 abas (uma por Página/nicho) e **adicione o bot como administrador**.
4. **ID do grupo:** escreva qualquer coisa no grupo e rode `python3 bot_telegram.py --descobrir-chat`. Coloque o número em `TG_CHAT_ID`.
5. **Ligar o bot:** `sudo bash instalar-servico.sh` (reinicia sozinho; logs: `journalctl -u facebook-bot -f`).
6. **Ligar cada aba a uma Página:** dentro de cada aba, mande `/aqui bbc`, `/aqui vea` ou `/aqui vip`.
7. **Testar:** mande uma foto com legenda `Nome do produto` + link. No modo teste ele responde "🧪 Eu postaria agora...".
8. **Valendo:** quando estiver satisfeita, `BOT_ENVIAR=sim` no `.env` e `sudo systemctl restart facebook-bot`.

## Comandos (em qualquer aba)
`/comandos` · `/fixar` · `/arquivar` · `/fonte` · `/fila` · `/postados` · `/desempenho` · `/pausar` · `/retomar` · `/limpar sim` · `/status` · `/ajuda` · `/aqui bbc|vea|vip`

## Por Página (opcional)
Copie `config-bot.exemplo.json` para `config-bot.json` e ajuste `limite_dia`, `intervalo_min` e, se quiser, `legenda`/`comentario`
próprios (use `{produto}` e `{link}`; `\n` quebra linha).

## Cuidados
- Não mande o **mesmo produto** para as 3 Páginas; a Meta trata conteúdo repetido como spam. Nichos separados ajudam.
- Se o bot avisar "A Meta pediu calma 3 vezes", pare e veja o status da Página no Facebook antes de `/retomar`.

---

## 🎬 Vídeos
Mande um **vídeo** (até **20 MB**, limite do Telegram para bots) com a legenda `Nome do produto` + link, igual à foto. O robô posta em
`/{página}/videos` e comenta o link no vídeo (tenta 2 vezes, porque o vídeo demora a processar). Acima de 20 MB ele avisa e não enfileira.

## 🔗 Link rastreável (Shopee)
Se o link for da Shopee (curto `s.shopee.com.br` ou completo), o robô **acha o produto, lê o nome oficial e gera o seu link de afiliado
com sub-ID** no padrão do robô da Shopee Vídeo: `facebook` + sigla da Página + nome breve, em partes separadas
(ex.: `facebook-vea-MacaquinhoCaneladoFe`; o relatório da Shopee junta com `-`). Repetição na mesma Página ganha `V2`, `V3`...
- Sem nome na legenda, a legenda usa o **nome oficial do produto**.
- Se a Shopee falhar, o post segue com o link original e o robô avisa **"SEM rastreio"**.
- Links de outras lojas (Mercado Livre etc.) vão como vieram.
- As chaves vêm do `.env` do robô da Shopee Vídeo (`SHOPEE_ENV`), só leitura. `BOT_CONVERTER_SHOPEE=nao` desliga.

## 📈 Mais posts por dia
Edite no `.env` e reinicie (`sudo systemctl restart facebook-bot`):
- `BOT_LIMITE_DIA` (posts por Página por dia) e `BOT_INTERVALO_MIN` (minutos entre posts). Com a janela 8h–22h (14 h),
  intervalo de 60 min permite até 14 posts/dia por Página; 90 min, até 9.
- **Aquecimento** (recomendado): `BOT_LIMITE_DIA=5`, `BOT_AUMENTO_DIA=1`, `BOT_LIMITE_MAX=12` começa em 5 e sobe 1 por dia até 12.
- Por Página, no `config-bot.json`: `limite_dia`, `limite_max`, `aumento_dia`, `intervalo_min`.
Quanto mais posts, mais atenção ao **alcance**: a Meta reduz a entrega de conteúdo repetitivo. Se o alcance cair, baixe o limite.

## 📜 Como saber o que já foi postado
- **`/postados`** (na aba da Página; ou no Geral para todas): lista os últimos 10 (`/postados 20` para mais) com hora, nome, sub-ID e o link do post.
- **Reação na foto/vídeo que você mandou:** 👀 na fila · 👍 postado · 👎 falhou. Fila cancelada com `/limpar sim` tira a reação.
- A confirmação "✅ Postado" e os avisos vêm como **resposta à própria foto/vídeo**.
- O histórico completo fica em `dados.json` (não vai para o GitHub).

## 📅 Histórico na agenda (aba Postados)
O bot grava `publico/postados.json` a cada mudança (produto, sub-ID, link, link do post, status; **sem tokens**). A agenda lê esse arquivo
na aba **📜 Postados**, com filtro por Página e por status (Postados / Na fila / Falhou). Para isso funcionar a agenda precisa estar no
mesmo endereço do VPS: veja `pauta-vps/README.md`.

## 📈 Desempenho (/desempenho)
Precisa do token com `read_insights` (o `obter-tokens-paginas.js` avisa). `/desempenho` (ou `/desempenho 10`) mede os últimos posts de verdade:
**alcance** (tenta `post_impressions_unique`, depois `post_media_view`, depois `post_impressions`), reações, comentários e compartilhamentos.
O que a Meta não entregar aparece como `—`. O resultado também vai para a aba **Postados** da agenda. Vendas: relatório da Shopee, filtrando `facebook-`.

## ✍️ Variações de legenda e comentário
Cada post usa uma legenda e um 1º comentário **sorteados** de uma lista (7 legendas e 5 comentários prontos), **sem repetir o último usado na mesma Página**.
Todos os modelos têm o aviso de link de afiliado. Para ter os seus, use `legendas` e `comentarios` por Página no `config-bot.json`
(veja `config-bot.exemplo.json`; `{produto}` e `{link}` são preenchidos sozinhos). Dica: escreva o nome do produto e **uma frase sua** na legenda
da foto; ela entra no lugar de `{produto}` e deixa cada post diferente.

## 🛍️ Estilo vitrine (descrição + nota e vendas + "Link aqui 👇" + hashtags)
As primeiras legendas da lista seguem este formato (inspirado em páginas de achadinhos; só o formato, nunca o texto nem a imagem de outra pessoa):
```
Achei na Shopee: <o que você escreveu na legenda da foto> 😍
Nota 4,7 ⭐ e mais de 52 mil vendidos          <- vem da Shopee; some se a nota for < 4 ou as vendas < 100

👉 Link aqui 👇
<seu link de afiliado>

#achadinhosshopee #palavras-do-nome-do-produto #as-da-sua-Página

⚠️ Link de afiliado. Preço e estoque podem mudar.
```
O comentário é `Compre aqui 👇` + link. **A descrição é você quem escreve** na legenda da foto (medidas, cores, para que serve). O robô não inventa características.
As hashtags saem do **nome oficial** do produto + as da Página (`hashtags` no `config-bot.json`).

## ⏱️ Uma postagem por hora
No `.env`: `BOT_JANELA=6-23`, `BOT_INTERVALO_MIN=60`, `BOT_LIMITE_DIA=17`, `BOT_MAX_FILA=80`. Cada Página posta até 1 item por hora (mais uma folga
aleatória de 0 a `BOT_VARIACAO_MIN` minutos). 17 horas x 3 Páginas = até 51 posts por dia. Para isso funcionar, a fila precisa ter produtos: mande vários de uma vez.
As proteções continuam: se a Meta pedir calma o robô pausa a Página, e 3 pausas seguidas param tudo até `/retomar`.

## 📁 Aba "Postados" no Telegram
Crie no grupo uma aba chamada **Postados** e mande nela `/aqui postados`. Daí em diante, cada foto/vídeo que o robô posta no Facebook é **copiado para essa aba**
com a Página, a hora, o nome do produto, o sub-ID e o link do post, e (modo `mover`, o padrão) **some da aba da Página**, que fica só com o que ainda vai sair.
O Telegram não tem "mover" para bots: o robô copia e apaga o original (ele precisa ser administrador com permissão de apagar mensagens).
`BOT_MOVER_POSTADOS=copiar` mantém o original; `nao` desliga. Se a cópia falhar, o original **nunca** é apagado.
O que já estava postado antes de criar a aba não é movido.

## 📥 Aba Entrada: o robô escolhe a Página
Crie uma aba **Entrada** no grupo e mande nela `/aqui entrada`. Mande ali o vídeo (ou foto) com o link: o robô descobre o produto na Shopee, escolhe a Página
pelo **nome oficial** (palavras do nicho; vence quem tiver mais palavras) e avisa *"→ Vem Economizar Achadinhos [palavra: macaquinho]"*. Sem nenhuma palavra de nicho,
vai para a Página marcada como **resto** (`"resto": true` no `config-bot.json`; por padrão a VIP). O sub-ID já sai com a sigla da Página escolhida.
- **Errou?** Responda (deslizar → responder) à foto/vídeo e mande `/mudar vea` (ou `bbc`, `vip`). O link é refeito com o sub-ID da Página nova.
- **Ajustar as palavras:** `"palavras": [...]` por Página no `config-bot.json` (substitui a lista padrão daquela Página).
- Se a Shopee estiver fora do ar, ele usa o nome que você digitou na legenda e avisa que o link ficou SEM rastreio.

## 📡 Ler a aba Envios da Shopee Vídeo (sem postar em dois lugares)
Coloque o bot do Facebook no grupo da Shopee Vídeo (privacidade desligada) e preencha `TG_FONTE_CHAT_ID` e `TG_FONTE_TOPICO` (aba **Envios**) no `.env`.
Cada vídeo com link que **você** manda na Envios é copiado para a aba Entrada e segue o fluxo acima. O robô só **lê** o grupo da Shopee: não apaga, não responde.
**Limitação do Telegram:** bot não enxerga mensagens de outro bot, então o que o robô da Shopee Vídeo posta (Editados, Agendas) não é lido; só o que você manda.
Vídeo continua com o limite de 20 MB.

## 📚 Guia de comandos dentro do Telegram
- **`/comandos`** (ou `/ajuda`): o bot manda o guia completo (2 mensagens) na aba onde você pedir.
- **`/fixar`**: posta o guia na aba **Geral** e **fixa** lá (o bot precisa da permissão "Fixar mensagens").
- Ao digitar **`/`** o Telegram mostra o menu de comandos com a explicação de cada um (o robô cadastra o menu ao ligar).

## 📁 Arquivar o que já foi postado (/arquivar)
Depois de criar a aba Postados (`/aqui postados`), mande **`/arquivar`** nela: o robô leva para lá, **15 por vez** (`/arquivar 30` para mais), tudo que ele já postou e ainda está na aba da Página,
com Página, hora, sub-ID e link do post, e tira o original da aba da Página. Mande de novo até aparecer "Terminou". Se a mensagem original não existir mais, o item é marcado como
indisponível e o original nunca é apagado. **Não** move posts feitos à mão no Facebook nem itens de teste, porque o robô não os registrou.

## 🔀 Da Entrada para a aba da Página
Depois de classificar, o robô **copia o vídeo/foto para a aba da Página escolhida** (com o "Na fila" grudado nele) e **apaga da Entrada**, onde fica só uma linha
`➡️ Benetti Best Choice [palavra: cozinha] · produto`. O `/mudar` também leva o item para a aba da outra Página. Precisa da aba da Página ligada com `/aqui bbc` etc.
Se a cópia falhar, o original **não** é apagado. `BOT_ENTRADA_MOVER=nao` mantém tudo na Entrada.

## 🔎 Achar o ID da aba Envios da Shopee Vídeo
O robô anota no registro cada grupo/aba novo que ele vê (uma vez). Com o bot no grupo da Shopee, mande uma mensagem na aba Envios e rode:
`journalctl -u facebook-bot -n 30 --no-pager | grep "grupo visto"` — aparecem `TG_FONTE_CHAT_ID=` e `TG_FONTE_TOPICO=`.
(`--descobrir-chat` não funciona com o robô ligado, porque ele já consumiu as mensagens.)

## 📡 /fonte: ligar a leitura da aba Envios direto pelo Telegram
Com o bot no grupo da Shopee Vídeo, mande **`/fonte` dentro da aba Envios**: o robô guarda o grupo e a aba (sem mexer no `.env`) e passa a copiar para a Entrada os vídeos/fotos com link
que **você** mandar ali. Responde uma vez na própria aba, e depois só lê. `/fonte desligar` para. Vale depois de reiniciar. Os `TG_FONTE_*` do `.env` continuam valendo se não houver `/fonte`.
Se o robô da Shopee reagir ao comando `/fonte` (por exemplo, "comando desconhecido"), apague a mensagem; não afeta nada.

## 🎞️ Estoque de vídeos (aba Estoque da agenda)
O robô grava em `publico/postados.json` o ritmo e a fila de cada Página (`ritmo`: pendentes, capacidade por dia, limite, intervalo, janela, pausada). A agenda (no VPS) calcula:
- **Fila dura até** = hoje + ceil(vídeos na fila ÷ capacidade por dia) - 1. A capacidade por dia é `min(BOT_LIMITE_DIA, janela em minutos ÷ (intervalo + folga média))`.
- **Montar mais até** = fim da fila - dias de antecedência (padrão 2).
- **Faltam** = capacidade × dias a cobrir (padrão 7) - vídeos na fila.
- Um aviso vermelho aparece na tela **Hoje** quando uma Página tem 2 dias de fila ou menos.
É uma conta aproximada (o máximo que o robô consegue postar). Se a Página pausar, a fila dura mais.

## 🎬 Vários vídeos do mesmo produto
O robô identifica **o arquivo** (a identidade que o Telegram dá a cada vídeo/foto, igual mesmo se você reenviar ou encaminhar), e não o link. Assim:
- **Outro vídeo do mesmo produto entra na fila**, com sub-ID próprio (`...V2`, `...V3`), o que separa as vendas de cada vídeo no relatório da Shopee. O robô avisa "arquivo diferente".
- **O mesmo vídeo reenviado é barrado** ("Esse mesmo vídeo já foi enviado").
- Limite por Página de **vídeos/fotos do mesmo produto** na fila + postados nos últimos 7 dias: `BOT_MAX_POR_PRODUTO` (padrão 5). Passou disso, o robô explica e não enfileira.
- Se o arquivo não trouxer identidade (caso raro), vale a regra antiga: o mesmo link é barrado.
- O ritmo de postagem continua valendo (1 por intervalo por Página), então os vídeos do mesmo produto não saem juntos.
