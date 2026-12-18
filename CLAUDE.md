# Contexto do projeto (MGD-Benetti)

## Nomenclatura
- O dashboard principal se chama **AfiliDash** — não usar mais o nome "BenettiDash".
  `BenettiDash.html` é um arquivo antigo/legado no repositório; não é mais usado.

## Sincronização AfiliDash → Supabase
- A AfiliDash (repo `julianebenetti/afilidash`) foi feita para a Netlify: grava no Supabase pelas funções
  `/.netlify/functions/*`. No VPS elas rodam pelo pacote `afilidash-vps/` deste repositório (serviço
  `afilidash-funcoes`, porta 8791, Nginx do site da AfiliDash). Sem ele, a sincronização para (parou em 25Jul26).

## Hospedagem
- A AfiliDash roda no **VPS da Hostinger** (não é hospedagem compartilhada via hPanel
  File Manager comum — é um VPS). É essa a única hospedagem em uso atualmente.
- `garimpo-shopee.html` (página standalone do Garimpo de Produtos, que conecta no
  mesmo Supabase da aba Garimpo da AfiliDash) precisa ser publicado nesse mesmo VPS,
  não em hospedagem compartilhada separada.

## Garimpo de Produtos — regras de curadoria
- **Nunca buscar/inserir suplementos, vitaminas, colágeno, whey** ou qualquer produto
  de suplementação alimentar/nutricional — a Juliane não anuncia esse tipo de produto,
  mesmo que passe nos critérios de comissão/nota/vendas.
- Piso mínimo de comissão pra um produto entrar no garimpo: R$9,00 (CPA máximo/comissão
  em reais). Abaixo disso nem inserir. **Exceção: 👗 Moda (roupas, calçados, bolsas, acessórios, moda praia,
  fitness, plus size) = R$4,00** (decisão da Juliane em 18Nov26; vale no Garimpo e no PostZap).
- Existe uma rotina diária automática (Routine `Garimpo de Produtos — Curadoria diária`)
  que roda essa curadoria sozinha todo dia às 7h (Brasília). Se precisar ajustar critérios
  de busca no futuro, atualizar o prompt dessa rotina também, não só fazer buscas manuais.
- Essa rotina busca em duas frentes todo dia: categorias gerais (evergreen) e, sempre que
  houver data/temporada comemorativa nos próximos ~90 dias, também busca produtos ligados
  a ela (big_sazonal/microsazonal) — assim o "Top 7 priorizados" não fica só com evergreen.

## Padrões gerais
- **Datas sempre no formato ddMmmaa** com mês abreviado em português: `18Nov26`, `05Out26`
  (Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez). Com hora: `18Nov26 20:30`. Vale para telas,
  mensagens de WhatsApp/Telegram, Sub IDs da Shopee e nomes de arquivos/campanhas — em todos os apps
  (AfiliDash, PostZap, robô do Shopee Vídeo).

## PostZap (posts.descontoirresistivel.com.br/zap)
- App separado da AfiliDash (pasta `postzap/`), no mesmo VPS, para postar ofertas nos grupos de WhatsApp
  com aprovação. Não mexer em tabelas da AfiliDash nem no robô do Shopee Vídeo (só leitura).
- Links postados sempre convertidos para o link de afiliado da Juliane e rastreáveis (Sub IDs). Formato por grupo: `postzap-grupo07` — SEM data (decisão da Juliane, 20Nov26, pra não ter um link por dia); número tirado do nome do grupo "#07…" (sem número: `g<id>`). O Sub ID é sempre do grupo DELA que recebeu o post; grupos monitorados
  (de outras pessoas) nunca recebem post nem disputam o número (corrigido 10Dez26). Ela quer um grupo de produtos masculinos e nichos pouco explorados. Pedidos no privado: `postzap-inbox`.
- **Horários de pico de venda** (estudo do robô do Shopee Vídeo, 05Nov26): **13h–15h, 18h e 20h–21h**; compras por
  impulso; beleza/cabelo = maior parte dos pedidos. Agendar os melhores posts nesses horários.
- **Divulgador do PostZap** (aba 🤖): minera ofertas na Shopee nos horários configurados e manda ao grupo
  FILA POST ZAP (para aprovar ou já aprovadas). Segue as regras do Garimpo de comissão (≥ R$ 9, com exceções).
  **Suplementos: desde 10Dez26 a Juliane LIBEROU no PostZap** ("os homens adoram"; tema 💪 Suplementos, chave no 🤖 Divulgador).
  No Garimpo/rotina diária continua proibido até ela pedir o contrário. Ao mudar critérios de curadoria, ajustar também as palavras/filtros dele.
  **Exceção (decisão da Juliane, 18Nov26): 👗 Moda tem piso de R$ 4** no PostZap (Divulgador e lista de produtos) —
  o público do WhatsApp gosta de produto barato. Os demais nichos continuam com piso de R$ 9.
  **Exceções de piso no PostZap (pedido da Juliane, 27Nov26; editáveis no 🤖 Divulgador):** Casa e decoração R$ 5, Cozinha R$ 4,
  Beleza R$ 5, Infantil R$ 4, Pet R$ 4. Eletrodomésticos, Eletrônicos e Móveis seguem em R$ 9. (O Garimpo continua com R$ 9 / moda R$ 4.)
