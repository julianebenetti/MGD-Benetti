# Robô do Shopee Video — Achados Relâmpagos

Robô de Telegram sempre ligado que prepara os vídeos do Shopee Video: vídeo 9:16 com logo,
capa com headline, descrição, 3 hashtags, SEO e 5 links de afiliado (a loja divulgada + 4 de
outros vendedores), com aprovação e agenda.

## Fluxo (tópicos do grupo "Shopee Video Bot")

```
📥 Envios  →  ✅ Editados (sua aprovação)  →  ⏰ Agenda  →  🚀 Postados      (+ 📌 Pendências e 📊 Relatório)
```

**📥 Envios** — mande o vídeo com o link Shopee na legenda. Também vale:
- vários vídeos e depois **um link** (vale para todos);
- **o link antes** e os vídeos depois (até 10 min);
- vários vídeos num **álbum** com o link na legenda de um deles: vale para o álbum todo;
- vídeo sem link: o robô reage com 👀 e em poucos segundos pergunta **em cada vídeo**: responda o vídeo com o link (só ele) ou
  mande um link solto (vale para todos os vídeos sem link). Os outros vídeos não ficam esperando;
- a fila fica gravada: se o robô reiniciar (ex.: numa atualização), ele retoma os vídeos da fila, os que
  esperam link e os agendamentos em andamento;
- o robô prepara 2 vídeos ao mesmo tempo (`VIDEOS_AO_MESMO_TEMPO`): um vídeo com problema não segura os outros;
- se o robô não achar o produto, **responda a mensagem de erro (ou o próprio vídeo) com o link certo**:
  ele refaz o vídeo sem você reenviar nada (vale mesmo depois de o robô reiniciar);
- se o vídeo mostra **outra variação** do produto do link (outra cor, estampa ou modelo), o robô avisa e
  pede: toque **✅ Pode seguir** para usar o mesmo link, ou responda com o link da variação certa.
  O link que você confirma ou reenvia não passa de novo pela conferência da IA.

**Sem IA (20/12)** — os créditos da OpenAI acabaram (erro 429) e a conferência vídeo × anúncio passou a ser feita
pela Ginga antes do envio. Com `USAR_IA=nao` (padrão): vídeo com link da Shopee na legenda segue direto para ✅ Editados,
sem conferência e sem retenção por "diferença" (só retém sem link, link que não é da Shopee ou erro de download/
processamento); vai só o link da legenda (nenhuma loja extra sem conferência); headline = título do produto; legenda
padrão `#publi <título> 👀 …` terminando em `#publi`; o print das variações continua sendo pedido em Editados e vira o
cartão da capa inteiro (sem recorte); a validação antes da Agenda não barra. **`/retidos`** mostra a PRÉVIA dos vídeos
retidos pelo 429 (na ordem de chegada) e só reprocessa ao tocar **✅ Reprocessar** (os que já viraram post ou estão na
fila não entram de novo). Para religar a IA: `USAR_IA=sim` (ou só `IA_CONFERENCIA=sim`) no `.env` e reiniciar.
🎬 Prompts e prints de Oferta Relâmpago continuam dependendo da OpenAI.

**Vídeos da Central Post TikTok** — o bot precisa estar no grupo do TikTok como **administrador**
(sem permissões especiais). Mande **`/brutos`** uma vez dentro do tópico Brutos: a partir daí cada
vídeo novo ali é copiado para 📥 Envios, onde o robô pede o link. Nada é escrito no grupo do TikTok.

Reações: 👌 recebido · ✍ link guardado para a próxima leva · 👍 editado · 🤔 não deu (o robô explica).

**✅ Editados** — capa + vídeo + textos e links. Se houver loja pagando mais, primeiro vem a pergunta da troca. Logo abaixo, o robô pede **o print das variações**:
responda essa mensagem com o print do app/site (a tela com as miniaturas) e ele recorta e monta o
cartão "N Variações Disponíveis" na capa; para produto sem variações, toque em **Sem variações**.
A capa só pode ser aprovada depois disso. Botões **✅ Aprovar capa** · **🔄 Outra headline** ·
**✅ Aprovar legenda** · **📝 Outra legenda** · **✅ Aprovar e agendar** (só com capa e legenda aprovadas) ·
**❌ Descartar**. Trocar a headline pede nova aprovação da capa. **Responda** a mensagem dos textos com
um texto curto para usar uma headline sua, ou com um texto com #hashtags para usar uma legenda sua (já
entra aprovada).
Nos botões, **⬜** = falta aprovar e **✔️ … APROVADA** = já aprovado (tocar de novo não faz nada); o
**🔒 Aprovar e agendar** vira **📅** quando capa e legenda estão aprovadas e **⏳ Agendando…** depois do toque.

Ao **✅ Aprovar e agendar**, o robô junta a capa na abertura do vídeo (`CAPA_SEGUNDOS`, padrão 1 s):
esse vídeo final é o que vai para a Agenda.

**⏰ Agenda** — aprovados com dia e horário. Na hora, o robô manda o vídeo final para a **LiA**
(@Liaautomacao_bot), toca em **Publicar** no resumo dela e move o post para 🚀 Postados. Se algo
falhar, ele avisa na Agenda com os botões **📤 Enviar à LiA** (tentar de novo) e **✅ Postei**.
Sem a LiA configurada: aviso "⏰ Hora de postar!" e botão **✅ Postei**.

**📌 Pendências** — uma mensagem fixada que o robô mantém atualizada com tudo que espera uma ação sua,
separado por tópico (vídeo sem link, link a corrigir, variação a confirmar, loja a escolher, print das
variações, capa a aprovar, aprovar e agendar, post que não foi para a LiA). Cada item é um link que abre a
mensagem certa. Quando não há nada: "✅ Nada esperando por você". (Para fixar, o bot precisa da permissão
**Fixar mensagens**; sem ela a lista funciona igual, só não fica fixada.)

**📊 Relatório** — todo dia às 22:30 (`RELATORIO_HORA`) o robô manda o resumo do dia: postados (meta,
pela LiA × manual, horário, loja e comissão de cada um), descartados, comissão média e maior dos itens
divulgados, trocas por loja de comissão maior, o que está em Editados/Agenda/Pendências e o gráfico dos
últimos 7 dias. A qualquer hora: **`/relatorio`** (hoje) ou **`/relatorio 10/10`** (outro dia), em
qualquer tópico do grupo.

**📈 Vendas do mês** (dica da comunidade, 12/11) — a API só dá o total de vendas; o robô guarda o total de cada
produto que vê (buscas das ideias e, com `SHOPEE_DATAFEED_URL`, o **datafeed** baixado todo dia a partir das 5h ou com
**`/datafeed`**) e calcula as vendas dos últimos dias (≈ X/mês, a partir de 5 dias de histórico). As ideias passam a
priorizar quem vende mais no mês (1.000+/mês ×1,6; 500+ ×1,3), tiram produto parado (`IDEIAS_MIN_VENDAS_MES`) e, com o
datafeed, ganham a seção **📈 Vendendo agora** (`/sugestoes agora`, `IDEIAS_VENDENDO_AGORA`). Ideias e /vencedores
lembram de olhar o ranking **Em destaque** dos vídeos do produto antes de gravar.

**📦 Pack** (tópico novo, criado pelo `instalar.sh`) — encaminhe o link do produto do pack e os vídeos (~8 s) e
vinhetas (~4 s); o robô junta cada vídeo com a vinheta de outro (sorteio, vinheta antes/depois alternando) para não
ficar igual ao de quem comprou o mesmo pack, e cada um segue o caminho do 📥 Envios (conferência com o anúncio, capa,
✅ Editados). Monta 90 s depois do último vídeo (`PACK_ESPERA`) ou com **`/montar`**. Imagens são ignoradas.
A mensagem "Montei X de Y vídeo(s)" traz o nome do produto e o que ficou de fora. **`/packs`** mostra os packs dos
últimos 15 dias e onde está cada vídeo (Editados, Agenda, postado, recusado ou ❓ sumiu), inclusive os packs antigos
(pelas pastas `downloads/pack_*`), com um botão para montar de novo o que sumiu. Vídeo acima de 20 MB é avisado na
hora (o Telegram não deixa o robô baixar); erro na montagem é avisado com botão 🔁 (antes sumia calado).

**🛍️ Produtos das páginas que você abre** (extensão 1.2, 08/12) — a extensão copia os produtos de qualquer página de lista da Shopee ou do portal de afiliados que você abrir (Ofertas Exclusivas, Oferta Relâmpago, busca, categoria, loja, página inicial), com o nome da página ou da aba escolhida. Nada é pedido à Shopee: só o que a página já carregou. Um minuto depois do último envio, o robô manda em 💡 Ideias **uma lista por página** (ex.: "🛍️ Portal de afiliados: Ofertas Exclusivas"), com os links para a LiA. Sem limite de quantidade; o que já saiu no dia não repete. Página de um produto só manda as avaliações.