- **Promoção de verdade e sem repetir (decisão da Juliane, 21Nov26):** pelo menos **metade** das sugestões do Divulgador e dos
  envios com desconto real na Shopee (≥ 20% OFF, campo priceDiscountRate; o post mostra o "De:" riscado). Não repetir produto:
  Divulgador ignora o que passou pelo PostZap nos últimos 15 dias; a rajada joga pro fim o que saiu nos últimos 2 dias; vendidos
  voltam pra fila só depois de 5 dias. Tema **🧽 Limpeza da casa** (rotina diária: mop, rodo, pano microfibra…) ligado, sob Casa.
  Desde 24Nov26: Divulgador também minera a lista dos **mais vendidos da Shopee** (productOfferV2 listType 2) e marca
  **⚡ OFERTA RELÂMPAGO** (≥ 40% OFF em produto que vende muito, sobe no ranking); 6 ofertas por rodada; temas de uma categoria
  (ex.: Limpeza → Casa) entram na mineração da faixa dessa categoria. 27Nov26: na faixa de um nicho só entra o que é dele (antes
  caía em todos os temas e a moda dominava); rodada sem faixa tem no máximo ~1/3 de um mesmo nicho; mais palavras de
  eletrônicos, eletrodomésticos e casa.
- **🧠 Classificação pela IA (12Dez26):** nicho e temas de cada produto decididos pela OpenAI (gpt-4o-mini, resultado guardado na tabela classif);
  as regras de palavras ficam só de reserva; nicho mudado à mão (nicho_manual) é respeitado. Posts pendentes são reclassificados em 2º plano.
- **✨ Foto Pinterest (24Nov26, opção manual escolhida pela Juliane):** botão no cartão da aprovação ou *9* no FILA POST ZAP; o Gemini
  recria a foto do produto em cena estilo Pinterest mantendo o produto idêntico (cor, estampa, formato); *9 0* volta a original.
  Criada antes do envio, não atrasa as rajadas. ~US$ 0,04 por foto.
- **Nichos que mais vendem** (shopee_pedidos, Ago25–Jul26, pedidos concluídos/pendentes): Moda lidera de longe
  (23 mil pedidos, R$ 75,7 mil de comissão — vestido, conjunto e calça são os campeões; calça tem a maior comissão média,
  R$ 6,52), depois Infantil, Beleza, Casa/decoração, Cozinha, Pet, Móveis (ticket R$ 86, comissão média R$ 3,22),
  Eletrônicos e Eletrodomésticos (ticket R$ 91). Horários: Moda e Beleza 20–22h e 10–11h; Eletro 11–14h e 17h;
  Móveis 21h e 13–14h; Casa/decoração espalhado, com 21–22h e 13–17h. Comissão média por pedido é baixa (R$ 1,5–6,5):
  o piso de R$ 9 por produto deixa de fora a maior parte da moda — produtos de moda acima do piso são raros e valiosos.
- **Público dos grupos de WhatsApp:** a maioria foi formada para **moda plus size**; ela também quer mandar **moda evangélica**
  e **itens de Natal**. No PostZap isso é organizado como **temas da mineração** (focos) por cima do nicho (👗 Moda, 🏠 Casa…),
  cada um com liga/desliga e palavras próprias no Divulgador: prontos ➕ Plus Size, ✝️ Evangélica, 🎄 Natal (ligados),
  🎆 Réveillon, ☀️ Verão e praia, 🎒 Volta às aulas, 👙 Moda íntima, 👟 Calçados, 👜 Bolsas e acessórios, 🏋️ Fitness,
  🎁 Presentes, 🧔 Masculino, 🔧 Ferramentas e carro, 🪴 Jardim e plantas, 🧳 Viagem, 🎣 Pesca e camping, 🎉 Festa e aniversário, 🤰 Gestante e mamãe (desligados); ela pode criar outros. Temas ligados a uma categoria usam a cor dela e aparecem
  embaixo dela na grade de horários (Plus Size, Evangélica, Réveillon, Verão, Moda íntima, Calçados, Bolsas, Fitness,
  Masculino → Moda; Natal → Casa; Volta às aulas → Infantil; Presentes = várias categorias). Plus Size e Evangélica são
  independentes (plus size não é só roupa evangélica).