**⚡ Oferta Relâmpago** — o robô nunca abre a Shopee. Duas entradas: (1) a extensão do Chrome (`/extensao`, versão 1.2)
copia a lista que a página de Oferta Relâmpago já carregou quando você a abre; (2) prints da tela de Oferta Relâmpago
mandados em 💡 Ideias com a legenda `/relampago` (álbum vale como um pedido). O robô confere cada produto pela API
(comissão ≥ R$ 3, nota, sem suplementos) e manda a lista ⚡ com os links da LiA.

**🧡 Prioridade de campanha** (18/12, ex.: UNO HUB) — **`/prioridade Lumiss, Principia, Beauty Collor`** (marcas
separadas por vírgula): o robô procura pela API (sem abrir a Shopee) os produtos dessas marcas e manda em 💡 Ideias uma
lista por marca ("🛍️ Prioridade Lumiss"), com os links para a LiA, pelas mesmas regras das páginas da extensão. Os
vídeos dessas marcas que você aprovar **passam na frente na ⏰ Agenda**: trocam de horário com o primeiro vídeo comum
que sairia antes (só os dois mudam; a regra do mesmo produto continua), e o `/reorganizar` põe os da prioridade
primeiro. A comparação ignora acento e letra dobrada ("Collor" = "Color"). `/prioridade` mostra a campanha;
`/prioridade fim` desliga.

**💡 Ideias** — todo dia às 7:30 (`IDEIAS_HORA`) e quando você pede **`/sugestoes`** (numa fila só delas; se a
**A lista do dia** (06/11): 🔥 **10 mais buscados** · 🏠 **10 casa e decoração** (nicho novo, em teste) ·
💇 **5 beleza/cabelo** · 🎄 **10 Natal** (de 15/10 a 24/12; fora disso as vagas vão para casa) · 👗 **15 moda** ·
🐾 **5 pet** (tapete higiênico incluído) · 🌱 **5 oportunidades** (teste) · 🪑 **5 móveis** e 🔌 **5 eletrodomésticos**
(teste, desde 11/11) = 70. Nota ≥ 4,7, 100+ vendas, comissão mínima de
R$ 3 por venda (`IDEIAS_COMISSAO_MIN`; desde 15/11), por comissão × vendas com preferência para **comissão extra da loja** quando a API
informa; nada de remédio/antipulgas no pet. `IDEIAS_BUSCADOS`, `IDEIAS_CASA`, `IDEIAS_MOVEIS`, `IDEIAS_ELETRO`, `IDEIAS_BELEZA`, `IDEIAS_NATAL`,
`IDEIAS_MODA`, `IDEIAS_PET`, `IDEIAS_TAPETE` (0: dentro de pet) e `IDEIAS_OPORTUNIDADES` mudam as quantidades.
Pedir na hora: **`/sugestoes`** (tudo) ou só uma parte: `/sugestoes alta|casa|moveis|eletro|beleza|natal|moda|pet|tapete|oportunidades`
(`/sugestoes tapete` traz 5 anúncios só de tapete). Os links para a LiA vêm em **lotes de 20 que juntam seções inteiras**: 10 casa + 10 moda ·
15 mais buscados + 5 beleza · Natal + pet + oportunidades · móveis + eletrodomésticos, cada lote numa mensagem para copiar (sem CSV).
`LIA_LOTES` muda os grupos (ex.: `casa+moda,alta+beleza,natal+pet+oportunidades,moveis+eletro`).
Shopee falhar, o robô avisa e tenta de novo a cada 30 min, até 6 vezes no dia). Primeiro vem
**🔥 Buscas em alta**: os termos mais buscados do dia na Shopee (lista "Buscas em alta" do rodapé da shopee.com.br,
gravada às 07:15 pelo `buscas-alta.js` da AfiliDash na tabela `garimpo_buscas_alta`, lida pelo PostgREST local em
`BUSCAS_ALTA_URL`; sem lista de hoje, usa a mais recente com o aviso "lista de dd/mm"; fora do ar, a seção só não
aparece). Para o **orgânico**, sem piso de comissão: 1 produto por termo (o de mais vendas), com o termo no nome
(sem acento, plural opcional; "Teclado" não traz "Tablet com Teclado"), nota ≥ 4,7, 100+ vendas e com oferta de
afiliado; até 15, na ordem da lista da Shopee; pula termos adultos, suplementos e pod/vape/narguilé.
Depois, pelo menos 15 produtos para gravar, das datas comemorativas dos próximos 90 dias e de **20 nichos** (cozinha, organização,
banheiro, limpeza, decoração, quarto, pet, bebê, beleza, moda, calçados/roupas, tecnologia, casa inteligente,
escritório, fitness, carro, jardim, ferramentas, viagem, festa/presentes), 12 por dia em rodízio, com uma
palavra-chave diferente por dia e no máximo 2 ideias por nicho. Regras do Garimpo: comissão ≥ R$ 9 por venda, nota ≥ 4,7, ≥ 100 vendas, nunca suplementos; sem
produtos já postados/agendados nem sugeridos nos últimos 30 dias, nem o mesmo tipo de produto de outra loja
(ex.: "capa de almofada natal" de lojas diferentes conta como repetido). Essas seções são ordenadas por comissão × vendas. Cada ideia traz preço,
comissão, vendas, nota, a data/categoria e o link do produto para gravar.
Além das 15 principais, até 10 de **💸 Preço acessível** (o que mais gira no Shopee Vídeo): até R$ 60
(`IDEIAS_PRECO_ACESSIVEL`), comissão ≥ R$ 3 por venda (`IDEIAS_COMISSAO_ACESSIVEL`), 500+ vendas, nota ≥ 4,7.
Junto com a lista vêm os **links de afiliado das ideias** para criar os vídeos no app da LiA: um CSV para a
"Planilha CSV" dela (coluna `link`) e mensagens com os links um por linha, em lotes de até 20 (limite do app). O sub_id é `LIA-<data>-<produto>`, e
as vendas desses vídeos aparecem no `/vendas` como "🤖 LiA app". **`/linksideias`** manda de novo os da última lista; **`/linksideias 25/10`** os de um dia; **`/linksideias 40`**
40 ideias dos últimos 30 dias que ainda não saíram em links (confere de novo anúncio ativo, comissão e nada de
suplementos; pula o que já foi postado/agendado).

**🎬 Prompts** — prompts para o YouTube Create (usando a mesma OpenAI do robô), com as regras da Juliane: **até 900
caracteres**; narração feminina em PT-BR (gancho → quebra de objeção → benefício → urgência sem falsa escassez → CTA);
fidelidade visual à imagem do anúncio (com uma linha "Manter exatamente: …" dos detalhes mais arriscados); movimentos
POV suaves; **nenhuma escrita na tela**; benefícios práticos; simples e direto. Objeções quebradas só com dados reais
(nota e vendas do anúncio, e dos **prints do anúncio** que você mandar: medidas, garantia, itens do kit). Mesmo
formato dos prompts da Juliane ("Crie um vídeo POV vertical 9:16… Use a imagem enviada como referência fiel e preserve
<detalhes>… Não adicione textos… Narração feminina em português brasileiro: “…”"). Mande o **link do produto** (e uma
observação, se quiser) — com prints (do anúncio e das **avaliações**: o robô não abre a página da Shopee, então as
avaliações vêm da **extensão AfiliDash Avaliações** — mande `/extensao` no grupo para receber o .zip já
configurado; com ela instalada no Chrome, basta abrir o produto e rolar até as avaliações: ela repassa ao robô o que a
página já carregou, sem fazer pedidos à Shopee — ou de prints / do JSON/CSV da extensão Shopee Reviews Grabber), mande-os em álbum com o link na legenda ou antes do link. Primeiro chegam **4 opções de
narração** (botões 1–4 e 🔄 Outras 4; responder a mensagem pede ajuste; "minha: …" usa uma narração sua); escolhida a
narração, vem o prompt completo com ela intacta. **Responda o prompt** para ajustar. Vídeo barrado por detalhe diferente tem **🎬 Prompt corrigido** em 📥 Envios.

**🏆 Vencedores do Shopee Vídeo** — todo dia às 7:45 (`VENCEDORES_HORA`) em 📊 Relatório, ou com **`/vencedores`**
(`/vencedores 14` = 14 dias): as vendas do canal vídeo dos últimos 7 dias agrupadas por produto (ligadas ao vídeo
do robô pelo produto). **📌 Fixe hoje** = o que mais rendeu; **🔁 Faça mais versões** = os que venderam, com botões
🎬 1, 🎬 2… que montam a nova versão em 🎬 Prompts (4 narrações, outro gancho e outra cena, mesmo produto). O link do
produto vai direto pela API, sem abrir página da Shopee.

**📊 Painel do Shopee Vídeo** — todo dia às 8:05 (`PAINEL_HORA`), fixado em 📊 Relatório, ou com **`/painel`**: os
últimos 30 dias do canal vídeo (pedidos, comissão, R$/pedido, cancelamento), ontem × média de 7 dias, o dia a dia
dos últimos 14 (pedidos pelo vídeo × vídeos registrados: os do robô postados/enviados à LiA + os postados por fora,
registrados com **`/postei 12 04/11`**; `/postei 0 04/11` zera), o que mais vende, horários de compra, alertas e o
último marco do histórico. As **vendas novas** do vídeo chegam em 📊 Relatório assim que aparecem (conferência a cada
30 min, `VENDAS_AVISO_MINUTOS`).