- **💬 Engajamento do PostZap:** mensagem do dia (texto + imagem pela IA da OpenAI, chave do robô do Shopee Vídeo),
  enquete diária "o que querem ver" (votos dão prioridade no Divulgador), "me chama no privado" (quem pede um produto
  recebe as 3 melhores ofertas com Sub ID `inbox`; só responde mensagem que começa com a palavra-gatilho "QUERO", só nos chips
  escolhidos (o chip1 NÃO é o WhatsApp pessoal dela — corrigido em 18Nov26) e fica quieto com quem ela conversou nas últimas 12h) e monitor de grupos de WhatsApp/canais públicos do Telegram (links
  da Shopee viram post com o link dela; cupons viram aviso para revisar — dá pra desligar os cupons em 🔭 Monitor, e cupom não aprovado some sozinho em 3h). Avisos programados (📣, 26Nov26): arte + texto em horários escolhidos, saem direto sem aprovação. Desde 19Nov26 o engajamento (bom dia, noite, enquete, convites) sai DIRETO pros grupos na hora marcada, sem esperar rajada nem aprovação, e não conta no limite diário de posts; o FILA POST ZAP só recebe aviso.
- **🎯 Nichos por grupo (10Dez26, teste com 2 grupos):** em 👥 Grupos cada grupo pode receber só alguns nichos/temas (vazio = todos);
  engajamento e avisos vão pra todos. Teste: o grupo que mais vende vira Plus Size e grupos sem venda viram outros nichos; comparar 2 semanas.
  O Divulgador minera +2 ofertas pra CADA nicho/tema de cada grupo de nicho em toda rodada (não depende de monitor), e essas já saem
  APROVADAS; na rajada, grupo de nicho com menos da metade do limite no dia tem prioridade (12Dez26); botão 📣 Convidar os outros grupos
  manda o link do grupo de nicho pros demais (pode ficar nos dois). 🔗 Post "Nossos grupos" sai direto TODO DIA ÀS 20h
  (pedido 16Dez26): cada grupo recebe o link dos OUTROS grupos com uma frase do que cada um é (DESC_NICHO); editável em 💬 Engajamento.
  Mercado Livre (10Dez26): links meli.la (dela ou do monitor) são abertos, o código de afiliado de quem postou sai e entra
  o dela (ML_AFILIADO=matt_word=...&matt_tool=... no .env); sem ML_AFILIADO o post avisa "NÃO convertido" e o monitor ignora ML.
  Mapa (10Dez26): g133=#07, g91=#08, g99=#09, g24=#11, g103=#12, g172=Desapega Campinas/SP (grupo ABERTO da cidade dela,
  campeão de vendas — continua geral), g142=Desapego Criança Campinas. Plano: #11 → Plus Size (melhor dos #07–#12);
  #08 → Masculino+Suplementos+Ferramentas; #09 → Infantil+Gestante+Festa; #12 → Casa+Limpeza+Cozinha; #07 geral (comparação).
- **Conexão caída (15Dez26):** envios pararam com "Evolution 400 … Connection Closed" (sessão do chip morta por dentro, mas aparecendo
  conectada). evo() agora reinicia a sessão (/instance/restart) e tenta de novo; 🛡️ vigia avisa no FILA se passar 2h sem envio; 🩺 na Aprovação.
- **🧡 Campanha Uno Hub (18Dez26):** agência de afiliados dela. Marcas Lumiss (loja 323760756, 28%), Principia (lojas 303527130 e
  373261329, 22–23%) e Beauty Color (sem oferta de loja na API). Tema 🧡 Campanha Uno Hub LIGADO no Divulgador (sob Beleza), piso R$ 2
  e peso 2,5× no ranking. Comissões Uno: Shopee Vídeos até 16,75%, Redes Sociais até 23%, Shopee Live até 21%; Lumiss: 5 produtos 18%.
- **📱 Status (18Dez26):** agenda própria (agenda_status): cada chip posta sozinho, espalhado no horário (intervalo = janela ÷ limite),
  até o limite do dia (padrão 15), pegando o que saiu nos grupos nas últimas 24h ou o que está aprovado; nunca repete no mesmo chip (status_feitos).
- **Black Friday 2026: sexta 27Nov26.** Aquecimento dos grupos começou em 18Nov26 (6 posts/dia por grupo, +2/dia, até 20); em 20Nov26 a Juliane subiu o limite para 30 posts/dia por grupo na reta da Black Friday (decisão dela). Acompanhar as saídas de membros no Histórico.