**📈 Levantamento e histórico do Shopee Vídeo** — a cada 3 dias (`ESTUDO_DIAS`), às 8h, comparando com os 3 dias anteriores, o robô avisa em 📊 Relatório
e manda o levantamento só do canal vídeo (pedidos, comissão, cancelamentos, o que vendeu, horários e melhor dia,
comparado com o anterior, e alertas); **`/estudo`** (ou `/estudo 30`) pede na hora. O automático entra no
histórico: **`/historico`** mostra a linha do tempo (marcos, punições, decisões, levantamentos) e **`/nota texto`**
acrescenta um marco. A versão completa está em `HISTORICO_SHOPEE_VIDEO.md`.

**🧩 Vídeo modelo (Gemini)** — mande o vídeo que vendeu ao Gemini, peça o JSON do vídeo e cole o JSON no 🎬 Prompts:
o robô guarda como modelo e, no próximo link de produto (até 15 min) — ou junto com o link, ou respondendo as 4
opções de narração —, faz as narrações e o prompt com a mesma estrutura (cenas, câmera, ritmo, gancho), com o
produto novo idêntico ao anúncio.

**🌱 Oportunidades (teste)** — 5 ideias a mais na lista do dia (ou **`/sugestoes oportunidades`**): a API não diz
quantos afiliados divulgam um produto, então são sinais de pouca concorrência: nota ≥ 4,7, de 100 a 3.000 vendas
e, quando a API informa, comissão extra da loja; da maior comissão para a menor.

**💵 Vendas reais** (relatório de conversões da API de afiliados): o relatório do dia traz os pedidos e a
comissão do dia dos vídeos; **`/vendas`** (últimos 7 dias), **`/vendas hoje`** ou **`/vendas 30`** mostram só as
vendas do **Shopee Vídeo** — pelo campo **Canal = vídeo** da Shopee (o mesmo filtro do relatório do site),
quando a API informa; senão, pelo sub_id dos vídeos do robô e do app da LiA —, por vídeo, pendente × concluída e
cancelados, com uma linha do total de fora; **`/vendas todas`** (ou `/vendas 30 todas`) mostra também as de outros links. A
Shopee pode levar algumas horas para mostrar uma venda, e só deixa consultar de novo depois de 30 segundos.
Os links de fora do robô aparecem um a um (produto, comissão e sub_id). Contam como vídeos do robô também os sub_ids
`SV-…` de links antigos e os `LIA-…` (vídeos do app da LiA). **Aviso de venda nova**: a cada hora
(`VENDAS_AVISO_MINUTOS`) o robô confere as vendas das últimas 48 h e manda em 📊 Relatório as novas, com produto,
comissão e de qual vídeo veio (🎬 robô ou 🤖 app da LiA); por padrão só as do Shopee Vídeo (`VENDAS_AVISO=todas`
avisa também as de outros links, `nao` desliga). Na primeira conferência ele só marca as vendas que já existiam (não avisa as antigas).

**Proteção da conta (Produto Irrelevante):**
- **Quantidade do kit**: quando o título diz "Kit 10", "Jogo 3", "6 unidades", "c/ 4"…, a conferência do vídeo exige
  que ele mostre todas as unidades (um balde num kit de 10 foi punido em 28/10); kit de peças/acessórios de um produto
  só (ex.: parafusadeira 48 peças) precisa mostrar o conjunto completo. Os prompts do 🎬 Prompts pedem as N unidades juntas.
- **`/pausar 25/10 18:30`** (ou só `/pausar`, até **`/retomar`**): nada vai para a LiA; ao fim, os vídeos que ficaram para
  trás ganham novos horários em sequência, com as regras da agenda.
- **`/validaragenda`**: validação rigorosa (6 quadros, mesmo modelo) de todos os posts da Agenda; tira lojas extras que
  não batem e **devolve para Editados** (sai da Agenda, sem horário) o post cujo produto divulgado não bate com o
  vídeo, com as opções: anúncio idêntico, agendar mesmo assim ou descartar.
- **Resumo fixado na Agenda**: os vídeos em ordem de horário, por dia (⏰ agendado · 📤 indo para a LiA · 🤖 LiA
  publicando · ⚠️ precisa de você), atualizado sozinho; `/agenda` manda o resumo de novo no fim do tópico. Cada post da
  Agenda tem **↩️ Voltar p/ Editados**. Ao tocar ✅ Postei / ❌ Descartar, as mensagens daquele vídeo saem da Agenda (se o
Telegram não deixar apagar, viram uma linha curta "✅ postado" sem botões); **`/limparagenda`** tira as que
sobraram de vídeos já resolvidos (o robô precisa ser administrador com a permissão "Apagar mensagens").
- **`LIA_MAX_LINKS`** (padrão 1): quantos links vão para a LiA (o divulgado + os extras de maior comissão). A regra
  da Shopee pune vídeos que divulgam produtos "diferentes, **adicionais** ou não relacionados" ao anúncio vinculado,
  então o padrão é só o link do produto mostrado no vídeo.

## LiA (bot que posta no Shopee Video)

Bot não conversa com bot no Telegram, então o envio sai **pela sua conta** (o que você faria à mão).
O que vai para a LiA:
- o vídeo final (capa na abertura, sem logo: o logo é habilitado direto na Shopee) com `#semcapa #semmarca`
  (a capa é a do robô e a LiA não põe marca d'água). `LOGO_ROBO=sim` volta o logo do robô no vídeo e na capa;
- o link do produto divulgado (`LIA_MAX_LINKS=1`; com mais, do **menor para o maior** comissionamento e o divulgado por último);
- a descrição + hashtags do robô (na LiA, `/opcoes` → Legenda Manual; `LIA_LEGENDA=ia` deixa a LiA escrever);
- `#ia` (vídeo feito por IA: aviso discreto + rótulo de IA na Shopee) ou `#semia` com `LIA_VIDEO_IA=nao`;
- `#postar` (ou `#rascunho` com `LIA_MODO=rascunho`).

Configuração (uma vez):
1. Em **my.telegram.org** → *API development tools*, crie um app (nome e descrição quaisquer) e
   copie **api_id** e **api_hash** para `TELEGRAM_API_ID` e `TELEGRAM_API_HASH` no `.env`.
2. Rode o comando de instalação de novo (instala a biblioteca) e depois, no VPS:
   `cd /opt/shopee-video/shopee-video-automation && .venv/bin/python lia_login.py`
   — digite seu telefone (+55…), o código que chega no seu Telegram e a senha de duas etapas, se tiver.
3. `sudo systemctl restart shopee-video`. O log mostra `LiA: ligada (agenda)`.

**Confirmação da publicação:** tocar em Publicar só põe o vídeo na fila da LiA; quem publica é o
tablet/celular. O post fica **🤖 na LiA** e, a cada 5 minutos, o robô lê a conversa com ela: "Vídeo salvo na
Shopee ✅" → vai para 🚀 Postados com a data/hora dessa mensagem (horário real da postagem); "Não consegui publicar" (ex.: tablet desligado) ou erro ao mandar → **reagendado** no próximo horário
livre da agenda (mesmas regras), com aviso do motivo, e reenviado nesse horário até ser publicado; sem resposta em 2 h (`LIA_ALERTA_HORAS`) → aviso. **`/verificarlia`** confere a conversa
toda pela última tentativa de cada vídeo: se falhou e foi reenviado com sucesso, fica em Postados com a
data/hora real da postagem; se a última tentativa falhou, volta para a Agenda (feito uma vez, sozinho, ao ligar
esta versão).

O login fica em `lia.session`, só no VPS (nunca no GitHub). Ele dá acesso à sua conta: não copie esse
arquivo para lugar nenhum. Para desligar o envio: `LIA_ENVIAR=nao`. Para mandar logo ao aprovar, em vez de
no horário da agenda: `LIA_ENVIAR=aprovar`. Para só mandar e você tocar em Publicar: `LIA_PUBLICAR_AUTO=nao`.

## Regras

| Tema | Regra |
|---|---|
| Produto | Descoberto pelo link (produto, link curto ou link de vídeo); a IA confere nos quadros do vídeo, inclusive a variação (cor/estampa/modelo) |
| Conferência de detalhes | Vídeos gerados por IA costumam mudar detalhes (outra flor na estampa, 4 barras em vez de 2). A conferência rigorosa (8 quadros em alta resolução) compara detalhe por detalhe: quantidade de peças/barras/prateleiras, estampas, flores, desenhos, textos, formato e acessórios, e diz qual detalhe difere. Ela roda **já na chegada do vídeo** (antes de capa e textos) e de novo antes da Agenda |
| Validação antes da Agenda | Ao tocar **Aprovar e agendar**, a IA compara 6 quadros do vídeo com a foto de cada link e exige o **mesmo modelo** (formato, design, quantidade/kit). O **produto divulgado** (o que a Shopee confere no "Produto Irrelevante") precisa ser **idêntico ao vídeo, na mesma variação da foto do anúncio**: outra cor/estampa/modelo bloqueia o agendamento. Nesse caso o robô procura outro anúncio cuja foto seja igual ao vídeo e oferece **🔁 Usar <loja> (idêntico)**; há também **📅 Agendar mesmo assim (risco)**. Lojas extras que não passam saem e são repostas com outras validadas. O resultado aparece na Agenda |
| Conferir e trocar links | Cada link mostra **🔎 conferir o anúncio** (página normal do produto, sem gerar clique no seu link de afiliado). Para trocar por um link que você achou, responda a mensagem dos textos com o **número e o link** (ex.: `3 https://s.shopee.com.br/…`): o robô troca, gera o seu link de afiliado com o mesmo sub_id e mostra preço, nota e comissão |
| Link esgotado | A API da Shopee não informa estoque. Em ✅ Editados, toque **🚫 N** no link esgotado: o robô tira, repõe com a próxima loja já conferida (se for o 1º, a próxima vira a divulgada) e não sugere esse anúncio por 7 dias |
| Links extras | Mesmo produto (**mesmo modelo**; variação parecida fica de fora) em outras lojas (**cada loja aparece uma vez só**, com o anúncio de maior comissão dela), maior comissão (sem piso), nota ≥ 4,5, confirmado pela IA (até 10 lojas conferidas ao mesmo tempo). A mensagem mostra a comissão estimada de cada link |
| Escolha da loja divulgada | Se outras lojas pagam mais que a do seu link, o robô lista até 5 em ✅ Editados com **preço, nota e comissão** de cada uma (e da sua) e o link para abrir. Toque na loja que quer divulgar (ou **Manter o meu**): ela vira o 1º link e os outros são as maiores comissões. O pedido do print das variações vem depois dessa escolha |
| Sub_id | `SV-<data da publicação>-<produto>` (ex.: `SV-14Out26-SapateiraBanco`), `V2`/`V3` se repetir; o mesmo em todos os links do vídeo. Vai como 3 sub_ids (SV, data, produto), que o relatório da Shopee junta com "-". Em Editados é provisório (data de hoje); ao agendar, o robô refaz com a data agendada |
| Capa | Tudo dentro do recorte 3:4 da grade do perfil (logo a 14%; cartão ancorado logo acima do contador de views, crescendo para cima até quase a headline). Quadro do vídeo com logo, headline e **cartão "N Variações Disponíveis"** (miniaturas das variações do produto principal: cor, modelo, voltagem, kit…), à esquerda, sem inclinação |
| Headline | Gerada pela IA, até 60 caracteres, vende a transformação; gatilhos em rodízio (Choque, Urgência, Curiosidade, Dor, Autoridade); nunca repete para o mesmo produto. Termina com **um emoji** sorteado pelo gatilho: Choque 😱 🤯 😳 · Urgência 🔥 ⚡ 💥 · Curiosidade 👀 🤔 🤫 · Dor 🙌 🥹 😌 · Autoridade ⭐ 🏆 🫶 (listas em `EMOJIS_FINAIS`, `content_generator.py`). Headline digitada por você vai como está |
| CTA | Nos 5 segundos finais do vídeo (`CTA_SEGUNDOS`), uma CTA sorteada em faixas brancas, um pouco abaixo do meio: "Adicione já ao carrinho!", "Clique na sacolinha e garanta o seu!", "Leva esse achadinho pra casa!", "Já coloca no carrinho e garante o seu!", "Compre agora e aproveite o desconto!", "Aproveita o preço especial!", "Compre com o cupom!" (lista `CTAS` em `pipeline.py`) |
| Legenda | Descrição + **3 hashtags** em até **150 caracteres no total** (cortada no fim de uma palavra se precisar). SEO + persuasão: começa pela palavra-chave como as pessoas buscam, cita quantidade/kit/tamanho/modelo (regra de relevância), benefício sensorial e específico, chamada para ação; hashtags = palavra-chave principal + categoria/cauda longa + uso/ocasião |
| CTA | Laranja Shopee com letra branca e sombra (aparece em vídeo claro ou escuro), na área segura da tela cheia: longe do corte lateral (~9% de cada lado), dos botões da direita e do card do produto |
| Logo no vídeo | 11% da borda esquerda e 12% do topo: inteiro na tela cheia (o app corta as laterais) e abaixo da seta/busca |
| Compliance | Sem preço, sem falsa escassez, sem inventar características, avaliações ou descontos |
| Agenda | **30 vídeos por dia** (desde 22/12; antes 20/dia em 11h:2, 14h:4, 17h:3, 20h:4, 21h:4, 22h:3): 10 lotes de 3 às **7h, 9h, 11h, 13h, 15h, 17h, 19h, 20h, 21h e 22h**, com a noite (pico de audiência das 21h à meia-noite) com lotes de hora em hora, com minuto quebrado sorteado por dia (ex.: 20:13). O mesmo produto até 3 vezes no dia, nunca no mesmo lote nem em lotes vizinhos (`AGENDA_MESMO_PRODUTO_DIA`). Os já postados contam no limite do dia. **`/reorganizar`** refaz os horários. Mudar a grade não reagenda o que já está na Agenda: vale para o que for aprovado depois (o robô avisa na ⏰ Agenda). `AGENDA_HORARIOS` muda ("hora:quantidade", ex.: `7:3,9:3,11:3,13:3,15:3,17:3,19:3,20:3,21:3,22:3`) |

Ajustes no `.env`: `LINKS_POR_VIDEO`, `AGENDA_HORARIOS` (ex.: `7:3,9:3,11:3,13:3,15:3,17:3,19:3,20:3,21:3,22:3`). `AGENDA_LOTES`, `AGENDA_POR_LOTE` e `AGENDA_POSTS_POR_DIA` não valem mais.

## Instalação no VPS

1. Ative **Tópicos** no grupo e deixe o bot admin com **Gerenciar tópicos** e **Apagar mensagens**.
2. No terminal do VPS, rode:
   ```bash
   curl -fsSL https://raw.githubusercontent.com/julianebenetti/MGD-Benetti/claude/shopee-video-posts-fy4an1/shopee-video-automation/instalar.sh | bash
   ```
   Na primeira vez ele baixa o código em `/opt/shopee-video`, cria o `.env` e para.
3. `nano /opt/shopee-video/shopee-video-automation/.env`, preencha as chaves, salve e rode o mesmo comando.
   Ele instala tudo, cria os tópicos e liga o serviço `shopee-video`. O mesmo comando também atualiza.

| O quê | Comando |
|---|---|
| Ver logs | `journalctl -u shopee-video -n 50` |
| Reiniciar | `sudo systemctl restart shopee-video` |
| Testes rápidos | `.venv/bin/python test_automation.py` |
| Campos que a API devolve (procura estoque) | `.venv/bin/python campos_api.py` |
| Diagnóstico do cartão de variações | `.venv/bin/python diagnostico.py <link do produto>` (manda o print da página para Envios) |

**Páginas da Shopee desligadas** (`SHOPEE_ACESSAR_PAGINAS=nao`) — a Shopee bloqueia o navegador do VPS
como robô e as tentativas ficam associadas à conta logada. Por isso o robô não abre páginas da Shopee:
as variações vêm do print que você manda, e links de vídeo (`sv.shopee`) precisam do link do produto.

## Arquivos

| Arquivo | Função |
|---|---|
| `bot.py` | Robô: Telegram, botões, fila, agenda |
| `pipeline.py` | Prepara um vídeo do início ao fim |
| `shopee_affiliate.py` | API de afiliados: produto, outros vendedores, link de afiliado |
| `video_page_reader.py` | Abre a página do Shopee Video e acha os produtos |
| `variations_print.py` | Recorta as miniaturas do print das variações (IA) |
| `product_page_capture.py` | Captura pela página da Shopee (desligada) |
| `product_matcher.py` | Conferência vídeo × produto por IA |
| `content_generator.py` | Headline (rodízio de 5 gatilhos), descrição, hashtags, SEO |
| `ai_client.py` | Chamada à OpenAI com resposta em JSON por esquema |
| `video_processor.py` / `cover_generator.py` | Vídeo 9:16 com logo / capa |
| `scheduler.py` / `storage.py` | Agenda / estado (SQLite `estado.db`) |
| `sub_id.py` | Sub_id dos links |
| `prompts.py` | Prompts de vídeo com IA (🎬 Prompts) |
| `reviews.py` | Avaliações recebidas da extensão (porta `AVALIACOES_PORTA`, chave `AVALIACOES_CHAVE`) e leitura dos JSON/CSV |
| `extensao_avaliacoes/` | Extensão do Chrome "AfiliDash Avaliações" (o `/extensao` manda o .zip configurado) |
| `ideas.py` | Ideias de produtos para gravar (💡 Ideias e /sugestoes) |
| `conversions.py` | Vendas reais por sub_id (relatório de conversões da Shopee) |
| `shopee_session.py` | Login da Shopee no navegador do robô (cookies via /cookies) |
| `lia_sender.py` / `lia_login.py` | Envio à LiA pela sua conta / login dessa conta (uma vez) |
| `setup_topics.py` / `instalar.sh` | Configuração inicial |

## Limites conhecidos

- O Telegram só deixa o bot baixar arquivos de até **20 MB**.
- Cada vídeo usa várias chamadas à OpenAI (conferência de até 7 produtos + textos).
