# Contexto do projeto (MGD-Benetti)

## Nomenclatura
- O dashboard principal se chama **AfiliDash** — não usar mais o nome "BenettiDash".
  `BenettiDash.html` é um arquivo antigo/legado no repositório; não é mais usado.

## Hospedagem
- A AfiliDash roda no **VPS da Hostinger** (não é hospedagem compartilhada via hPanel
  File Manager comum — é um VPS). É essa a única hospedagem em uso atualmente.
- `garimpo-shopee.html` (página standalone do Garimpo de Produtos, que conecta no
  mesmo Supabase da aba Garimpo da AfiliDash) precisa ser publicado nesse mesmo VPS,
  não em hospedagem compartilhada separada.

## Salário e Receita Previsível (Juliane)

**Salário líquido real: ~R$ 4.270/mês**
- Salário base Elektro: ~R$ 3.543,89
- Auxílio-creche: R$ 724,20 (benefício da empresa para Valentina)
- PLR e férias (quando ocorrem): além do básico, não previsível mensalmente

**O que NÃO conta como receita previsível:**
- Pró-labore (Juliane não recebe)
- Contribuições do Hugo (inconstantes, valores variam)
- Rendimentos de aplicação (esporádicos)
- Outros PIX e transferências esporádicas

*Regra de ouro: a dashboard usa apenas salário + benefícios fixos (categorias `salario`, `beneficio`, `plr`, `ferias`) para calcular receita esperada.*

## Dashboard Financeira (`financeiro/`)

Controle das contas **pessoais** da Juliane e do Hugo. Não tem relação nenhuma
com Shopee, afiliados ou e-commerce — se surgir essa mistura, é engano.

**Exceção única, confirmada (30/08)**: o PIX de R$1.961 pra "CSRA Brasil"
(17/03/26, vinha como `nao_classificado`) é fornecedor do negócio de
Shopee/afiliados da Juliane, não da Benetti UP — mas ela decidiu
deliberadamente contar como despesa da Benetti UP nesta dashboard, já que
é a única empresa cadastrada aqui e não vale criar uma terceira categoria
de âmbito só por causa de um lançamento. Não é engano nem precedente pra
tratar toda mistura futura assim — se aparecer mais gasto claramente do
negócio de e-commerce, perguntar de novo antes de repetir esse tratamento.

### "Não classificado" e o bug real que apareceu no meio da limpeza (30/08)
A Juliane pediu pra classificar junto o lote de lançamentos `nao_classificado`
(R$24.271,12 no começo) que sobrou de importações antigas do extrato e da
fatura — foram várias rodadas de "me diz quem é" até restar só R$9.479,48,
a maioria cobranças de plataforma sem nome de pessoa (Asa*, Mp*, Ckt*/Cakto,
Vivianefurtadopor, Assiny) que ela ainda não identificou.

- **A viagem do Airbnb (dez/25) foi da família estendida, não só da casa
  dela** — irmãos, cunhadas e sobrinhos foram junto, e os PIX recorrentes de
  Fabio, Rogério e Miriam (R$4.878,56 no total, entrando como `receita`)
  eram o reembolso da parte de cada família no custo, não renda dela.
  Contar como receita inflava o rendimento tributável do IRPF. Reclassificado
  pra `natureza: transferencia` / categoria `reembolso_viagem_familia` — mexe
  no saldo, não conta como receita nem despesa. As 2 "DEV PIX Fabio Gomes"
  (R$377,78 e R$264,40) que eu tinha classificado errado como gasto novo de
  viagem eram, na verdade, estorno de pagamentos dele que bateram errado —
  valores idênticos aos da recorrência dele, mesma correção.
- **Bug real achado nesse processo, em `apurarIrpf()`**: `natureza:
  transferencia` (entre contas próprias, pagamento de fatura, aporte na
  empresa, o reembolso da viagem) e `natureza: emprestimo` (dinheiro novo
  tomado — consignado, Mercado Pago) não tinham exclusão própria na função,
  e categoria sem regra cadastrada cai direto em "não deduz" por padrão.
  Isso inflava o card "O que não deduz" do IRPF em **R$153 mil de
  transferências** (entre contas, fatura, aporte) **+ R$34 mil de empréstimo
  tomado** — nenhum dos dois é gasto de verdade. Corrigido excluindo os dois
  logo no início do loop, do mesmo jeito que `pagamento`/`ajuste` já eram
  excluídos. `divida_parcelada` (parcela de empréstimo) continua passando
  adiante de propósito — tem regra própria no grupo "dívida" que marca como
  não-dedutível pra aparecer como informativo, isso não mudou.
- **Os 5 boletos "PAG TIT INT 237" fora da faixa de condomínio (R$600-650)
  são o cartão Amazon/Bradescard dela**, confirmado com 2 comprovantes reais
  (R$431,58 venc. 15/01, R$459,31 venc. 18/02). Como essa dashboard só lê o
  extrato Itaú (não tem acesso à fatura itemizada desse 4º cartão), o boleto
  pago é a única visão que existe desse gasto — mantido como `despesa`
  categoria `compras`/Juliane em vez de `pagamento` (que o tornaria
  invisível, sem nenhum outro lugar contando o gasto de verdade).
- Cada rodada de classificação virou regra nova em `regras-classificacao.json`
  (cartão) ou `importar-extrato-itau.js` (extrato), pra próxima importação já
  classificar sozinha — exceto onde o mesmo texto de descrição cobre coisas
  diferentes (ex: "COLEGIO" bateu tanto mensalidade da Valentina quanto
  ballet; "Daniel" bateu tanto transporte do Luca quanto pizza), casos em que
  a classificação ficou manual, presa à transação exata, pra não contaminar
  a próxima ocorrência do mesmo nome com o motivo errado.

### Benetti UP: conta própria, margem real e entrelaçamento com dívida pessoal (30/08)
A Juliane mandou o extrato Nubank da Benetti UP (jan-ago/26, conta PJ separada,
CNPJ 64.020.863/0001-03) pra eu entender se a empresa se sustenta sozinha antes
de decidir se dava pra contar com ela pra ajudar na crise pessoal. **Essa conta
não está integrada na dashboard** (financeiro.json só vê o que vaza pro cartão/
extrato pessoal da Juliane) — a análise abaixo foi feita direto em cima do PDF,
não é dado gravado em lugar nenhum do sistema.

- **A empresa tem receita real e margem operacional positiva**: R$144.089,43 de
  receita (via processadoras SHPP e depois Maree — troca de processadora
  confirmada pela Juliane, não queda de venda) contra R$120.369,66 de despesa
  operacional real (fatura dos cartões 0442/3794, DAS-Simples Nacional, Receita
  Federal, contabilidade Stima) = **~R$2.965/mês de margem**. Não é um buraco.
- **Mas o saldo da conta fecha em R$0,00 todo santo mês**, sem exceção — a
  Juliane chegou a tentar guardar R$33.000 numa Aplicação RDB em 16/01 e
  resgatou tudo de volta em 11 dias (20 e 27/01). Nenhuma reserva própria
  sobrevive.
- **R$16.855,00 da margem da empresa foram usados pra pagar os empréstimos
  pessoais dela no Mercado Pago** (27/01, 21/02, 30/06) — confirmado pela
  Juliane. E, ao mesmo tempo, ela confirmou que **os próprios empréstimos do
  Mercado Pago foram tomados, em parte, pra pagar fatura da empresa** — ou
  seja, o dinheiro circula nos dois sentidos entre pessoa física e empresa,
  o que a deixou confusa sobre "de quem" é essa dívida. Conclusão dada a ela:
  pra decisão de **o que pagar agora**, tratar como uma dívida só, sem tentar
  separar pessoal de empresa — essa linha só vai ficar real quando a empresa
  tiver capital próprio pra não precisar de crédito pessoal.
- **Confirmado, não só suposto: os 2 cartões da Benetti UP (0442 e 3794) às
  vezes são pagos por Pix direto em vez de boleto**, pra liberar limite mais
  rápido — a Juliane reenviou as faturas dos dois cartões e o
  `conferir-fatura.js` bateu os 3 Pix "misteriosos" do extrato Nubank contra
  o campo "quita a fatura anterior" de cada uma:
  - R$737,15 (26/06) → fatura do 0442 vencendo 01/07/2026
  - R$6.200,00 (21/07) → fatura do 3794 vencendo 03/08/2026
  - R$5.000,00 (21/08) → fatura do 3794 vencendo 01/09/2026
  Nenhuma fatura reenviada gerou divergência ou dado novo — as 15 batiam
  exatamente com o que já estava gravado.
- **Achado à parte, via Registrato (CCS/Banco Central)**: duas relações
  bancárias novas, de 11/12/2025, sem explicação — **Nu Financeira S.A. CFI**
  (braço de crédito do Nubank, diferente da conta de pagamento "Nu Pagamentos"
  já rastreada) e **Banco Votorantim S.A.**. A Juliane não reconheceu a conta
  do Votorantim de cabeça. Módulo SCR do Registrato (que mostraria o valor de
  cada dívida) estava fora do ar na hora de puxar — pendência em aberto, não
  descartar a possibilidade de ser crédito real não mapeado nos 12 contratos.

### Estrutura
- 7 abas: Painel, Lançamentos, Para Onde Vai, Cartão & Faturas, Dívidas &
  Patrimônio, Fluxo de Caixa, Imposto de Renda. Importar / Configurações /
  Editor ficam no menu **⚡ Ferramentas**.
- Escopo: **um ano por vez, escolhido no seletor de ano** do topo (`anoDashboard`
  em `public/index.html`, estado e não constante desde 23/12). Hoje existem 2026 e
  2027; os anos saem do próprio dado, então 2028 aparece sozinho quando chegar.
  O IRPF só calcula o ano-calendário que `regras-irpf.json` declara cobrir.
- O mês usado em tudo é `mes_vencimento` (regime de caixa) — quando o dinheiro
  sai da conta, não quando a compra foi feita.

### Painel virou painel de caixa, e por que os números anteriores mentiam (31/08)
A Juliane disse que não confiava mais nos dados: "meu salário líquido é em
torno de 3k, como você mostra que minhas entradas serão de 6k?", "está usando
no planejamento só as saídas de cartão e eu tenho muita coisa pra pagar antes",
"falta incluir os novos cartões". As três reclamações estavam certas, e cada
uma era um erro diferente. Todos conferidos contra o JSON antes de mexer.

- **Provento bruto não é entrada.** O holerite lança o bruto como receita e
  cada desconto como lançamento próprio (é o desenho certo, documentado
  acima). O Painel somava só os proventos: Ago/26 dava R$ 6.064,76 quando o
  que cai na conta é **R$ 2.834,19** — INSS, IR, plano de saúde, previdência e
  os três consignados saem antes. Agora `folhaDoMes()` devolve
  `proventos − descontos`.
- **Desconto de folha não é vencimento.** O consignado descontado na folha
  (R$ 1.563,62/mês) já está abatido no líquido, e entrava *de novo* como
  parcela a pagar — o mesmo dinheiro saindo dos dois lados. Só o **quarto**
  consignado, debitado em conta (R$ 1.402,67), é saída de caixa. O
  discriminador é `origem` (`holerite_elektro` x `extrato_itau`), **não**
  `natureza` — as duas são `divida_parcelada`.
- **Nem toda fatura sai desta conta.** Em 2026 os cartões faturaram
  **R$ 249.708,46**, mas só **R$ 55.058,28** aparecem como `pagamento_fatura`
  no extrato pessoal: as faturas do 0442 e as grandes do 3794 são pagas pela
  conta PJ da Benetti UP no Nubank, que não está integrada. Somar o total de
  todas as faturas cobrava da Juliane o cartão que a empresa pagou — era o
  grosso do "rombo" que a tela acusava. A saída do cartão agora tem duas
  partes honestas: o pagamento que o extrato registra, mais o que segue em
  aberto nas faturas do mês.
- **Faltavam as saídas que não são cartão.** Condomínio, escola, van escolar,
  aluguel de vaga, utilidades, empréstimo da Cenira, locker, doação: R$
  4.233,63 só em Ago/26, invisíveis no Painel. Entraram, com data.
- **`ajuste` nem sempre lança os dois lados.** A função excluía a natureza
  inteira supondo simetria; em Ago/26 existe só a ponta de saída (Bradesco
  Odonto, acerto de 07/2026, R$ 3,52) e o líquido dava R$ 2.837,71 contra os
  R$ 2.834,19 do comprovante. Agora soma pelo sinal (`tipo`).
- **Prova de que a conta está certa:** o líquido calculado da folha bate **ao
  centavo com o crédito que o banco fez**, em todos os meses comparáveis — são
  fontes independentes (holerite de um lado, extrato do outro). Virou teste
  permanente, junto com duas guardas de regressão: o bruto nunca pode aparecer
  como entrada, e o consignado da folha nunca pode aparecer também como saída.

**O Painel deixou de aplicar o seletor de âmbito.** A conta corrente é uma só e
não sabe o que é gasto da casa e o que é da Benetti UP — a fatura chega inteira.
Filtrar as saídas por "pessoal" enquanto a fatura entrava inteira era comparar
universos diferentes. Em vez de esconder metade, o Painel mostra dentro do total
quanto é da empresa (`fracaoEmpresaDaFatura()`, lida dos próprios lançamentos).
Mesma decisão que a aba Cartão & Faturas já tinha, e pelo mesmo motivo.

### Os 3 cartões novos: cabeçalho sem lançamento (31/08)
Existem **6 cartões**, não 3: além do 4846 (Black), 0442 (Infinite) e 3794
(Azul), entraram **0013 (Amazon Mastercard, Bradescard)**, **3987** e **3711**
(dois Bradesco Visa Platinum).

- **12 faturas têm cabeçalho mas nenhum lançamento importado** — as 8 do 0013,
  as 3 do 3987 e a do 3711. O total aparece, mas nenhuma compra existe em
  Lançamentos nem em Para Onde Vai: a dashboard sabe *quanto*, não sabe *em
  quê*. Não há arquivo-fonte dessas faturas no repositório; **para preencher,
  a Juliane precisa enviar os arquivos**. A aba Cartões agora diz isso
  explicitamente, em vez de marcar as 12 com um selo vermelho de "não fecha".
- **Os 7 boletos "Cartão Amazon (Bradescard)" do extrato são o pagamento da
  fatura 0013** — batem centavo a centavo com o `cobrado` de cada mês. Com o
  cabeçalho da fatura existindo, contar os dois é dupla contagem; o boleto fica
  de fora do Painel. O de julho tinha escapado por vir com a descrição crua do
  banco (`PAG BOLETO BANCO BRADESCARD S A`). **Se um dia a fatura 0013 for
  importada itemizada, os 8 boletos têm de virar `natureza: pagamento`** — a
  premissa antiga ("o boleto é a única visão desse gasto") deixou de valer no
  momento em que os cabeçalhos foram criados.
- **O âmbito do cartão era chutado por `cartao !== '4846'`**, o que carimbava
  Amazon e os dois Bradesco (pessoais da Juliane) como Benetti UP. Agora sai
  dos próprios lançamentos; sem lançamento, a tela diz que não sabe (❔).
- **A fatura do 3711 estava com `mes: Ago/26` e vencimento 15/09** — única das
  39 em que o mês não vinha do vencimento. Aparecia nos vencimentos de agosto e
  sumia de setembro. Corrigida para Set/26.

### As faturas do Bradesco estavam nos uploads da sessão (31/08)
A Juliane disse que já tinha mandado as faturas do Bradesco. Tinha mesmo: os
PDFs estavam em `/root/.claude/uploads/<sessão>/` — 13 arquivos únicos, achados
procurando no transcript por mensagens dela com anexo. **Antes de dizer que um
dado não existe, procurar ali.** Os arquivos foram copiados para
`financeiro/faturas-bradesco/` e agora versionam junto com o resto.

- **119 lançamentos e 14 faturas importados** (`ler-faturas-bradesco.py`,
  `ler-extratos-abertos-bradesco.py`, `importar-faturas-bradesco.py`). Os 3
  cartões novos deixaram de ser cabeçalho vazio.
- **A fatura do Bradesco fecha por `total = saldo anterior + soma dos
  lançamentos`** — diferente da do Itaú, ela lança o pagamento da fatura
  anterior como linha negativa dentro dela mesma. O importador confere essa
  identidade em cada fatura e **recusa gravar** se alguma não fechar.
- **Quando o PDF não imprime "Saldo anterior"** (formato do 3987 e dos extratos
  em aberto do app), o valor é deduzido da fatura anterior do mesmo cartão e só
  é aceito se com ele a fatura fechar — nunca entra número inventado.
- **O extrato "EM ABERTO" do app traz mais de um cartão no mesmo PDF**, em
  blocos separados por `XXXX.XXXX.XXXX.NNNN`, cada um com seu subtotal. E a
  descrição às vezes quebra nas linhas de cima e de baixo da linha da data,
  deixando só o código `000` no meio — precisa ser remontada das vizinhas.
- **O que a fatura corrigiu no dado que estava gravado:** o `total_fatura` de
  0013 Ago/26 era 178,92 e o PDF diz **73,27** (o 178,92 vinha de somar o saldo
  anterior a compras que já o incluíam — era a divergência de R$ 2,03 que estava
  em aberto); 0013 Jul e Ago estavam como não pagas e as duas foram pagas (20/07
  e 17/08); 3987 Ago/26 foi paga por débito em conta em 17/08, o que só o
  extrato do app mostrava.
- **Os 8 boletos do cartão Amazon no extrato viraram `transferencia` /
  `pagamento_fatura`** — exatamente o que este arquivo já avisava que teria de
  acontecer no dia em que a fatura 0013 fosse importada itemizada. Regra
  permanente em `importar-extrato-itau.js`.

### Conta recorrente projetada pela mediana (31/08)
A Juliane pediu: "mesmo que você não saiba o valor que terei que pagar, aponte
um valor médio aproximado, pra eu poder me programar". Conta que se repete todo
mês só virava lançamento quando o extrato daquele mês era importado — num mês
futuro ela sumia, e o Painel dava a impressão de que só havia cartão a pagar.

- `perfilDasRecorrentes()` monta o perfil de cada conta que apareceu em **3
  meses ou mais**: quanto costuma custar e em que dia costuma cair.
  `recorrentesFaltandoEm(mes)` devolve as que faltam naquele mês.
- **Mediana, não média.** Uma conta de luz de verão ou uma van cobrada em dobro
  num mês puxam a média para cima e fazem a projeção prometer um gasto que não é
  o típico.
- Toda linha projetada aparece marcada **"previsto"**, dizendo de quanto a
  quanto variou e em quantos meses — nunca se confunde com lançamento real.
- Set/26 saiu de "só cartão" para **R$ 6.381,63** de conta recorrente com dia e
  valor aproximado.

### Conta recorrente cadastrada à mão, e a que a empresa paga (09/09)
A Juliane mandou o print da cobrança da **Stima Contábil** (R$ 405,00, boleto,
todo dia 5, Conta Azul, em nome da Benetti UP): "todo dia 05 eu tenho que pagar
essa conta da empresa, sempre esqueço, preciso que você me lembre e coloque nas
contas a pagar recorrentes".

**A projeção pela mediana nunca ia descobrir essa conta.** Ela exige 3 meses ou
mais no extrato pessoal, e a Stima aparece **uma única vez** lá (18/05/26,
R$ 414,53) — normalmente o boleto sai da conta da Benetti UP no Nubank, que não
está integrada. Conta que existe, que ela sabe que existe, e que a dashboard não
tinha como aprender por mais tempo que passasse.

- **`configuracoes.json` → `contas_recorrentes[]`**: `id`, `descricao`, `valor`,
  `dia`, `categoria`, `pessoa`, `forma`, `paga_por`, `ativa`, `observacao`.
  Fica na configuração, não no código, pelo mesmo motivo que o cadastro dos
  cartões saiu do `index.html`: valor e dia mudam com o tempo.
- `contasRecorrentesCadastradas()` alimenta `recorrentesFaltandoEm(mes)` junto
  com o histórico. **Deduplicação em duas frentes**, por `CHAVE_RECORRENTE`:
  contra o lançamento real do mês e contra a mesma conta já projetada pelo
  histórico — duas linhas da mesma conta somariam duas vezes.
- A linha vem marcada **"conta cadastrada, todo dia N por boleto"**, em vez do
  "média de N meses" das derivadas do histórico. São origens diferentes e a tela
  não pode fingir que são a mesma coisa.

**`paga_por` decide de qual caixa o dinheiro sai.** Com `paga_por` diferente de
`juliane`, a conta:
- **aparece** na lista de vencimentos — é para isso que ela existe, lembrar;
- **fica fora** do "sai da conta", do rodapé "ainda a pagar" e dos totais do
  plano do mês (`meuDinheiro`), com aviso próprio dizendo quanto e qual conta;
- **nunca é acusada** pelo fechamento do plano: não deixa rastro no extrato
  pessoal, então dizer que não foi paga seria acusação sem prova nenhuma.

Mesma decisão, e o mesmo motivo, do que já tirava do Painel a fatura que a
Benetti UP quita: somar aqui cobraria do salário dela um boleto da empresa.

4 testes de regressão, **verificados quebrando o código de propósito** (sem os
dois filtros, 11 testes falham): toda conta cadastrada aparece na lista, nenhuma
duplica uma já projetada, a paga por outro caixa vem marcada na tabela
(`data-fora-da-conta`), e o rodapé bate com a soma sem ela e não bate com ela.

**Lembrete mensal**: Routine `Contabilidade STIMA — boleto da Benetti UP (vence
dia 5)`, dias 3 e 5 às 8h de Brasília (`0 11 3,5 * *` em UTC), sessão nova a
cada disparo, com push e e-mail. Não tem conector de Gmail, então não busca o
boleto — só lembra, e o prompt proíbe inventar valor ou linha digitável.

### Dívida que existe mas não está sendo paga (31/08)
Depois de ver que as 3 parcelas do Mercado Pago somam **R$ 3.301,24/mês** contra
um líquido de R$ 2.834,19, a Juliane decidiu parar de pagar quase tudo por um
tempo. Decisão dela, registrada — não é esquecimento nem dado faltando.

**O que ela continua pagando** (perguntado e confirmado em 31/08):
os **4 consignados** (o que cai em conta e os 3 da folha), o **empréstimo da
mãe** (Cenira), as **duas escolas** (Valentina e Luca), os cartões **0442 e
3794** (que carregam o tráfego pago e são quitados pela conta da Benetti UP), e
as contas correntes do mês (condomínio, luz, água, van, vaga, Claro, locker).

**O que ficou parado:** os 3 empréstimos do Mercado Pago, o **IPTU**, a
**anuidade do CRC-SP**, e as faturas dos **4 cartões pessoais** (4846 Black,
0013 Amazon, 3987 e 3711).

- Os 3 contratos ganharam `em_pagamento: false`, `suspensa_desde` e
  `motivo_suspensao` em `financeiro.json`.
- **O contrato continua na lista** (a dívida existe e cresce), mas a parcela
  **sai do KPI "Parcelas por mês"** — esse número é o que ela usa pra se
  programar, e somar parcela que não vai ser paga prometeria um pagamento que
  não vai acontecer. O KPI caiu de R$ 8.885,26 para **R$ 5.584,02**, dizendo no
  subtítulo quanto está suspenso.
- Na tabela de Contratos a linha vem marcada **"não está sendo paga"**, com a
  parcela riscada e a previsão de quitação trocada por "suspensa" — projetar
  data de quitação de dívida que ninguém está pagando seria ficção.
- Um aviso abaixo da tabela lista os contratos suspensos e diz o que a tela
  **não** sabe: o saldo cadastrado é o do contrato original, não o saldo
  corrigido pelos encargos do atraso. Sem pagamento, o valor real cresce.
- 3 testes de regressão: o KPI soma só os contratos em dia, o total suspenso
  aparece na tela em vez de sumir em silêncio, e cada contrato suspenso é
  marcado como tal na tabela.

**Ao cadastrar dívida nova, checar se ela está sendo paga.** `em_pagamento`
ausente vale como `true` — o padrão é que se paga; só a exceção precisa de
marca.

### Cartão com pagamento parado, e o cadastro de cartões saindo do código (31/08)
Fatura de cartão parada é o mesmo princípio da dívida suspensa: continua sendo
cobrada, o saldo cresce, mas **o valor não sai da conta** — então não pode
entrar no número que ela usa pra se programar.

- **O cadastro dos cartões saiu do `index.html` e foi para
  `configuracoes.json`** (`cartoes[]`: `final`, `nome`, `descricao`, `cor`,
  `pagamento_suspenso`). Estava numa `const` no meio do código — e "parei de
  pagar esse cartão" é decisão que muda com o tempo, não pode exigir editar
  código. `CARTOES_PADRAO` continua no arquivo só como valor até a configuração
  carregar; `cadastroDoCartao()` lê da config e cai nele se não achar.
- `pagamentoSuspenso(cartao)` é o que o Painel consulta. A fatura parada sai do
  `cartaoAPagar`, sai do rodapé "ainda a pagar", sai da linha do tempo, e ganha
  o selo **"pagamento parado"** na tabela de vencimentos.
- Um aviso próprio mostra **quanto está parado e em quais cartões**, dizendo que
  a fatura segue sendo cobrada e o saldo cresce com juros de rotativo. O valor
  nunca some da tela — só sai da conta do que tem de pagar.
- Efeito em Ago/26: "sai da conta" caiu de R$ 17.332,08 para **R$ 8.702,37**, e
  a falta do mês de R$ 14.497,89 para **R$ 5.868,18**.
- 2 testes de regressão, **verificados quebrando o código de propósito** (sem o
  filtro, 4 testes falham): a soma bate com a tela sem o valor parado e não bate
  com ele, e o valor parado aparece na tela em vez de sumir.

### Plano de pagamento do mês, com fechamento (03/09)
A Juliane perguntou se daria para marcar, na lista de vencimentos, o que vai
conseguir pagar e o que fica em aberto — e pediu para pensar junto antes. A
lacuna era real: a dashboard só sabia de decisão **permanente** (`em_pagamento`,
`pagamento_suspenso`). O que ela decide de verdade todo mês é outra coisa —
destas contas, quais cabem no dinheiro deste mês — e pode ser diferente no mês
seguinte. Ela escolheu a versão com fechamento, não só o plano.

- **`dadosGlobais.plano_do_mes[mes]`** = `{ orcamento, itens: {chave: 'pagar'|'adiar'}, atualizado_em }`.
  Fica fora dos lançamentos de propósito: fatura de cartão não é lançamento, e
  conta recorrente projetada não existe como registro nenhum. A chave cobre os
  três casos: `fatura|<cartao>|<mes>`, `lanc|<id>`, `prev|<chave recorrente>`.
- **Só entra no plano o que ainda não aconteceu.** Lançamento já no extrato é
  fato, não decisão — marcar "vou pagar" nele não decidiria nada e faria o
  fechamento dizer sempre que deu certo.
- **O default vem do que a dashboard já sabe**: cartão suspenso entra como
  "deixo", o resto como "pago". São ~28 linhas por mês; ninguém marca 28 itens
  todo mês. A marca do mês **ganha do flag permanente** naquele mês, que é como
  ela retoma um cartão sem desfazer a decisão geral.
- **O valor disponível é digitado por ela.** A dashboard não sabe quanto vai
  ter: além do salário entra o que o Hugo passa e o que circula com a Benetti
  UP. Sem valor informado, cai no líquido da folha e diz que está fazendo isso.
- **O fechamento** (`conferirPlano`) compara o que foi marcado contra o que de
  fato saiu, e é o que impede o plano de virar intenção velha na tela.

**A parte difícil do fechamento foi não acusar errado.** A primeira versão dizia
que a Juliane não tinha pago a escola, o IPTU e a faxina de agosto — quando a
verdade é que o extrato de agosto está incompleto e a dashboard só não enxerga.
Duas defesas, nessa ordem:

1. **`extratoIncompletoNoMes(mes)`** — se o mês tem holerite com provento e o
   extrato daquele mês não traz o crédito do salário correspondente, falta
   arquivo, não falta pagamento. Não é heurística de volume: é contradição no
   dado, e salário ela recebeu. Enquanto isso for verdade, nada daquele mês é
   dado como não pago.
2. **`extratoCobreAte()`** — conta que vence depois da última linha do extrato
   importado também não pode ser julgada.

Fatura de cartão é julgada mesmo assim: o `em_aberto` dela não depende do
extrato. Em Ago/26 o fechamento passou de "10 acusações falsas" para **uma
acusação verdadeira** (a fatura do Black, R$ 10.667,16) e 10 itens em "não dá
para conferir".

**Bug pré-existente achado nesse processo:** 5 lançamentos de agosto
(R$ 2.669,00 — locker, empréstimo da mãe, van do Luca, PIX Instituto,
transferência) estavam com `status: 'agendado'` e data já passada. `agendado` é
verdade no dia da importação, não para sempre — passada a data, o PIX aconteceu,
tanto que o extrato o lista. A tabela de vencimentos vinha mostrando como
"venceu há 9 dias" coisa que já tinha sido paga, e o fechamento os acusaria.
Corrigido na leitura (`quitado` deixou de checar o status), não no dado: o
status era verdadeiro quando foi gravado, e a correção vale para toda importação
futura sem precisar reescrever nada.

### Alerta do que falta carregar, no topo da dashboard (05/09)
A Juliane pediu um alerta no topo com o que precisa carregar porque a data já
virou. A dashboard vale o que vale o arquivo mais velho que ela leu, e nada na
tela dizia isso — extrato atrasado não erra sozinho, ele faz o mês parecer mais
barato do que é e faz o fechamento do plano acusar conta que ela pagou.

`pendenciasDeDados()` / `renderizarAlertaDeDados()`, acima das abas para
aparecer de qualquer uma. Cada item diz três coisas: **o que carregar**, **por
que a dashboard sabe que falta** e **qual número fica torto enquanto não vier**
— sem a terceira, o alerta é só uma lista de tarefas.

O que ele checa, e o limiar de cada um:

| Checagem | Dispara quando | Nível |
|---|---|---|
| Extrato incompleto | mês tem holerite e o extrato dele não traz o crédito do salário | crítico |
| Extrato parado | última linha há mais de 7 dias (crítico acima de 20) | atenção |
| Fatura do ciclo seguinte | a última fatura do cartão já venceu e não há nenhuma depois | atenção |
| Holerite do mês | **só a partir do dia 26** | atenção |
| Fatura sem lançamento | cabeçalho com total e nenhuma compra importada | atenção |

**Duas regras que mantêm isso legível:**

1. **Só aparece quando há o que fazer.** Bloco que fica sempre aceso vira papel
   de parede e para de ser lido. Tem teste para o outro lado: com uma linha de
   extrato de hoje injetada, o aviso de "parado há N dias" tem de sumir.
2. **Nunca cobrar arquivo que ainda não existe.** O salário cai no dia 25, então
   o holerite só é cobrado a partir do dia 26 (`DIA_EM_QUE_O_HOLERITE_JA_SAIU`).
   Cobrar no dia 3 seria ruído, e ruído ensina a ignorar o alerta inteiro.

Em 05/09 dispara com 3 itens: extrato de Ago/26 incompleto (crítico), extrato
parado há 8 dias, e a fatura do ciclo seguinte do 0442 (venceu 01/09). O
holerite corretamente não aparece.

### Alerta de contas a vencer no celular (09/09)
A Juliane perguntou se dá para receber alerta das contas vencendo no celular.
Dá: Routine `Contas a vencer — alerta no celular (diário, 7h)`, todo dia às 7h
de Brasília (`0 10 * * *` em UTC), sessão nova a cada disparo, com push ligado e
e-mail desligado.

**O alerta não recalcula nada em prosa.** A rotina clona o repositório e roda
`financeiro/scripts/contas-a-vencer.js --dias 3` — o mesmo cálculo da tabela de
vencimentos do Painel, em linha de comando, só leitura. Pedir ao modelo que
some os vencimentos a olho no JSON seria convidar número inventado no lugar mais
caro possível: uma notificação que ela lê antes de decidir o que pagar.

- **Não lê o VPS.** `financeiro.descontoirresistivel.com.br` é bloqueado pela
  política de saída do ambiente; a fonte é o repositório, branch
  `claude/financial-dashboard-pbj1ts` (o `main` não tem a dashboard). O dado vale
  o último push, e o alerta diz até que data o extrato enxerga.
- **`AVISAR: SIM|NAO` na segunda linha da saída.** Sem conta na janela, a rotina
  responde uma linha e para. Alerta que chega todo dia com qualquer coisa vira
  papel de parede — a mesma regra do bloco de pendências no topo da tela.
- **"Já venceu e não apareceu no extrato", nunca "você não pagou".** As duas
  guardas do fechamento do plano valem aqui: mês com extrato incompleto e conta
  que vence depois da última linha importada não são julgados.
- **Teste de que as duas visões não divergem**: a suíte roda o script e compara
  item a item (data, título, valor) com a tabela de vencimentos renderizada. São
  dois códigos separados lendo o mesmo JSON; divergir faria o alerta prometer um
  mês diferente do que a tela mostra. Verificado quebrando o script de propósito.

**Bug real achado ao testar isso, em `extratoCobreAte()`:** o extrato traz PIX
agendado com data futura, e a função filtrava só por `data <= hoje`. Passado o
dia 8, o agendamento de 08/09 vira passado e o arquivo de 05/09 — cuja última
linha real é de **04/09** — passava a alegar cobertura até o dia 8. Quatro dias
de cobertura inventada, e dentro deles o fechamento do plano acusava de não paga
uma conta (`PAG TIT INT 299`, 06/09) que o extrato nunca teve como mostrar. Quem
responde "até onde este arquivo enxerga" é a linha que **já movimentou a conta**,
então o discriminador é `status !== 'agendado'`, não a data. Corrigido nos dois
lugares (dashboard e script), com 2 testes que falham sem a correção.

### Extrato em PDF, e o boleto do Amazon que voltava a ser despesa (13/09)
A Juliane mandou o extrato do Itaú em **PDF** (período 14/08 a 13/09, emitido
13/09). Até então o importador só lia o `.xls` do internet banking.

- **`importar-extrato-itau.js` aceita os dois formatos.** O PDF é lido com
  `pdftotext -layout`; a coluna do movimento é separada da coluna de saldo pela
  **posição do número na linha**, lida do próprio cabeçalho. Ler o saldo como
  movimento criaria uma despesa de milhares de reais do nada.
- **A descrição vem cortada na largura da coluna** (`DA CPFL PTA 1007780` em vez
  de `DA CPFL PTA 10077803899`). Não atrapalha: as regras casam pelo começo do
  texto, e `CHAVE_RECORRENTE` já descarta dígitos.
- **`conferirSaldos()` confere a leitura contra o próprio extrato**: o saldo de
  cada dia tem de ser o do dia anterior mais os movimentos entre os dois. Com
  diferença acima de **R$ 1,00 o importador recusa gravar** — valor lido errado
  não entra em silêncio.
- **O último saldo do extrato é o "saldo em conta" do topo e já abate o que está
  agendado**, então o intervalo final é conferido incluindo os agendados. Sem
  isso, a diferença acusada é do tamanho dos agendamentos.
- Sobra **R$ 0,05** sem explicação em 13/09, e é do banco: as 64 linhas com data
  do PDF foram todas lidas (43 movimentos + 21 saldos), e o Itaú não itemiza
  alguns centavos de rendimento da aplicação automática.

**A conferência de saldo achou um erro de leitura no primeiro teste.** Um
estorno de **R$ 1.300,00** (`DEV PIX JULIANE FER28/08`) sumia: a quebra de
página entra como `\f` colado no começo da linha, e exigir o dia no início
absoluto da linha descartava o lançamento sem avisar. O `\f` virou espaço (não
foi removido, para as colunas não andarem um caractere).

**Dois extratos do mesmo período não podem ser somados.** Casar linha a linha
não resolve: o que estava agendado num arquivo aparece no seguinte com outra
data e outro texto (o PIX da vaga de carro estava em 12/09 no extrato de 05/09 e
saiu em **14/09** no de 13/09). Quem manda no período que cobre é o **extrato
mais novo** (`emitidoEm`, lido do "Atualização:" do XLS e do "emitido em:" do
PDF); o mais antigo só contribui com o que está fora da janela do novo — o
começo do mês que o novo não alcança e os agendamentos mais distantes que ele
ainda não lista. Assim os agendados de 15/09, 25/09, 28/09 e 28/10 sobrevivem.

**Bug real, e ele se reintroduzia sozinho a cada importação:** o boleto do cartão
Amazon liquidado como `PAG TIT INT 237` voltava a ser `despesa`/`compras`. A
regra criada em 31/08 casa o texto normalizado (`BRADESCARD`, `Cartão Amazon`),
mas o Itaú também liquida o mesmo boleto pelo código do banco, e essa variação
caía na regra antiga — escrita quando a fatura do 0013 ainda não existia
itemizada. **R$ 197,95 apareciam ao mesmo tempo como gasto no extrato e como
fatura do 0013 a pagar** (R$ 73,27 em Ago/26 e R$ 124,68 em Set/26). Os 9
valores fora da faixa do condomínio batem um a um com o total de uma fatura do
0013, então a troca para `transferencia`/`pagamento_fatura` é segura.

Teste de regressão novo, verificado quebrando o dado de propósito: **nenhum
lançamento de extrato com `natureza: despesa` pode ter o valor exato de uma
fatura vencendo na mesma semana.** É a forma genérica do erro — vale para
qualquer cartão, não só o 0013.

Regra nova: **`PIX QRS TRANSURC`** → `transporte`/Juliane. A Juliane já tinha
definido isso em 23/08, mas `regras-classificacao.json` só vale para a fatura do
cartão; quando a mesma catraca é paga por Pix, a regra tem de existir no
importador do extrato também.

**Resolvido em 13/09:** o R$ 124,68 agendado para 15/09 era ela pagando a
fatura do 0013. O cartão saiu de `pagamento_suspenso` — o pagamento foi
retomado, confirmado por ela. Em Set/26 isso não mudou número nenhum, porque a
marca do mês já dizia "pago"; vale do mês seguinte em diante.

### O plano de setembro estava só no VPS, e dois lugares o ignoravam (13/09)
Depois do deploy, o `atualizar.sh` devolveu uma edição pendente que estava
guardada no VPS: era o **plano de Set/26 que a Juliane marcou na tela em 05/09**
— orçamento de R$ 3.600, as faturas do **0013, 3711 e 3987 marcadas "pago"**
(R$ 1.206,99) e treze contas marcadas "deixo" (condomínio, as duas escolas, o
IPTU, faxina, igreja, manicure, consignado em conta e outras).

Ela existia só no VPS. Trazida para o repositório, porque é decisão dela e
porque o alerta do celular lê do repositório, não do VPS.

**Isso respondeu sozinho a pergunta que estava em aberto sobre o 0013**: o
cartão segue com `pagamento_suspenso`, e ela retomou o pagamento *neste mês* —
que é exatamente o que a marca do mês existe para permitir. Não havia
contradição no dado, havia código que não lia o plano.

**Dois lugares ignoravam o plano, e os dois mentiam de formas diferentes:**

1. **O Painel discordava de si mesmo.** `cartaoAPagar`/`cartaoSuspenso` liam
   `pagamentoSuspenso(cartao)` direto, enquanto a tabela de vencimentos logo
   abaixo já usava `decisaoDoItem`. A tabela dizia que ela vai pagar
   R$ 1.206,99 de fatura; o bloco de cima dizia que esse dinheiro não sai da
   conta. Agora os dois passam por `faturaSaiDaConta(f)`, que é `decisaoDoItem`
   aplicado à fatura. O "sai da conta" de Set/26 foi de R$ 8.359,41 para
   **R$ 9.566,40**, e o "pagamento parado" de R$ 4.404,55 para **R$ 3.197,56**
   (só o Black).
2. **O alerta do celular cobrava decisão já tomada.** `contas-a-vencer.js` não
   lia `plano_do_mes`: mandava condomínio, escola e IPTU como "já venceu e não
   apareceu no extrato" — quando ela tinha marcado os três como "deixo" — e ao
   mesmo tempo listava como "pagamento parado" as três faturas que ela marcou
   para pagar. Agora o que foi adiado sai das listas de cobrança e vai para um
   bloco próprio (**"Você decidiu deixar para depois"**), que existe só para o
   valor não sumir da tela.

**A suíte de testes apagava o plano de verdade do arquivo.** A limpeza do bloco
do plano fazia `delete dadosGlobais.plano_do_mes` e **gravava no servidor** —
escrita quando `plano_do_mes` só tinha resíduo de teste. Rodar a suíte apagou o
plano da Juliane; foi preciso recolocá-lo à mão. Agora a suíte guarda o plano
original no começo, devolve no lugar de apagar, e **um teste no fim confere que
o arquivo terminou com o plano que tinha antes**.

Três testes novos, verificados revertendo a correção (sem ela, 2 falham):
a fatura retomada no mês não aparece como "pagamento parado", o "sai da conta"
conta ela, e a suíte devolve o plano como estava. Os testes que checavam o valor
parado passaram a distinguir as duas camadas: onde o alvo é o **default**, a
expectativa vem do flag permanente (a tela é renderizada com o plano limpo de
propósito); onde o alvo é o **mês**, vem da marca.

### Quatro lançamentos identificados, e a receita que não é renda (13/09)
A Juliane respondeu as quatro perguntas que estavam abertas depois da
importação do extrato de setembro.

- **Cartão Amazon (0013): pagamento retomado.** O R$ 124,68 agendado para 15/09
  era ela pagando a fatura. `pagamento_suspenso: false` em `configuracoes.json`,
  com a data e o motivo na `observacao`. Não mudou nenhum número de Set/26 — a
  marca do mês já dizia "pago" — e vale do mês seguinte em diante.
- **PIX de R$ 600 para Karina (14/09): mesma ajuda de custo** já confirmada em
  30/08 para o de R$ 2.500. A regra existente já classificava certo.
- **PIX de R$ 100 da Symara (08/09): desapego.** Ela vendeu roupas usadas dos
  filhos e a Symara pagou. Categoria nova **`venda_usados`**.
- **PIX de R$ 10 (10/09): um doce comprado de um amigo.** `alimentacao`/Juliane.

**`venda_usados` entra como receita e fica fora do rendimento tributável.**
Venda de bem pessoal usado abaixo do preço de compra não gera ganho de capital,
então contar aqui inflaria a base do IRPF dela. Somada à lista que já existia:
`CATEGORIAS_RECEITA_NAO_TRIBUTAVEL = ['restituicao_irpf', 'venda_usados']`.
Teste novo, verificado tirando a categoria da lista: a tela passa a mostrar
R$ 90.385,33 de rendimento tributável no lugar de R$ 90.285,33.

**Duas regras novas no importador do extrato, e as duas com o sentido travado.**
`PIX TRANSF Symara` só casa na **entrada** — se um dia ela mandar dinheiro *para*
a Symara é outra coisa, e a regra não pode carimbar o motivo errado. O Pix do
doce não tem nome, só um pedaço do documento do recebedor (`55.873`), então a
regra fica presa ao identificador e à **saída**.

Isso precisa ser regra, e não classificação manual: a mesclagem do importador
substitui todo lançamento de extrato dos meses relidos, então correção feita à
mão no lançamento some na importação seguinte.

**Confirmado depois (13/09):** o Pix de R$ 15,00 de 05/03 para o mesmo recebedor
`55.873` também era doce — *"sempre quando é feito pra esse recebedor é doce"*.
A ressalva saiu da regra.

**`PIX TRANSF INSTITU` é doação ao Instituto dos Cegos de Campinas**, R$ 20,00
todo dia 27 desde março. Regra nova, `doacao`/Juliane. Não deduz no IR: a lei só
permite doação a fundo da criança e do idoso, Rouanet, audiovisual, desporto e
PRONAS/PRONON. A regra não filtra valor — o Pix de 02/03 veio R$ 40,00 em vez
dos R$ 20,00 de sempre, e é o mesmo recebedor.

Sobrou **1 lançamento sem regra** nos meses relidos: `PIX TRANSF FERNAND`
(17/08, R$ 20,00).

### `--reclassificar`: regra nova alcançando o que já está gravado (13/09)
Regra nova só pega lançamento que passe pelo importador de novo, e a mesclagem
só substitui os meses dos arquivos informados. Quando a Juliane identifica um Pix
antigo — a doação ao Instituto dos Cegos, que vinha desde março — o arquivo
daquele mês muitas vezes não existe mais para reler, e corrigir o lançamento à
mão não resolve: na próxima importação daquele mês a correção some.

`node scripts/importar-extrato-itau.js --reclassificar [--aplicar]` reaplica as
regras ao que já está no `financeiro.json`, sem precisar de arquivo nenhum.

- **Só mexe no que está em `nao_classificado`.** Classificação que alguém
  decidiu e que nenhuma regra cobre não pode ser sobrescrita por este caminho.
- Imprime o que mudou, de → para, e lista o que continua sem regra.
- Na primeira rodada tirou **9 lançamentos** de "não classificado": as 6 doações
  ao Instituto (mar a ago), o doce de R$ 15,00 de março, e **duas vendas de
  desapego para a Symara que ninguém tinha notado** (R$ 100,00 em 11/06 e
  08/07, iguais à de setembro).

**Aviso novo na mesclagem, e a regra que ele não impõe.** Classificar à mão é
legítimo e às vezes é o único caminho certo — o mesmo texto pode significar
coisas diferentes, como "COLEGIO", que já foi mensalidade e ballet. O problema
nunca foi a prática, foi o silêncio: essa classificação vive só dentro do
lançamento e a mesclagem troca todos os do mês relido. Agora o importador conta
quantas vão se perder e lista as primeiras, para quem está importando decidir o
que vira regra.

Escrevi antes um teste exigindo que **todo** lançamento de extrato classificado
viesse de regra. Ele falhou com 61 casos e estava errado em existir: contradizia
uma decisão já documentada neste arquivo. Trocado pelo aviso, que informa em vez
de proibir.

**Restam 58 lançamentos de extrato sem regra em 2026** (jan a ago), a maioria Pix
com nome de pessoa. Dois deles se repetem todo mês e valem pergunta:
`PIX TRANSF ASSOCIA` (R$ 20,00, todo dia 25) e `PAG TIT INT 299` (valor varia de
R$ 20,00 a R$ 232,63) — este último é o que o alerta do celular vem acusando
como vencido.

### Conta recorrente encerrada: o histórico não sabe que algo acabou (13/09)
A Juliane listou quatro contas e disse: *"pode tirar das próximas contas, não
vou mais pagar essas despesas"* — **oferta à igreja** (R$ 50, dia 18),
**manicure** (R$ 100, dia 18), **PIX TRANSF ASSOCIA** (R$ 20, dia 25) e a
**doação ao Instituto dos Cegos** (R$ 20, dia 27).

`perfilDasRecorrentes()` olha só para trás, e o passado não avisa que algo
acabou: a oferta apareceu em 8 meses seguidos, então continuaria sendo prometida
para sempre. **Prometer gasto que não vai existir é o mesmo erro de prometer
renda que não vem** — só que ao contrário, e faz o mês parecer mais apertado do
que é.

**`configuracoes.json` → `recorrentes_encerradas[]`**: `chave` (a mesma
`CHAVE_RECORRENTE`), `descricao`, `encerrada_em`, `motivo`. Fica na configuração
pelo mesmo motivo dos cartões e das contas cadastradas: "parei de pagar isso" é
decisão que muda, não pode exigir editar código.

**Isto não é `pagamento_suspenso` nem `em_pagamento: false`, e a diferença
importa.** Lá a obrigação continua e o saldo cresce, por isso aquelas telas
mostram o valor à parte com aviso de juros. Aqui não há obrigação nenhuma:
oferta, manicure, associação e doação simplesmente deixam de acontecer. Por isso
a linha some do total e **o valor não aparece em lugar nenhum** — mostrar um
número inventaria uma dívida que não existe.

**O que aparece é o nome.** Uma linha discreta, sem valor, no Painel e no alerta
do celular: *"Não entram mais na previsão, porque você parou de pagar: ..."*. Sem
ela a linha sumiria e, daqui a três meses, ninguém lembraria por quê.

**`encerrada_em` não é decoração.** A projeção só para dali para frente; mês
anterior com extrato incompleto continua podendo projetar o que de fato existia
naquela época.

Efeito em Set/26: a conta recorrente prevista caiu de R$ 3.270,99 para
**R$ 3.080,99**, e o "sai da conta" de R$ 9.566,40 para **R$ 9.376,40** — os
R$ 190,00 exatos das quatro.

3 testes novos, verificados revertendo o filtro (sem ele, 4 falham): as quatro
saem da lista de vencimentos, **o histórico continua conhecendo as quatro** (o
que parou foi a projeção, não o dado), e a tela diz o nome de cada uma em vez de
só sumir com elas. O teste que recalcula o "sai da conta" por fora também
aprendeu a regra, senão ele passaria a divergir da tela.

### A quarta conta: corrente do Bradesco, e o limite que cobrava em silêncio (14/09)
A Juliane mandou o extrato de uma conta que a dashboard **não conhecia**:
**Bradesco, ag. 2389, c/c 555440-3**. Movimento baixíssimo — 6 lançamentos em
dois meses — mas é por ela que sai o **débito automático de alguns cartões
Bradesco**, e o saldo não cobria.

O que o extrato conta, em ordem:

| Data | O quê | Valor |
|---|---|---|
| 16/07 | saldo de abertura, já devendo | −R$ 4,31 |
| 04/08 · 05/08 | IOF e encargo do limite | −R$ 0,23 |
| 17/08 | **débito da fatura do 3987** | −R$ 259,49 |
| 02/09 · 08/09 | IOF e encargo do limite | −R$ 13,59 |
| 14/09 | Pix dela mesma, quitando | +R$ 278,00 |

**Os R$ 259,49 batem exatamente com a fatura 3987 de Ago/26**, que já estava
gravada como paga desde a importação das faturas do Bradesco — a dashboard sabia
que tinha sido paga, não sabia **de onde**. Entra como
`transferencia`/`pagamento_fatura`: as compras já estão lançadas uma a uma.

**O que era invisível são os R$ 13,82 de juros e IOF do limite.** Despesa de
verdade, `encargos_financeiros`, e cara: o encargo saltou de **7,73% para 8,00%
ao mês** entre agosto e setembro — na casa de 150% ao ano. A conta ficou negativa
por quase dois meses por causa de uma fatura de R$ 259,49.

`scripts/importar-extrato-bradesco-cc.js`, com a mesma disciplina dos outros:

- **O PDF imprime "Saldo" sem sinal**, e nesta conta o saldo fica negativo quase
  o tempo todo — cada débito faz o número impresso **subir**. Ler como positivo
  inverteria a conta inteira. Em vez de supor, o script **tenta os dois sinais
  para o saldo inicial e fica com o que reproduz todos os saldos impressos**;
  se nenhum fechar, não grava. Ele descobriu sozinho que a conta começa negativa.
- A descrição quebra em três linhas (`ENCARGOS LIMITE DE CRED` em cima,
  `ENCARGO - 08,00%` embaixo, só o número no meio) — remontada das vizinhas,
  como já era preciso fazer na fatura do Bradesco.

**O teste do boleto duplicado passou a valer para qualquer extrato de conta**
(`/^extrato_/`), não só o do Itaú. Era a mesma armadilha em outra conta:
verificado quebrando de propósito, ele acusa `2026-08-17 R$ 259,49 GASTOS CARTAO
DE CREDITO = fatura 3987 Ago/26`.

A conta entrou em `configuracoes.json` → `contas_origem`, com o que se sabe dela.

### Uma fatura, dois cartões — e a reimportação que somava em vez de substituir (15/09)
A Juliane mandou a **fatura fechada do Bradesco de 15/09**, e ela corrigiu um
número que estava R$ 188,66 barato demais.

O que estava gravado vinha do **extrato "EM ABERTO" de 30/08**: uma foto do
ciclo enquanto ele ainda enchia. A fatura fechada do mesmo ciclo traz as compras
do fim do período (31/08 e 01/09) e o total definitivo.

| | antes (foto de 30/08) | agora (fatura de 15/09) |
|---|---|---|
| 3987 Set/26 | R$ 767,41 · 22 lançamentos | **R$ 887,40 · 25** |
| 3711 Set/26 | R$ 314,90 · 5 lançamentos | **R$ 383,57 · 6** |

**O documento é um só e cobra dois cartões**: o do titular (3987) e o adicional
(3711), cada um com seu bloco e seu subtotal, somando o total da fatura de
R$ 1.270,97. O leitor lia tudo como um cartão só e jogava a compra do adicional
na conta do titular. Agora `ler-faturas-bradesco.py` devolve **uma fatura por
cartão cobrado**, e ganhou uma segunda conferência: **a soma dos subtotais tem
de dar o total impresso** — é o que garante que nenhum bloco ficou de fora.

Três detalhes de leitura que só apareceram com este PDF:

- **`Saldo anterior......... R$ 259,49`** — o resumo preenche o espaço com
  pontos até o valor, e a regex só aceitava espaço. Sem achar o saldo, a
  identidade da fatura não fechava e o importador recusava um PDF perfeito.
- **`Número do Cartão 4532 XXXX XXXX 3987` é cabeçalho de página**, não início
  de bloco. Casar nele abria um bloco vazio antes do primeiro cartão.
- **O pagamento da fatura passada vem impresso antes do primeiro marcador**, o
  que abre um bloco implícito do mesmo cartão. Blocos do mesmo número são
  juntados no fim.

**O subtotal impresso do titular já inclui o saldo anterior**: 259,49 + 627,91 =
887,40. Então a identidade de sempre (`total = saldo anterior + soma dos
lançamentos`) vale por cartão, e o saldo anterior fica com o cartão que carregava
a dívida — o bloco que traz o pagamento. Ratear entre os dois seria inventar um
número que a fatura não diz.

**Dois bugs de verdade no importador, e o segundo eu mesmo criei:**

1. **A reimportação somava as duas leituras.** O cabeçalho da fatura já era
   substituído; os lançamentos não. Com a fatura fechada chegando por cima da
   foto em aberto, o 3711 passou a somar **R$ 698,47 numa fatura de R$ 383,57**.
   Corrigido com a mesma regra do importador do extrato: o que é relido é
   substituído, não acrescentado.
2. **A purga na ordem errada esvaziou 9 faturas.** Na primeira tentativa ela
   rodava no fim, depois de `existentes` já ter sido montado — então todo id
   repetido era tratado como "já existe", o lançamento novo não chegava a ser
   gerado, e a purga apagava o antigo sem repor. O 0013 inteiro e três faturas do
   3987 ficaram com cabeçalho e **zero compra**. A purga passou para antes de
   `existentes`, que é onde a ordem faz sentido.

E **o extrato em aberto é descartado quando a fatura fechada do mesmo ciclo
chega** — com aviso dizendo de qual valor para qual. Sem isso, a foto de 30/08
continuaria mandando sobre a fatura de 15/09.

2 testes novos, verificados quebrando o dado dos dois jeitos (5 testes falham em
cada): a soma dos lançamentos de uma fatura nunca passa do que ela cobra, e
nenhuma fatura já importada fica sem lançamento depois de reimportar. São as
formas genéricas dos dois erros.

Efeito em Set/26: o "sai da conta" foi de R$ 9.376,40 para **R$ 9.578,65**.

### A chave da recorrente fundia boletos diferentes num só (17/09)
A Juliane cobrou o alerta: *"não existe nenhum título de 134,00, nem nada pago
em 06/09"*. Ela estava certa, e o erro era meu: **nunca existiu um boleto de
R$ 134,00 com o nome "PAG TIT INT 299"** — aquela linha era a fusão de três
boletos distintos.

`CHAVE_RECORRENTE` descartava **todo dígito** da descrição. Isso existe por um
motivo real: o Itaú cola a data no fim do texto (`PIX TRANSF ASSOCIA25/01`), e
sem descartá-la a mesma conta viraria uma chave nova todo mês. Só que o código
depois de `PAG TIT INT` **é dado, não ruído** — é o banco de liquidação, e este
arquivo já documentava que beneficiários diferentes usam códigos diferentes.
Descartando os dígitos, `PAG TIT INT 299`, `PAG TIT INT 364` e `PAG TIT INT 001`
viravam o perfil único `pag tit int`, com 9 lançamentos de 4 meses:

- a **mediana** dos 9 dava **R$ 134,00** — que é o valor do **364**, não do 299;
- o **rótulo** vinha do `exemplo`, o primeiro do grupo, que era o **299**;
- o **dia** vinha da mediana dos dias dos três, dando **06**.

Ou seja: nome de um boleto, valor de outro, dia de nenhum. A tela prometia todo
mês uma conta que não existe em lugar nenhum. Era um número inventado com
aparência de fato — exatamente o que a "regra de ouro dos dados" existe para
impedir, só que por um caminho que ela não previa.

A chave agora descarta **só a data colada no fim** (`\d{2}/\d{2}$`) e preserva o
resto dos dígitos. Corrigido nos três lugares que têm cópia própria da regra:
`public/index.html`, `scripts/contas-a-vencer.js` e a que o
`testar-dashboard.js` recalcula por fora.

Efeito: o 299 passou a projetar **R$ 68,55 no dia 5** (mediana só dele), o 364
caiu abaixo do piso de 3 meses e sumiu da projeção, e o "já venceu" de setembro
foi de R$ 1.529,65 para **R$ 1.464,20**.

Teste novo, na forma genérica do erro e **verificado revertendo a correção**
(sem ela, 4 testes falham e o novo nomeia as duas fusões): **duas descrições que
o extrato distingue não podem cair na mesma chave** — comparando o texto sem a
data, e sem caixa, para que variações como `PIX TRANSF Isabela` x
`PIX TRANSF ISABELA` continuem sendo a mesma conta de propósito.

**O que os três boletos são continua sem resposta**, e agora dá para perguntar
direito, um de cada vez:

| Código | Quando | Quanto |
|---|---|---|
| **299** | 05/02, 05/03, 06/04, 05/05 | R$ 232,63 · 20,00 · 78,80 · 58,29 — **R$ 389,72** |
| **364** | 30/03, 28/04 | R$ 134,00 · 134,00 — **R$ 268,00** |
| **001** (fora da faixa da escola) | 02/03, 31/03, 30/04 | R$ 139,40 · 139,40 · 154,73 — **R$ 433,53** |

**Os três pararam de aparecer, e o extrato cobre esse período inteiro** (jun,
jul e ago vão até o último dia do mês). O 299 não aparece desde 05/05. Isso é
forte indício de que acabaram — mas "acabou" é decisão dela, não dedução minha:
enquanto ela não confirmar, o 299 segue sendo projetado, e o caminho de tirá-lo
é `recorrentes_encerradas[]`, não apagar dado.

**Fica a pergunta de desenho, ainda em aberto:** conta que não aparece há 4
meses continuar sendo prometida é o mesmo erro de prometer renda que não vem.
`perfilDasRecorrentes()` só olha para trás e não tem noção de "parou". Um piso
de recência resolveria sozinho os casos como este — mas mexeria em toda conta
projetada, então precisa ser decidido com ela antes.

### Duas contas com o mesmo nome: a regra de classificação apagava a distinção (23/09)
A Juliane cobrou: *"tem contas que você não tá considerando, que aconteceu em
setembro e são recorrentes: 08/09/2026 Claro — telefone e internet R$ 149,80 /
14/09/2026 Aluguel da vaga de carro R$ 200,00"*. A vaga já estava certa. A Claro
não: ela paga **duas** contas da operadora todo mês desde janeiro e a tela
prometia **uma**.

`DA CLARO BL/IT 12778020` (internet, dia 5, ~R$ 144,80) e `DA CLARO CELULAR
21175` (celular, dia 20, ~R$ 74,00) são duas linhas distintas do extrato — e a
regra de classificação reescreve as duas como **"Claro — telefone e internet"**.
Como `CHAVE_RECORRENTE` sai da descrição **já reescrita**, as duas caíam no
mesmo perfil: a mediana era a do celular e a projeção mostrava R$ 74,90 onde
existem R$ 218,76.

**É o mesmo erro do `PAG TIT INT` por outro caminho.** Lá a chave apagava os
dígitos que distinguiam os boletos; aqui a regra apaga a distinção **antes** de
a chave ver. O mesmo aconteceu com o cheque especial do Itaú (`IOF` e
`JUROS LIMITE DA CONTA` viram os dois "Juros e IOF do cheque especial") e com o
limite do Bradesco.

**A chave em si não muda, e isso é a restrição do problema.**
`recorrentes_encerradas[].chave` e `plano_do_mes[].itens` guardam chaves
derivadas do texto reescrito — mexer na chave ressuscitaria as quatro contas que
ela mandou encerrar e apagaria as decisões de setembro. O que muda é que uma
família com mais de uma linha de banco vira **mais de um perfil**, com sufixo
estável (`claro telefone e internet#da claro celular 2`). Família com uma linha
só — a esmagadora maioria — mantém a chave idêntica.

`agruparPorLinhaDeBanco()` separa pela descrição **original do banco**
(`descricao_original`), com duas fusões que existem para não inventar conta nova:

1. **Prefixo** — o PDF corta a descrição na largura da coluna, e
   `DA CLARO CELULAR 21175` aparece também como `DA CLARO CELULAR 2`. Uma sendo
   começo da outra, é a mesma conta.
2. **Meses disjuntos** — `DA CLARO BL/IT` aparece de jan a jul e `DA CLARO S.A.`
   só a partir de set, nunca no mesmo mês: é a mesma conta renomeada pelo banco.
   Duas contas de verdade **convivem** todo mês, e é isso que as distingue.

**A correção ficou pela metade na primeira tentativa, e a metade que faltava
acusava a Juliane de não pagar.** O perfil passou a usar a chave com sufixo, mas
`jaLancadaNoMes()` continuou procurando a chave sem sufixo — as duas não casavam
e o alerta do celular listou as duas contas da Claro e o IOF de setembro como
*"já venceu e não apareceu no extrato"*, estando as três no extrato. Quem
responde *"esta linha e aquela são a mesma conta?"* é a identidade da linha no
banco, e ela não depende de a conta ser projetável nem de que caixa saiu — por
isso `indiceDeChavesRecorrentes()` é montado sobre **todos** os lançamentos de
caixa e serve às duas perguntas. Corrigido nos três lugares que têm cópia da
regra (`public/index.html`, `scripts/contas-a-vencer.js` e o recálculo
independente da suíte).

**Teste novo, na forma genérica do erro, e ele tem um par.** O teste que já
existia (*"duas descrições que o extrato distingue não podem cair na mesma
chave"*) compara `descricao` — o texto **já reescrito** — então era cego
justamente para este caso. O novo diz: **duas linhas de banco que aparecem no
MESMO mês são duas contas e não podem dividir uma chave**. O mesmo mês é o que
prova que não é renomeação: uma conta só não é cobrada duas vezes no mesmo mês
por linhas diferentes. O par é o de sempre — **tem de existir família separada
em mais de uma linha**, senão o primeiro passaria vazio para sempre e a Claro
voltaria a ser uma conta só sem ninguém notar.

**Verificado quebrando o código de propósito**: sem a separação, **9 testes
falham** e o novo nomeia os culpados um a um (Claro em 8 meses, cheque especial
em 4, limite do Bradesco em 2). Suíte em **477 testes**, `conciliar.js` íntegro.

Efeito na previsão: a Claro deixou de ser R$ 74,90 e passou a ser **R$ 144,80 no
dia 5 + R$ 73,96 no dia 20**; o cheque especial, **R$ 27,31 no dia 3 + R$ 67,81
no dia 26**.

**Fica em aberto, e vale perguntar a ela:** `DA CLARO BL/IT` (jan–jul) e
`DA CLARO S.A.` (set) estão sendo tratadas como a mesma conta pela regra dos
meses disjuntos. É o mais provável — o banco renomeou —, mas é dedução, não
fato.

### O Visa do Bradesco em aberto, lido de screenshot e provado pela aritmética (23/09)
A Juliane cobrou: *"não achei a fatura do visa do bradesco que já está em quase
3k"*. Não estava mesmo — o último ciclo gravado dos dois Visa era o de **Set/26**
(R$ 887,40 + R$ 383,57, pagos por débito em 15/09). O ciclo que vence **15/10**
nunca chegou: o arquivo que ela subiu em 22/09 (`BradescoCartoes...`) traz **só o
cartão Amazon**, e o `Bradesco_Fatura-...195158.pdf` é a fatura **fechada de
15/09**, que já estava gravada.

Depois ela mandou **screenshots** do `Bradesco_ExtratoFaturaAberta-22-09-2026.pdf`
— o arquivo em si nunca subiu.

**Ler número de screenshot só vale se o próprio documento provar a leitura.** Os
47 lançamentos do 3987 transcritos das imagens somam **R$ 2.080,36**, que é
exatamente o `Total para: JULIANE F BENETTI` impresso, e a identidade da fatura
Bradesco fecha (`saldo anterior 1.270,97 + pagamento −1.270,97 + compras`). De
quebra, a aritmética resolveu uma dúvida da própria imagem: o
`SAVEGNAGO 39,07` que aparece **duas vezes** no screenshot é a emenda da
rolagem, não uma compra repetida — com ele a soma estoura em exatamente R$ 39,07.

- **O `SALDO ANTERIOR` impresso é campo de cabeçalho, não lançamento.** Ele já
  aparece como linha no extrato do app; contá-lo nos dois lugares dobraria a
  dívida rolada.
- O 3987 de Out/26 entrou **completo e itemizado**, pelo caminho normal
  (`/tmp/bradesco-abertos.json` + `importar-faturas-bradesco.py`, que recusa
  gravar o que não fecha).

**Defeito real que a reimportação expôs: um pagamento quitava mais do que a
fatura que ele paga.** O documento do Bradesco cobra dois cartões e imprime o
débito inteiro dentro do bloco de **um** deles — os R$ 1.270,97 de 15/09 são
887,40 do 3987 mais 383,57 do 3711. A regra casava `pagamentos` da fatura
seguinte contra o total do **mesmo** cartão, então o 3987 de Set/26 ficava com
`em_aberto` de **−R$ 383,57**: dívida negativa, que não existe. Agora
`pago = min(pagamento, total da fatura)` — um pagamento nunca quita mais do que
a fatura que está pagando.

**O 3711 ficou como cabeçalho sem lançamento, de propósito e marcado.** O bloco
dele começa no fim da página 3 e não aparece em screenshot nenhum; o valor
(**R$ 144,24**) veio **dela**, não de arquivo. Campos novos:
`sem_itemizacao: true` e `total_fonte` dizendo a procedência. É o mesmo estado
já documentado em 31/08 ("a dashboard sabe *quanto*, não sabe *em quê*"), só que
agora declarado no dado em vez de implícito.

**Dois testes existentes quebraram, e estavam certos em quebrar** — foram
escritos para pegar fatura que ficou vazia por acidente (a purga na ordem errada
de 15/09). Passaram a **dispensar** a fatura marcada, e a marca ganhou dois
guardas próprios para não virar a forma de calá-los:

1. **Fatura marcada "sem itemização" não pode ter lançamento nenhum** — na que
   tem, a marca seria mentira e esconderia de novo o estrago que o teste vigia.
2. **Ela tem de declarar de onde veio o total** (`total_fonte`) — é o único
   número desta base que não pode ser conferido contra nada.

Verificado pondo a marca numa fatura com lançamento: os dois falham. Suíte em
**493 testes**, `conciliar.js` íntegro.

**A conta não fechou com o que ela disse, e isso fica registrado em aberto:**
2.080,36 + 144,24 = **R$ 2.224,60** (R$ 2.417,68 com o Amazon), não "quase 3k".
Pode ser o defeito já conhecido do app, que imprime dois totais que discordam
(30/08 e 22/09), ou outro número que ela viu. Só o PDF resolve.

**E os dois Visa continuam marcados `pagamento_suspenso` desde 31/08, o que
provavelmente não é mais verdade:** as faturas de Set/26 dos dois foram pagas
**por débito automático** em 15/09. Débito automático é diferente do Black: sai
sozinho, marcado ou não. Enquanto o flag estiver ligado, a dashboard deixa
R$ 2.224,60 fora do "sai da conta" de outubro. Decisão dela, como foi com o
0013 — perguntado, não mudado por dedução.

Regras novas no importador do Bradesco, no nível da categoria (a pessoa segue o
padrão que farmácia já usava nesta fonte): `RD SAUDE|DROGASIL|RAIA` e
`HOSPITAL|CLINICA|LABORATORIO` → `saude`/Família; `PADARIA|PANIFIC|CONFEITARIA`
→ `alimentacao`/Família. Sobraram **12 lançamentos, R$ 384,61** sem
classificação, à espera dela: AdeiltonJose, Elas Belezaria II, Gisele Finardi
Gondim, M S P Comercio de Alim (2), Maravilhas do Lar, Parque Dom Pedro (2),
Via Colinas (2), Vila Mimosa (2).

### O 3711 é cartão virtual: ler por número, cobrar junto (23/09)
A Juliane corrigiu: *"os 2 cartões do bradesco que você está considerando
separados, eles fazem parte da mesma fatura, só a numeração do cartão que mudou
num determinado período"*. **A primeira metade estava certa e a segunda não
era o que o dado mostrava** — e dizer isso antes de mexer valeu a pena, porque
ela respondeu o que faltava: *"foi o cartão virtual que eu gerei e estou
usando, o 3711"*.

O que o dado dizia contra a renumeração:

| | Lançamentos | Período |
|---|---|---|
| **3987** | 87 | 01/06 a 20/09, contínuo |
| **3711** | 6 | 08/08 a 30/08 apenas |

Renumeração faz o número antigo parar. O 3987 não parou: os dois têm compra
nos **mesmos dias** (08/08 e 15/08), e os 6 lançamentos do 3711 são todos
compra online (Mercado Livre, Shopee, Mercado Pago, TikTok Shop) — o padrão de
cartão virtual, confirmado por ela.

**Onde ela estava certa é o que importava: é uma fatura só.** Um documento, um
vencimento, um débito — os R$ 1.270,97 de 15/09 quitaram os dois blocos. E essa
era a causa-raiz do bug corrigido horas antes: o pagamento inteiro casado
contra o total de **um** dos dois deixava o 3987 de Set/26 com `em_aberto` de
−R$ 383,57.

**Ler por número, cobrar junto** — e as duas metades têm motivo próprio:

- **A leitura continua separada** porque a fatura imprime um subtotal por
  bloco, e é só por ele que se sabe de quem é cada compra. Ler os dois como um
  cartão só foi exatamente o erro de 15/09, que jogou a compra de um na conta
  do outro.
- **A cobrança é uma só** porque é uma só. `faturasDeCobranca()` agrupa por
  cartão de cobrança + mês e soma total, pago e em aberto; o Painel e o
  `contas-a-vencer.js` passaram a trabalhar sobre a fatura **como ela é
  cobrada**. Set/26 e Out/26 deixaram de mostrar duas linhas: Out/26 é
  **R$ 2.224,60** numa linha só, rotulada "(com o virtual 3711)".

**`configuracoes.json` → `cartoes[].agrupa_cobranca_com`**, como toda decisão
que muda com o tempo. `virtual: true` e a `observacao` guardam o que ela disse
e quando.

**A marca do mês não foi reescrita.** `plano_do_mes` de Set/26 guarda
`fatura|3711|Set/26` e `fatura|3987|Set/26`, gravadas por ela em 05/09, quando
eram duas. Trocar a chave apagaria decisão dela — a mesma razão pela qual
`CHAVE_RECORRENTE` não pode mudar. `decisaoDaFatura()` consulta a chave do
grupo e, na falta dela, **a marca antiga de qualquer número cobrado naquela
fatura**.

`fracaoEmpresaDaFatura()` passou a ler `f.cartoes` em vez de `f.cartao`: com um
número só, as compras do virtual ficariam de fora e a fração sairia da parte
errada da fatura.

10 testes novos, **verificados quebrando o código de propósito** (com
`faturasDeCobranca` devolvendo a lista intacta, 5 falham): o virtual não
aparece como fatura própria, a fatura cobrada reúne os dois números, e o valor
é a soma exata dos dois blocos — juntar a cobrança não pode perder nem dobrar
dinheiro. Mais o par de sempre, **tem de existir cartão virtual cadastrado e
mês em que os dois têm fatura**, senão os outros passariam vazios e o
agrupamento sumiria sem ninguém notar. Suíte em **503 testes**, `conciliar.js`
íntegro.

**Continua em aberto, e é decisão dela:** os dois seguem com
`pagamento_suspenso` desde 31/08, mas a fatura de Set/26 foi paga por **débito
automático** em 15/09. Débito automático sai sozinho, marcado ou não — enquanto
o flag estiver ligado, a dashboard deixa R$ 2.224,60 fora do "sai da conta" de
outubro e o dinheiro sai mesmo assim.

### Três decisões dela, e duas eram tipos que a dashboard não sabia guardar (23/09)
Depois de ver a conta de outubro — R$ 4.607,03 disponível contra R$ 9.482,10 de
compromisso, falta de R$ 4.875,07 — a Juliane decidiu três coisas. A primeira
era só configuração; as outras duas exigiram conceitos novos.

**1. Visa do Bradesco: pagamento retomado.** `pagamento_suspenso: false` no 3987
e no 3711. O motivo é o que importa para a próxima vez: **a fatura sai por
débito automático**, e débito automático é diferente do Black — sai sozinho,
marcado ou não. Manter o flag ligado escondia do planejamento R$ 2.224,60 que
ia sair de qualquer jeito. (E a conta corrente Bradesco tinha R$ 0,41: em
setembro ela cobriu com um Pix de R$ 1.271,00 no próprio dia 15.)

**2. Compromisso que ela nunca adia.** *"o empréstimo da minha mãe sempre será
pago"*. A Cenira tomou o crédito no próprio nome para emprestar à filha —
atrasar aqui não cobra juros de banco, cobra da mãe. `configuracoes.json` →
**`compromissos_inadiaveis[]`** (`chave`, `descricao`, `definido_em`, `motivo`).

**Isso não muda soma nenhuma**, e é de propósito: conta recorrente já entra como
"pago" por padrão. Existe para a decisão ficar **onde é lida** — a linha vem
marcada "compromisso fixo, você não adia" no Painel e no alerta — e para nenhuma
proposta de corte futura voltar a listá-la. Eu tinha acabado de propor adiar
justamente essa conta.

**3. Conta adiada com data para acertar.** *"a escola do Luca vou acertar em
dezembro, até lá fica em aberto"*. **`recorrentes_adiadas[]`**: `chave`,
`descricao`, `adiada_desde`, `acertar_em`, `motivo`.

**É o oposto de `recorrentes_encerradas`, e confundir as duas custa caro nos
dois sentidos.** Lá a obrigação deixa de existir, então mostrar um valor
inventaria uma dívida — por isso aquele bloco mostra só o nome. **Aqui a
obrigação continua e acumula**, então esconder o valor é que seria mentira.
Também não é `pagamento_suspenso` nem `em_pagamento: false`, que não têm data de
fim: aqui existe mês marcado, e é ele que decide até quando a linha sai da conta.

O comportamento tem duas metades, e o teste também:

- **Nos meses adiados** a linha sai do "sai da conta" (`somaPrevistas` e
  `meuDinheiro` a excluem, como já faziam com a conta paga por outro caixa),
  **nunca é acusada** de "não apareceu no extrato", e aparece na tela com valor
  e com a data do acerto.
- **No mês do acerto ela volta somada.** `mesesNoAcerto()` conta do mês em que o
  adiamento começou até o do acerto, inclusive: Out + Nov + Dez = **3 ×
  R$ 545,66 = R$ 1.636,98** em Dez/26. Prometer uma parcela só em dezembro
  seria o mesmo erro de prometer gasto que não existe, ao contrário.

`adiada_desde: 2026-10-01` não é decoração: **Set/26 continua como estava**, sem
adiamento, porque a decisão é de 23/09 e setembro já tinha sido marcado "deixo"
por outro motivo. Se a escola de setembro também entrar no acerto de dezembro, o
número passa a R$ 2.182,64 — mas isso é dela dizer, não dedução minha.

Implementado nos três lugares que têm cópia da regra (`public/index.html`,
`scripts/contas-a-vencer.js` e o recálculo independente da suíte, que **falhou
com razão** na primeira rodada: R$ 23.741,28 contra R$ 23.195,62 da tela,
exatamente os R$ 545,66).

9 testes novos, **verificados desligando `adiamentoDe` de propósito** (3 falham,
incluindo o recálculo do "sai da conta"): a conta adiada é marcada como tal, o
nome continua na tela, a tela diz quanto e até quando, ela volta somada no mês
do acerto valendo N× a parcela, e o compromisso fixo vem marcado e nunca é
adiado ao mesmo tempo. Mais os dois pares de sempre — **tem de existir conta
adiada e compromisso fixo cadastrados**, senão os outros passariam vazios.
Suíte em **512 testes**, `conciliar.js` íntegro.

### O plano de Out/26, e o dinheiro do Azul cobrindo conta pessoal (23/09)
*"eu decidi que vou pagar as escolas e o condomínio, vou usar o dinheiro do
cartão azul e vou deixar o cartão da azul sem pagar"*. Primeiro plano gravado
para um mês inteiro antes de ele começar.

**O 3794 Azul virou `pagamento_suspenso: true`** — não por atraso, por escolha:
o dinheiro que quitaria a fatura (R$ 15.128,18, conta da Benetti UP no Nubank)
vai cobrir conta pessoal. É o inverso do fluxo já documentado em 30/08, quando
empréstimo pessoal do Mercado Pago pagou fatura da empresa. O dinheiro circula
nos dois sentidos, e esta é mais uma volta.

**`plano_do_mes['Out/26']`**: 23 itens, orçamento R$ 7.809,69 — R$ 6.155,54 de
conta de casa e utilidade, mais as duas faturas que ela paga (Visa Bradesco por
débito automático e Amazon). Fora: as três faturas paradas (R$ 27.962,10), o
IPTU, a faxina e a escola do Luca.

**A aritmética que o plano assume, e que precisa estar escrita:** salário de
25/09 + 25/10 menos o saldo negativo dão **R$ 4.607,03**. O plano custa
R$ 7.809,69. Ele só fecha trazendo **~R$ 3.202,66 do caixa da Benetti UP** — e
é por isso que o `orcamento` foi gravado como o custo do plano, com a
`observacao` dizendo de onde vem a diferença. Sem essa nota, o número pareceria
dinheiro que ela tem.

**Duas suposições marcadas como tal na `observacao`:** locker (mantido) e
faxina/IPTU (deixados, como em setembro) — ela não falou dos três, e seguir o
padrão do mês anterior é diferente de ela ter decidido.

**E uma contradição de 20 minutos, que não foi resolvida por dedução:** às 23h
ela disse *"a escola do Luca vou acertar em dezembro"*; em seguida, *"vou pagar
as escolas"*, no plural. O adiamento do Luca foi **mantido** — é a instrução
mais específica e mais recente sobre aquela conta — e a pergunta foi devolvida
a ela em vez de escolhida em silêncio. O plural pode ser modo de falar.

**O que isso custa, dito na hora:** a fatura do Azul no rotativo a 11–14% ao mês
é da ordem de **R$ 1.700 a R$ 2.100 por mês** sobre R$ 15.128,18 — o crédito
mais caro de tudo que está aberto. E o 3794 é o cartão que carrega o tráfego
pago da Benetti UP (R$ 173 mil em 2026): sem limite nele, a fonte de receita da
empresa é a primeira coisa a parar. Registrado como consequência, não como
objeção — a decisão é dela.

### O plano virou acerto de dois meses, e o teste que dependia de dado vivo (23/09)
Uma hora depois de gravar o plano, a Juliane reviu: *"eu vou pagar as 2 faturas
da escola do luca + as 2 da valentina os 2 meses do condomínio e o cartão do
infinite de 900,00 + ou -"*. Ou seja: ela vai **quitar setembro junto com
outubro** nas três contas que tinha deixado, e retomar o Infinite.

Três coisas mudaram no dado:

- **O adiamento da escola do Luca foi cancelado** — `recorrentes_adiadas` ficou
  vazio. O tipo criado há uma hora sobreviveu menos que uma conversa, e isso é
  normal: configuração guarda decisão viva, não histórico. A história fica aqui.
- **0442 Infinite voltou a `pagamento_suspenso: false`.**
- **`plano_do_mes['Out/26']` subiu de R$ 7.809,69 para R$ 11.533,33.**

**O limite do desenho apareceu, e está escrito na `observacao` em vez de
escondido:** `plano_do_mes` tem **uma linha por conta por mês**, então a segunda
via — o condomínio, a Valentina e o Luca **de setembro**, R$ 2.255,69 — não tem
onde aparecer como linha. Ela está somada no `orcamento`, com a explicação.

**E Set/26 continua marcado "deixo", de propósito.** Mudar para "pago" faria o
fechamento de setembro dizer que ela pagou naquele mês, e o extrato de 22/09
prova que não. O que aconteceu em setembro não muda porque outubro vai consertar.

**Achado ao conferir o número dela:** ela disse "o cartão do infinite de 900,00
+ ou −", e a fatura gravada diz R$ 922,29 — mas essa é **foto de ciclo aberto** e
**não inclui a 1ª parcela do parcelamento de 09/09** (4× R$ 408,13, a primeira
vencendo 01/10). A fatura fechada deve vir por volta de **R$ 1.330,42**. Anotado
na `observacao` do cartão e na do plano, porque o valor que ela tem na cabeça
está R$ 408 abaixo do que o cartão vai cobrar.

**A conta agora:** disponível R$ 4.607,03, plano R$ 11.533,33 — precisa de
**R$ 6.926,30** do caixa da Benetti UP, ou **R$ 7.334,43** se a parcela entrar.

**O teste de conta adiada dependia de ela ter uma conta adiada, e isso estava
errado.** Quando `recorrentes_adiadas` esvaziou, o guarda *"existe conta adiada
para o bloco ter o que provar"* falhou — e **nada estava quebrado**. Um teste que
fica vermelho porque a usuária pagou uma conta é um alarme falso; um que fica
verde vazio no mesmo caso é pior. Os dois são o mesmo defeito: o teste amarrado
a dado vivo em vez de ao mecanismo.

Agora o bloco **injeta uma conta adiada na configuração em memória**, roda as
asserções e devolve a configuração — com um teste próprio de que devolveu, e
**nada é gravado no servidor**, que é a armadilha que já apagou o plano de
verdade dela uma vez. O adiamento passa a ser testado mesmo quando ela não tem
nenhum. Verificado desligando `adiamentoDe`: **3 testes falham**. Suíte em
**514 testes**, `conciliar.js` íntegro.

### O carnê do SESI: dois boletos, não um — e o "8/8" que eu tinha inventado (23/09)
A Juliane mandou o print da Secretaria Virtual do SESI (aluno Luca Pietro
Benetti, CE 299 Valinhos, RM 7014) logo depois de dizer que ia pagar *"as 2
faturas da escola do luca"*. O documento corrigiu três coisas, e **duas delas
eram erro meu, não dado faltando**.

| | orçado por mim | o que o carnê diz |
|---|---|---|
| Boletos em aberto | 1 (setembro) | **2** — R$ 558,03 + R$ 563,68 |
| Valor | 2 × R$ 545,66 = R$ 1.091,32 | **R$ 1.121,71** |
| Vencimento | ao longo de outubro | **24/09/2026** |

- **O orçamento de Out/26 estava R$ 576,05 barato**: R$ 545,66 porque eu contei
  **um** mês em aberto e são **dois** (agosto e setembro), mais R$ 30,39 de multa
  e mora. O `orcamento` foi de R$ 11.533,33 para **R$ 12.109,38**, e a falta a
  cobrir com o caixa da Benetti UP de R$ 6.926,30 para **R$ 7.502,35**.
- **Os dois vencem amanhã, 24/09** — o dinheiro sai em **setembro**, não em
  outubro, se ela pagar na data. O plano continua gravado em Out/26 porque é lá
  que ela tomou a decisão, mas a `observacao` diz isso em vez de deixar
  implícito.
- **A dívida de agosto estava com o valor nominal** (R$ 545,66) e com uma
  afirmação minha que o carnê desmente: *"parcela 8 de 8 da matrícula anual"*.
  Se fossem 8 parcelas com 7 pagas, haveria **um** boleto aberto; há dois, então
  o carnê tem pelo menos 9. Corrigida para R$ 563,68, e criada
  `escola_luca_set_2026` (R$ 558,03) — é a mesma decisão já documentada em 28/08
  de tratar conta fixa em atraso como dívida.
- **Qual boleto é de qual mês é dedução, e está marcado como tal.** Os dois vêm
  rotulados "Parcela 1" com o mesmo vencimento e nossos números consecutivos
  (1600259603/04). O que separa: `545,66 + 2% de multa + mora` dá R$ 563,68 com
  40 dias de atraso (agosto) e R$ 558,03 com 9 (setembro). A aritmética fecha nos
  dois, mas o papel não diz — então a `observacao` diz que é dedução.

**O "buraco de julho" era da minha consulta, não do dado.** Procurei por
descrição `Escola do Luca` e não achei julho, o que quase virou uma pergunta
acusando o extrato de estar incompleto. O lançamento existe: **20/07, R$ 557,47,
descrição `Sesi`** — paga com 5 dias de atraso e correção. O carnê e a dashboard
concordam nas 7 parcelas pagas. **Antes de dizer que falta um pagamento,
procurar pelo valor e pela data, não só pelo texto** — a mesma fonte grava a
mesma conta com nomes diferentes em meses diferentes.

**Ela respondeu a pergunta da Valentina na hora: *"da Valentina falta agosto e
setembro"*.** Então *"as 2 da valentina"* são as duas em aberto, como no Luca, e
o orçamento contava **uma**. O plano foi de R$ 12.109,38 para **R$ 13.280,48**, e
a falta a cobrir com o caixa da Benetti UP para **R$ 8.673,45**.

**E o "junho sem explicação" da Valentina era o mesmo erro de consulta, de
novo.** Existe pagamento em **10/06, R$ 1.964,10, descrição `Escola Mundo
Cores`** — dois meses depois de eu ter aprendido a lição no `Sesi` do Luca, no
mesmo dia, procurando pela mesma conta. A escola aparece no extrato com quatro
nomes diferentes ao longo do ano (`Mensalidade Mundo das Cores`, `Escola da
Valentina`, `Escola Mundo Cores`, `Esc Inf Mundo Cores`). **Filtro por descrição
não responde "esta conta foi paga?" nesta base** — o que responde é valor e data.

**O orçamento ficou declarado como PISO, não teto, e isso está na `observacao`
em vez de implícito.** Duas das quatro contas de segunda via são estimativa:

| | Valor no orçamento | De onde vem |
|---|---|---|
| Luca ago + set | R$ 1.121,71 | **boleto real**, carnê do SESI |
| Condomínio set | R$ 623,43 | valor fixo nos 8 meses |
| Valentina ago | R$ 1.171,10 | boleto original, **sem** a multa de R$ 27,22 + mora que corre desde 10/08 |
| Valentina set | R$ 1.086,60 | **mediana do histórico** — não existe boleto dela na base |

A mensalidade da Valentina variou de R$ 1.076,10 a R$ 1.249,10 no ano, então a
mediana é chute educado, não fato. **Os boletos dela resolvem os dois números** —
e a conta do Luca mostra o tamanho do efeito: vieram R$ 30,39 acima do nominal.

**Não criei dívida para a Valentina de setembro, e a assimetria é de propósito:**
o Luca ganhou `escola_luca_set_2026` porque o carnê provou valor e vencimento; da
Valentina de setembro não há documento nenhum, e gravar a mediana como saldo de
dívida seria exatamente o número inventado com cara de fato que a regra de ouro
proíbe. Ela entra no orçamento — onde está declarada como estimativa — e não na
aba Dívidas.

**Fica uma coisa em aberto, e é dela:** a linha prevista da escola do Luca em
outubro (R$ 545,66) pode não existir. A projeção pela mediana só olha para trás; o
carnê mostra 7 pagas e 2 em aberto e não dá para ver se há parcela depois de
setembro. Ficou projetada, marcada "previsto", porque desligá-la é
`recorrentes_encerradas[]` — decisão dela, não dedução minha.

Suíte em **514 testes**, `conciliar.js` íntegro.

### O boleto da Valentina: o valor que ela pagava era desconto, não mensalidade (23/09)
Pedi os boletos da Valentina para tirar dois números do chute, e o de agosto
respondeu muito mais do que a pergunta: **o que a dashboard chamava de
mensalidade nunca foi a mensalidade.**

```
(=) Valor do Documento                        1.361,00
Após 10/08/26 multa de              R$ 27,22
e mora diária de                    R$  0,46
Até o dia 10/08/2026, cobrar R$ 1.171,10
```

**O R$ 1.171,10 é desconto de pontualidade e vale só até o vencimento.** Passado
o dia 10/08, volta a valer o valor do documento, R$ 1.361,00, e é sobre ele que
correm os encargos.

**A prova de qual é a base está no próprio papel, e ela não depende de
interpretar a frase:** a multa impressa de R$ 27,22 é **exatamente 2% de
1.361,00**. Sobre o preço com desconto daria R$ 23,42 e não bateria. A mora de
R$ 0,46/dia é 1% ao mês sobre a mesma base. Duas linhas independentes apontando
para o mesmo número.

Em 24/09 (45 dias de atraso): **1.361,00 + 27,22 + 20,70 = R$ 1.408,92**.
Agosto passou de R$ 1.171,10 para isso — **R$ 189,90 de desconto perdido mais
R$ 47,92 de multa e mora**, e a mora segue correndo R$ 0,46/dia. O desconto
perdido é quatro vezes o que os encargos cobraram: **atrasar aqui custa caro
muito antes de o juro aparecer**.

**O estrago maior não é agosto, é a projeção.** `perfilDasRecorrentes()` tira a
mediana dos **pagamentos realizados** — e todos eles são preços **com desconto**.
Então a projeção desta conta prevê o preço de quem paga em dia e é usada para
planejar o mês de quem está atrasando. É prometer gasto menor do que o que vai
chegar, que é a forma espelhada do erro que este arquivo já documenta duas vezes
(`PAG TIT INT`, Claro). Efeito imediato no plano de Out/26:

| | antes | agora |
|---|---|---|
| Valentina agosto | R$ 1.171,10 | **R$ 1.408,92** (boleto) |
| Valentina setembro | R$ 1.086,60 (mediana) | **R$ 1.394,66** (estimado: mesmo valor de documento, 14 dias de mora) |
| Valentina outubro (linha prevista) | R$ 1.086,60 | **+ R$ 84,50** no orçamento, para chegar ao preço em dia documentado de R$ 1.171,10 |

Orçamento de **R$ 13.280,48 para R$ 13.910,86**, e a falta a cobrir com o caixa
da Benetti UP para **R$ 9.303,83**.

**A de setembro e a de outubro continuam sendo estimativa, e estão declaradas
como tal** — supor que o valor do documento não muda é razoável, mas as
mensalidades dela variaram de R$ 1.076,10 a R$ 1.249,10 no ano (já em preço com
desconto). **Só os boletos resolvem.** Pelo mesmo motivo, a de setembro
continua fora da aba Dívidas: sem documento, gravar estimativa como saldo seria
o número inventado com cara de fato que a regra de ouro proíbe.

**Fica a pergunta de desenho, agora com um caso concreto:** a projeção pela
mediana não sabe distinguir "preço se pagar em dia" de "preço que vai ser
cobrado". Enquanto ela estiver atrasando, toda conta com desconto de
pontualidade vai ser projetada barata demais. Não dá para corrigir sozinho —
depende de saber quais contas têm desconto, e só o boleto diz.

### O `stash pop` deu conflito no `financeiro.json`, e resolver à mão não era opção (24/09)
O `deploy` rodou e **funcionou** — a dashboard subiu com tudo (2304 lançamentos,
PM2 reiniciado, health ok). O que falhou foi a última etapa: devolver a edição
pendente que o `atualizar.sh` tinha guardado antes do `git pull`. Os dois lados
mexeram em `financeiro/data/financeiro.json` — ela marcando coisa na tela do VPS,
eu importando o carnê do SESI e o boleto da Valentina aqui — e o `git stash pop`
parou com conflito.

**O script fez a coisa certa**, exatamente como foi desenhado em 29/08: parou,
não descartou nada, manteve o stash e avisou. O problema é o conselho que ele
dava a seguir — *"resolva com cuidado"* — porque **`financeiro.json` tem 2 MB
numa linha só**, e marcador de conflito no meio disso não é coisa que se resolva
lendo.

**A percepção que destrava:** os dois arquivos não são versões rivais do mesmo
texto. São duas fontes de verdade sobre coisas **diferentes**.

| Manda | No quê | Por quê |
|---|---|---|
| **A tela** | `plano_do_mes`, e `categoria`/`pessoa`/`ambito`/`fixa_variavel`/`nota_classificacao`/`observacao` do lançamento | é decisão de quem olhou; nenhum importador sabe melhor |
| **O repositório** | fatura, extrato, dívida, holerite — tudo que veio de documento | a tela nunca soube desses números |

Juntar é escolher **campo a campo**, não linha a linha. É por isso que o `git`
não tem como resolver sozinho: ele compara texto, e a informação que decide está
no significado do campo.

**`scripts/comparar-dados.js`**, só leitura por padrão:

```
node scripts/comparar-dados.js <da-tela.json> <do-repo.json>
node scripts/comparar-dados.js <da-tela.json> <do-repo.json> --trazer-decisoes --aplicar
```

O arquivo da tela sai do stash **sem aplicar o stash**:
`git show 'stash@{0}:financeiro/data/financeiro.json' > /tmp/da-tela.json`.

**Na primeira vez que rodou de verdade, o script estava errado — e o erro era
grave.** O relatório mostrou o plano de Out/26 da tela marcando **"adiar"** no
Infinite, no condomínio e nas duas escolas: exatamente as quatro contas que ela
tinha acabado de decidir pagar. Aplicar teria desfeito a decisão de ontem com
uma foto de antes de ontem.

**A regra "a tela manda no plano" tem uma condição que eu não tinha escrito: só
vale se a tela for mais nova.** E o stash é, por definição, uma foto tirada
**antes** do `git pull` — ele guarda o passado. Supor que o passado é a versão
boa é o mesmo erro do script, ao contrário.

`atualizado_em` já existia no `plano_do_mes` e é exatamente quem responde isso.
Agora o mês só é trazido quando o da tela é maior que o do repo; senão é
**recusado com o motivo impresso** e as duas datas lado a lado, e trazer mesmo
assim exige `--plano-da-tela <mes>` escrito à mão. Sem `atualizado_em` de um dos
lados, também recusa — não dá para saber, e não saber não é permissão.

**E na execução seguinte o próprio script mentiu, de um jeito discreto.** Ele
respondeu *"A TELA ESTÁ MAIS VELHA QUE O REPO"* comparando `2026-09-23` com
`2026-09-23T23:57:44`. Ordena como mais velho, e a conclusão até estava certa —
mas **a afirmação não estava provada**: é o mesmo dia, e a tela não diz a hora.

A causa é que os dois lados gravavam com precisão diferente: a tela fazia
`toISOString().slice(0, 10)` e os scripts, `slice(0, 19)`. Comparar texto de
data só responde quando a precisão é a mesma.

Dois consertos, e o primeiro é o que importa para o futuro:

1. **A tela passou a gravar `slice(0, 19)`**, com hora. É o campo que decide
   quem manda num merge; gravá-lo sem hora torna a pergunta indecidível
   exatamente no dia em que ela é feita — porque um conflito destes quase sempre
   acontece no mesmo dia da edição.
2. **Mesmo dia com um dos lados sem hora virou uma resposta própria**,
   `mesmo_dia_sem_hora`, que recusa o mês dizendo *"não dá para provar a ordem"*
   em vez de *"a tela é mais velha"*. As duas recusam igual; o que muda é a
   pessoa saber se aquilo foi demonstrado ou não. **Num arquivo que existe para
   não perder decisão, dizer "não sei" é um resultado, e fingir que sabe é o
   defeito.**

Verificado nos quatro caminhos: dia anterior recusa por ser velha, **mesmo dia
sem hora recusa por não dar para saber**, dia seguinte traz, mesmo dia com hora
maior traz. `--plano-da-tela <mes>` força em qualquer caso, sem encostar no
resto do mês.

**A regra que define o script: ele carrega só o que sabe carregar, e grita o
resto.** Diferença em campo que não é decisão (valor, data, parcela, natureza)
**nunca** é trazida — aparece numa lista própria, agrupada por campo, com o
aviso de que precisa de decisão humana. Lançamento que existe só na tela também
não é criado, e é contado na saída. **Merge que resolve em silêncio é pior que
conflito**, porque ninguém fica sabendo o que sumiu; o conflito pelo menos para
a máquina.

E grava cópia do anterior em `.antes-do-merge` antes de escrever.

**Verificado num caso montado de propósito** (tela com plano alterado, um item
desmarcado, uma categoria trocada, um valor trocado e um lançamento novo): o
plano e a categoria vêm, o valor **não** vem e é denunciado, o lançamento só da
tela **não** é criado e é contado, e `data/financeiro.json` não foi tocado em
nenhum momento do teste.

**O `atualizar.sh` passou a imprimir o caminho inteiro** quando o conflito é
nesse arquivo, em vez de só dizer "resolva com cuidado" — a mensagem de erro é
lida exatamente no momento em que ninguém lembra o que fazer.

### A devolução que não é renda, e o filtro de sinal em quatro cópias (01/10)
A Juliane mandou os holerites de **31/08** e **30/09**. O importador recusou os
dois, e os dois problemas eram o mesmo: a rubrica **`517W Coparti Bradesco -
DEV`** não tinha regra, e os **R$ 6,90** dela eram exatamente a diferença entre
os R$ 2.649,70 calculados para setembro e os **R$ 2.656,60** do comprovante.
Recusar foi o comportamento certo — a rubrica desconhecida era a causa do
descasamento, não um detalhe à parte.

**Ela vem na coluna de PROVENTOS e é a devolução de uma coparticipação médica
cobrada antes (`578N`).** Nenhuma das naturezas existentes servia:

- **`receita` não**, porque não é renda: é o mesmo dinheiro voltando, e contar
  como salário inflaria o rendimento tributável do IRPF.
- **`ajuste` não**, porque ajuste é a retificação de competência que lança os
  dois lados e **não muda o caixa** — esta muda: entra no líquido.
- **`estorno` sim**, que é o que a base já usa para devolução: abate o gasto
  onde ele foi contado. Natureza nova no holerite, documentada no cabeçalho de
  `importar-holerites.js` junto das outras três.

**Gravada com valor NEGATIVO**, como todo estorno desta base — é o que faz a
saúde da Família cair R$ 6,90 em vez de subir. A conferência contra o líquido
não depende desse sinal: ela soma `item.valor` cru, do lado em que o comprovante
imprime.

**E o sinal negativo expôs a mesma conta escrita em quatro lugares, todos
filtrando por `t.valor > 0`** — um filtro defensivo que nunca tinha sido
exercitado, porque até aqui nenhum lançamento de folha era negativo. Cada um
descartava a linha em silêncio:

| Onde | O que mentia |
|---|---|
| `folhaDoMes()` | líquido de Set/26 em R$ 2.649,70 contra os R$ 2.656,60 do comprovante |
| `referenciaDeSalario()` | **projetava Out/26 em R$ 2.649,70 enquanto a tela do próprio Set/26 dizia R$ 2.656,60** — duas cópias da mesma conta discordando na mesma tela |
| `testar-dashboard.js` | 4 cópias do recálculo independente |

A segunda só apareceu porque o teste do recálculo passou a estar certo: o teste
achou o defeito que o teste anterior escondia. **Verificado repondo o filtro: 2
testes falham e nomeiam o número certo.**

**Dois guardas da suíte falharam sem nada estar quebrado, e a causa foi o
calendário.** Hoje é dia 1º: o mês vigente ainda não tem conta paga nem conta
vencida, então *"conta já paga não tem o que decidir"* e *"existe conta vencida
e prevista"* ficavam com zero de cada lado. É literalmente o defeito documentado
em 23/09 com a conta adiada — **teste preso a dado vivo em vez de ao
mecanismo**, e desta vez o gatilho foi a virada do mês, que acontece doze vezes
por ano.

`mesesParaProcurar()`: os dois blocos passaram a **procurar o mês mais recente
que tenha o que provar** (o vigente primeiro, depois para trás), em vez de
depender de qual mês é hoje. Acharam Set/26 nos dois casos. O mecanismo continua
sendo testado todo dia do mês, inclusive no dia 1º.

**Fica registrado, e não foi mexido:** `apurarIrpf()` tem um `if (t.valor <= 0)
return`, então estorno **não abate dedução**. Em 2026 isso vale R$ 6,90 de saúde
a mais na dedução (o outro estorno em categoria dedutível é farmácia, que já não
deduz) — imaterial hoje, mas é dedução bruta onde a Receita quer líquida. Se um
dia aparecer devolução grande de plano de saúde ou de escola, isto precisa mudar.

Set/26: proventos R$ 6.046,94, descontos R$ 3.390,34, **líquido R$ 2.656,60**.
Suíte em **519 testes**, `conciliar.js` íntegro.

### A fatura sem corte de coluna, e a quinta cópia da conta do líquido (04/10)
A Juliane mandou cinco faturas do Itaú em PDF e o extrato de 04/10. Quatro das
cinco **já estavam gravadas com o total certo** — o dado novo era uma só, e foi
ela que expôs dois defeitos.

**A fatura do 0442 de 01/10 não tinha corte de coluna nenhum.** `colunaDaDireita`
exige dois "DATA" na **mesma linha**, e nesta fatura as duas tabelas começam em
alturas diferentes: o cabeçalho da esquerda está numa linha e o da direita em
outra. A calha também falhou — o parágrafo que explica o pagamento obrigatório
atravessa o branco entre as colunas, e a exigência de 98% derruba a faixa.

Sem corte, as duas colunas ficam na mesma linha de texto e **só passam os
lançamentos que por acaso estão sozinhos**: R$ 635,33 de compras onde a própria
fatura imprime **R$ 1.108,84**, e o bloco do parcelamento inteiro invisível.

`colunaPorCabecalhos()` lê a mesma evidência na **página** em vez da linha: as
posições de "DATA" se agrupam em duas colunas (17 e 93 naquela página), e a
direita é onde a segunda tabela começa. Exige exatamente dois grupos — com um
só a página tem tabela única e não há o que desembaralhar. A precedência vai da
evidência mais forte para a mais fraca: dois "DATA" na mesma linha, depois os
cabeçalhos da página, depois a calha, e só então o corte herdado do documento.

**E faltavam R$ 30,00 depois disso, por um ponto órfão.** A linha
`15/09 TRANSURCCAMPINASBR 30,00     .` termina com um `.` solto que a extração
deixou, e a regex exigia fim de linha logo após o valor. Agora tolera sobra —
**mas só sem dígito nenhum**: número depois do valor é a coluna vizinha colada,
não ruído, e aí a linha tem de ser recusada em vez de lida pela metade.

Com os dois consertos a fatura fecha nos três subtotais impressos: compras
R$ 1.108,84, produtos e serviços −R$ 843,43, encargos R$ 87,04, lançamentos
atuais R$ 265,41. **0442 Out/26 era R$ 922,29 (foto de ciclo aberto) e é
R$ 1.604,01.**

`CREDITO POR PARCELAMENT` caía em `nao_classificado`: a regex de dívida
parcelada tinha `credito por parcelamento` inteiro, e o PDF corta no `T`. É a
mesma armadilha de `PARCELA DE REF`, que por isso já estava escrita truncada ao
lado. R$ 1.263,70 de crédito de refinanciamento entrando como "ninguém sabe o
que é".

**As duas faturas que não fecham são as de camada de texto degradada** (`9.661,
17`, `Car tã o`), já documentadas em 21/09 — e as duas já estão gravadas e
conferidas por outra fonte. Recusar continua certo: não há dado novo nelas.

**A quinta cópia da conta do líquido da folha, e foi o extrato que a achou.**
Ontem corrigi `folhaDoMes`, `referenciaDeSalario` e quatro cópias na suíte. O
`conciliar.js` tem a sua, escrita de outro jeito — soma `sinal * valor` com o
sinal vindo do `tipo` — e com o estorno gravado negativo os dois sinais se
multiplicavam: líquido de Set/26 em R$ 2.642,80 contra os **R$ 2.656,60 que o
banco creditou**. Os R$ 13,80 de diferença são duas vezes os R$ 6,90, faltando
de um lado e sobrando do outro.

Quem decide o sinal ali é **a coluna do comprovante**, não o sinal gravado:
passou a somar `sinal * Math.abs(valor)`. **Só apareceu porque o extrato chegou**
— era uma divergência entre duas fontes independentes, invisível enquanto só
existia uma.

**O teste da conta adiada falhou de novo, uma camada abaixo.** Em 23/09 ele foi
reescrito para injetar a conta adiada em memória em vez de depender de existir
uma. Mas o alvo continuava fixo pelo nome, `'faxina'` — e o extrato de hoje traz
a faxina agendada para 05/10. Com ela lançada no mês, saiu da projeção, o
adiamento injetado não teve onde grudar e **5 testes falharam sem nada estar
quebrado**. O alvo agora sai da própria projeção do mês, qualquer conta que
esteja lá, com um guarda novo: se *nenhuma* conta estiver projetada em Out/26,
isso não é "nada a testar", é a projeção inteira calada.

**A lição que se repete**, e vale escrever de uma vez: *toda* âncora em dado
vivo vira alarme falso — a conta adiada existir, o mês vigente ter conta paga,
uma conta específica continuar projetável. O teste tem de se amarrar ao
mecanismo e **procurar** o caso que o exercita.

Suíte em **516 testes**, `conciliar.js` íntegro.

### O que o extrato de 04/10 respondeu, e o que ele abriu (04/10)
**A escola do Luca foi paga, e a prova é individual.** Dois Pix
`PIX QRS SERVICO SOC` em **23/09**, um dia antes do vencimento reemitido:
R$ 563,68 e R$ 558,03 — cada um batendo ao centavo com o seu boleto do carnê
(agosto e setembro). Não é o total que fecha, é cada um. SESI = Serviço Social
da Indústria, e o Itaú corta a descrição em "SERVICO SOC".

Regra nova no importador do extrato, **travada na saída** (`entrada: false`):
dinheiro vindo da escola seria estorno, não mensalidade. `saida: true` teria
sido **ignorado em silêncio** — o casador só conhece `entrada`, e a regra casaria
nos dois sentidos sem ninguém notar.

As duas dívidas foram encerradas com `montante: 0` em vez de apagadas, como o
`refin_fatura_4846_jun26` já tinha sido — o histórico não some.

**Efeito no plano de Out/26**, duas correções em sentidos opostos:

| | |
|---|---|
| Escola do Luca paga em **setembro** | −R$ 1.121,71 |
| Infinite fechou em R$ 1.604,01, não R$ 922,29 | +R$ 681,72 |
| **Orçamento** | R$ 13.910,86 → **R$ 13.470,87** |

E o quadro melhorou muito: a conta fechou **+R$ 6.573,73** (estava −R$ 1.061,35
em 22/09), porque entraram **R$ 9.000,00 da Benetti UP em 23/09** — que é
exatamente o aporte que o plano pressupunha. Com o salário de 25/10 dá
R$ 9.230,33, e falta **~R$ 4.240,54** em vez dos R$ 9.303,83 de antes.

**Três coisas ficaram em aberto, e nenhuma foi decidida por dedução:**

1. **R$ 253,61 sai em 28/09 (`CRED CONSIGNAD`) e volta em 29/09** como
   "liberação de empréstimo consignado". Mesmo valor, dias seguidos, e é
   exatamente a parcela do 1CT2 que já é descontada na folha. Parece débito
   indevido estornado no dia seguinte — mas hoje a base conta **R$ 253,61 de
   despesa e R$ 253,61 de dívida nova**. A regra que classifica "Credito
   Consignado positivo" como empréstimo está certa isolada; o que muda a leitura
   é o débito do dia anterior, que ela não vê.
2. **`Pró-labore (Juliane não recebe)` está escrito no topo deste arquivo e o
   dado diz o contrário o ano inteiro:** 8 lançamentos, **R$ 32.870,77** em 2026,
   sendo R$ 9.000,00 em 23/09. Tudo entra como rendimento **tributável** dela —
   ~R$ 9.039 de imposto na faixa de 27,5%. Se for pró-labore de verdade, o
   contador precisa saber; se for a empresa cobrindo conta pessoal, o IRPF está
   superestimado em muito. **Não dá para resolver olhando o extrato.**
3. Quatro lançamentos sem regra: `PIX QRS BLOX BRASIL` (R$ 17,90),
   `PIX TRANSF Roberta` (R$ 60,00), `PIX TRANSF COLEGIO` (R$ 10,00 — e "COLEGIO"
   já bateu mensalidade e ballet antes, então fica manual) e
   `TED 755.1306.AMAZON S D` (+R$ 30,82, entrada).

**Condomínio e escola da Valentina não foram pagos** — conferido no extrato, que
agora alcança 02/10.

### A fatura fechada do Bradesco deu razão a ela: era "quase 3k" mesmo (05/10)
A Juliane mandou **o mesmo PDF duas vezes** — `md5sum` idêntico nos dois
arquivos, mesmo horário no nome. É exatamente o caso que a regra de "nunca somar
duas leituras da mesma fatura" já cobre: cópia repetida do mesmo arquivo conta
uma vez só. Conferir o hash **antes** de ler custa um segundo e evita dobrar uma
fatura inteira.

**E ela estava certa desde 23/09.** Naquele dia ela disse *"não achei a fatura do
visa do bradesco que já está em quase 3k"*, e eu registrei em aberto que a minha
conta dava R$ 2.224,60, não "quase 3k". A fatura fechada resolve:

| | lido dos screenshots (22/09) | fatura fechada (05/10) |
|---|---|---|
| 3987 Out/26 | R$ 2.080,36 · 47 lançamentos | **R$ 2.711,31 · 64** |
| 3711 Out/26 | R$ 144,24 · **0** (só cabeçalho) | **R$ 256,26 · 8** |
| **Total** | R$ 2.224,60 | **R$ 2.967,57** |

O screenshot era foto de **ciclo ainda aberto**; faltavam as compras do fim do
período. A leitura de 22/09 não estava errada — estava **incompleta, e declarada
como tal**. O que ela lembrava era o número do app, que já contava o ciclo
inteiro. **Quando a memória dela e a minha leitura discordam, pode ser que as
duas estejam certas sobre coisas diferentes** — e aqui era isso.

- A fatura fecha nos dois cartões e **a soma dos subtotais bate com o total
  declarado**, que é a conferência criada em 15/09 justamente para garantir que
  nenhum bloco ficou de fora.
- **O 3711 saiu de `sem_itemizacao`.** Os R$ 144,24 tinham vindo da memória dela,
  não de arquivo, e estavam declarados assim (`total_fonte`). Agora há documento
  e 8 lançamentos; o importador limpou as duas marcas sozinho. O guarda escrito
  em 23/09 — *"fatura marcada sem itemização não pode ter lançamento nenhum"* —
  teria pegado se não tivesse limpado.
- O extrato em aberto de 22/09 foi **descartado com aviso** (`R$ 2.080,36 →
  2.711,31`), como a regra de 15/09 manda.

**Plano de Out/26: R$ 13.470,87 → R$ 14.213,84.** Com R$ 9.230,33 disponíveis,
a falta volta a **~R$ 4.983,51**.

Suíte em **517 testes**, `conciliar.js` íntegro.

### Só é recorrente o que ela informa ou o que é reconhecidamente rotina (17/09)
Logo depois da correção acima, a Juliane fechou a regra: *"você só vai colocar
como recorrente o que eu informar ou as despesas que você entende que são gastos
de rotina"*.

Isso resolve a causa, não o sintoma. O critério até aqui era puramente
estatístico — **repetiu-se em 3 meses, vira conta a pagar** — e estatística não
sabe o que é conta. `PAG TIT INT 299` apareceu em 4 meses e virou cobrança
mensal de um boleto que ninguém identificou; `PIX TRANSF Isabela` (3 meses,
R$ 10 a R$ 40) virou outra. Nenhum dos dois é conta: são Pix que se repetiram.

**`PROJETAVEL(t)` = o lançamento tem categoria e ela não é `nao_classificado`.**
Lançamento em `nao_classificado` é, por definição, o que a dashboard **não sabe
o que é** — projetá-lo é palpite com cara de conta a pagar, no lugar mais caro
possível: o número que ela usa para decidir o que pagar no mês. Aplicado em
`perfilDasRecorrentes()` nos três lugares que têm cópia da regra (dashboard,
`contas-a-vencer.js`, e os dois recálculos independentes da suíte).

**Conta de rotina sem 3 meses de histórico não fica órfã**: o caminho é
`contas_recorrentes[]`, que é exatamente "ela informando" — foi assim que a
Stima entrou.

**O valor sai do total, o nome não sai da tela.** Linha nova, sem número, no
Painel e no alerta do celular: *"Não entram na previsão, porque a dashboard não
sabe o que são: PAG TIT INT 299 (4 meses) · PIX TRANSF Isabela08/01 (3 meses)"*.
Ela é útil nos dois sentidos — impede a conta de sumir em silêncio e é a lista
do que vale a pena identificar, porque **no dia em que ganhar categoria, passa a
contar sozinho**. Sem valor de propósito: mostrar um número seria exatamente o
palpite que a regra acabou de recusar. Conta já declarada em
`recorrentes_encerradas` não aparece aqui — tem bloco próprio, e estar nos dois
é ruído sobre a mesma linha.

3 testes novos, **verificados revertendo o filtro** (sem ele, 4 falham e o novo
nomeia os dois culpados): nenhuma recorrente sem classificação entra na
previsão, o que ficou de fora aparece pelo nome, e essa linha não mostra valor
em reais.

Efeito: o "já venceu" de setembro caiu para **R$ 1.395,65** (só as três faturas
de 15/09, todas fato), e o "sai da conta" de Set/26 de R$ 9.513,20 para
**R$ 9.433,20**.

### A fatura do Itaú em PDF, e a conferência que rodava tarde demais (21/09)
A Juliane passou a mandar a fatura pelo **PDF do app**, e só existia leitura do
XLSX do internet banking. `conferir-fatura.js` respondia "não é fatura", e o
3794 de Out/26 seguia gravado com **R$ 4.904,34 e 7 lançamentos** — a foto de um
ciclo ainda em aberto. A fatura fechada diz **R$ 15.128,18 com 28**.

`ler-fatura-itau-pdf.js`, com as duas disciplinas de sempre:

- **A coluna sai do próprio documento.** O PDF imprime duas tabelas lado a lado
  na mesma linha de texto; a linha de cabeçalho que traz **dois "DATA"** diz
  onde a segunda começa. Medir a olho numa linha de compra qualquer daria certo
  até a primeira fatura com outro desenho.
- **Desembaralhar é página por página.** Concatenar a esquerda do documento
  inteiro e só então a direita parece equivalente e não é: a seção aberta no fim
  da coluna direita da página 1 continua na esquerda da página 2, e com as
  páginas embaralhadas a continuação herda a seção errada — foi o que jogou a
  "Redução Mensalidade" de produtos e serviços para dentro de compras.
- **Duas conferências, e sem elas nada é devolvido:** a soma dos lançamentos
  tem de dar o `Total dos lançamentos atuais` impresso, e o resumo tem de fechar
  consigo mesmo (`anterior + pagamento + financiado + atuais = total`). A fatura
  de 01/10 fecha ao centavo, seção por seção.
- **"Compras parceladas - próximas faturas" fica de fora**: é parcela que ainda
  vai ser cobrada, e somá-la dobraria a fatura.
- **O repasse de IOF é a única linha de valor sem data** — sem tratá-la à parte,
  faltavam exatamente R$ 13,31 e a fatura não fechava.

`importar-fatura-itau-pdf.js` grava com a disciplina aprendida no Bradesco (o
relido é substituído; a purga vem antes do índice de ids) e **religa as parcelas
da mesma compra pela chave de `chaveDaCompra`** — sem isso a parcela 4/12 lida
do PDF vira uma compra própria e a numeração aparece com buraco.

**Bug real no importador do extrato, achado nesta importação:** `conferirSaldos()`
rodava **depois** do corte de sobreposição. O extrato mais antigo é podado das
linhas que o mais novo já cobre, então ele era conferido com os saldos impressos
contra uma fração dos movimentos: **14 de 20 intervalos "não fechavam"**, e a
guarda que recusa gravar teria barrado um arquivo perfeito. Pior: a guarda
deixava de distinguir leitura errada de corte legítimo. A conferência passou a
ser feita **sobre o arquivo como foi lido**, e voltou ao resíduo conhecido de
R$ 0,05.

Regra nova: **Tokio Marine** no extrato → `seguro`/Família. Mesmo caso do
Transurc — já era decisão dela (23/08), mas só existia em
`regras-classificacao.json`, que vale para a fatura.

### A conta da Benetti UP entrou, e ela é outro caixa (21/09)
Eu disse à Juliane que a Benetti UP não estava integrada, e ela corrigiu: *"a
Benetti up já está na Dashboard, como uma leitura separada, acredito que já
carreguei vários dados dela aqui"*. **Ela estava certa, e eu estava impreciso
de um jeito que importa.**

O que já existia: a Benetti UP como **leitura separada** — o seletor do topo, a
pessoa cadastrada, o campo `ambito` em **456 lançamentos de 2026, R$ 195.979**.
O que faltava era a **conta bancária**: todos esses 456 entraram pelo cartão
pessoal (439) e pelo extrato do Itaú (17), ou seja, só o que vaza para o lado
dela. O efeito era uma empresa que só aparecia **gastando** — R$ 173 mil de
tráfego pago e **nenhuma entrada**, porque a receita das processadoras (SHPP,
depois Maree) cai na conta PJ do Nubank, que não era lida.

E ela já tinha mandado esse extrato, em 30/08. Naquela vez ele foi analisado
direto do PDF e o resultado virou texto neste arquivo — **nunca virou dado**. A
memória dela estava certa: o arquivo passou e não deixou rastro.

`importar-extrato-nubank-pj.js` (ag. 0001, c/c 977727920-1). O risco desta
fonte é contar duas vezes, e é maior que em qualquer outra: quase todo movimento
grande tem a outra ponta já lançada.

| Movimento | Como entra | Por quê |
|---|---|---|
| Pix para o Itaú Holding | `transferencia`/`pagamento_fatura` | as compras já estão na fatura do 0442/3794, uma a uma |
| Empresa → Juliane | `despesa`/`pro_labore` | o extrato pessoal já lança a entrada como receita dela; marcar transferência dos dois lados daria ao consolidado uma receita que não existe |
| Juliane → empresa | `transferencia`/`aporte_na_empresa` | é capital, não venda — chamar de receita inventaria faturamento feito do bolso dela |
| Maree / SHPP | `receita`/`vendas` | **a receita de verdade da empresa**, que nunca tinha existido na base |

E a conferência de sempre: o saldo impresso tem de ser reproduzido pelos
movimentos lidos, dia a dia e no total. Fecha nos 12 movimentos.

**A consequência que quase passou batido: o Painel não filtra por âmbito.** Sem
mais nada, as saídas da empresa (DAS, contabilidade, retirada) entrariam no
"sai da conta" — **R$ 632,67 em Set/26, R$ 3.059,19 em Ago/26** cobrados do
salário da Juliane por um boleto que a empresa pagou. `ORIGENS_DE_OUTRO_CAIXA` /
`saiDoCaixaDela(t)`: a conta PJ sai do "sai da conta", da projeção de recorrente
e da lista do que falta identificar — **e continua inteira em Lançamentos, Para
Onde Vai e Fluxo de Caixa sob o âmbito Benetti UP.** É a mesma decisão, e o
mesmo motivo, que já tirava do Painel a fatura quitada pela Benetti UP e a conta
recorrente com `paga_por` diferente de `juliane`. O discriminador é a **conta de
onde o dinheiro saiu**, que é o que `origem` diz.

**Escrevi antes um teste que não testava nada** — a asserção era
`Math.abs(naTela − naTela) < 0.01`, sempre verdadeira. Refeito com prova dos
dois lados: a tela bate com a soma que exclui a conta da empresa e **não** bate
com a que a inclui, mais um teste de que o lançamento continua existindo em
Lançamentos (tirar do caixa dela não pode significar sumir com ele). Verificado
revertendo o filtro: sem ele, **6 testes falham**.

Primeiros números da empresa pela conta dela (jul–set/26): receita
**R$ 18.615,28**, despesa operacional **R$ 3.770,86**. Transferência fica fora
dos dois, de propósito — é dinheiro que a outra ponta já lança.

### O Black também foi refinanciado, em junho — e o contrato nunca foi cadastrado (21/09)
A Juliane perguntou se tinha negociado a fatura do Black, quando e como. Tinha:
**26/06/2026**, e o dado fecha sozinho.

| | |
|---|---|
| Fatura de Jun/26 | R$ 5.801,78 |
| Entrada paga no dia (`Pagamento Parcelamento Fatura`) | −R$ 551,17 |
| Saldo refinanciado | **R$ 5.250,61** ← é exatamente o `saldo_anterior` da fatura de Jul/26 |
| IOF (`Iof Refinanciamento De Fatura`) | + R$ 54,88 |
| Valor financiado (`Credito Por Parcelamento`) | **R$ 5.305,49** ← bate ao centavo |
| Parcelas | 4 × R$ 1.769,36, venc. Jul a Out/26 |

**Custo: R$ 1.826,83 por uma dívida de R$ 5.250,61** — CET de ~13,1% ao mês,
**~338,7% ao ano**. É a mesma taxa do parcelamento do 0442 (338,31%), o que é
uma boa checagem cruzada: mesmo produto, mesma taxa, lidos de fontes diferentes.

**O que aconteceu depois é o que importa hoje:** só a **1ª parcela** foi de fato
paga (a fatura de julho foi paga em parte, R$ 2.335,89 de R$ 6.917,01). A 2ª e a
3ª foram **cobradas** dentro das faturas de Ago/26 (R$ 10.667,16) e Set/26, que
seguem em aberto. E em 18/08 o Itaú cobrou **Multa R$ 136,67 + Juros de Mora
R$ 20,50 + Encargos Refinanciamento R$ 632,37 = R$ 789,54** num mês só, pelo
atraso da parcela.

**O contrato nunca foi cadastrado em Dívidas.** O parcelamento do 0442 (09/09)
foi registrado com os três passos que este arquivo manda fazer juntos; o do Black
(junho) só existia como lançamento. Corrigido —
`refin_fatura_4846_jun26`, `em_pagamento: false` (a parcela vem dentro da fatura
do Black, cujo pagamento está parado).

**O saldo cadastrado é só a 4ª parcela (R$ 1.769,36), e isso é de propósito.**
Aqui está a diferença entre este caso e o do 0442, que vale para o próximo:

- No **0442** o parcelamento aconteceu e **nenhuma parcela tinha sido cobrada
  ainda** — o dinheiro sairia do cartão e sumiria da tela. Por isso
  `financiado_em_parcelas` no cabeçalho e o contrato inteiro em Dívidas.
- No **Black**, 3 das 4 parcelas **já foram cobradas** e estão visíveis como
  lançamentos dentro de faturas em aberto. Nada está sumindo. Cadastrar o
  contrato inteiro (R$ 7.077,44) somaria ao saldo do cartão um dinheiro que já
  está lá dentro — **dupla contagem**. Por isso o `financiado_em_parcelas` da
  fatura de Jun/26 **não** foi preenchido retroativamente: ele existe para
  impedir dinheiro de evaporar, e aqui não há evaporação.

**Pendência que a dashboard não resolve sozinha:** a fatura de **Set/26 do Black
está com `saldo_anterior: 0`** apesar de a de Ago/26 (R$ 10.667,16) não ter sido
paga — é uma foto de ciclo em aberto, não a fatura fechada. O saldo real do Black
é maior do que a tela mostra, e só a fatura fechada de outubro resolve (ela traz
também a 4ª parcela do refinanciamento).

### Quatro faturas parceladas, não uma — e a descrição cortada que partia a compra (21/09)
A Juliane perguntou: *"eu parcelei a fatura de junho, foi isso, né? As próximas
faturas eu também parcelei? Ou eu te mandei um print da tela?"*. Duas perguntas
diferentes — o que aconteceu, e **de onde o dado veio**. As duas importam.

**Foram quatro parcelamentos, em três cartões:**

| Cartão | Quando | Financiado | Parcelas | Entrada | Custo |
|---|---|---|---|---|---|
| **4846 Black** | 26/06/2026 | R$ 5.305,49 | 4× R$ 1.769,36 | R$ 551,17 | R$ 1.771,95 |
| **3794 Azul** | 01/07/2026 | R$ 11.417,46 | 4× R$ 3.880,96 | — | R$ 4.106,38 |
| **3794 Azul** | 31/07/2026 | R$ 1.678,29 | 4× R$ 534,21 | R$ 8.000,00 | R$ 458,55 |
| **0442 Infinite** | 09/09/2026 | R$ 1.251,56 | 4× R$ 408,13 | R$ 131,38 | R$ 380,96 |

No Black foi **só a de junho**: julho, agosto e setembro não foram parceladas —
ficaram em aberto, que é outra coisa e mais cara.

**A procedência é diferente em cada caso, e isso nunca tinha sido dito:**
só o **0442** veio de um comprovante que ela mandou (09/09, conferido linha por
linha). Os **três outros** eu li da própria fatura — o Itaú imprime
`Credito Por Parcelamento` e `Parcela De Refinanciamento` como lançamentos. Ou
seja: **ela nunca confirmou os três**, e eles entraram na base sem passar por
ela. Não é erro — a fatura é fonte primária —, mas a tela nunca disse de onde
cada número veio, e a pergunta dela mostra que essa distinção faz falta.

**Defeito de verdade, achado ao responder isso, e eu mesmo tinha acabado de
introduzir metade dele:** o PDF da fatura **corta a descrição na largura da
coluna** e o XLSX não. `Parcela De Refinanciamento` vira `PARCELA DE REF`,
`Parc Fatura Seg` vira `PARC FATURA SE`. Como a descrição entra na chave que
agrupa as parcelas, a parcela lida do PDF ganhava `id_compra` próprio: **a mesma
compra virava duas**, a numeração aparecia com buraco e a previsão de quitação
saía errada.

**E o teste que eu escrevi para isso achou o mesmo defeito, já existente, no
Bradesco** — `importar-faturas-bradesco.py` fazia `id_compra = 'compra_' + id`,
um por lançamento, sem nunca ligar as parcelas entre faturas. As 2/4, 3/4 e 4/4
do mesmo aparelho comprado em 19/11 eram três compras distintas. **34 parcelas
religadas.**

Por que nenhum teste pegava: os de numeração checam **dentro** de cada grupo, e
um grupo com uma parcela só é trivialmente sequencial. A forma genérica do erro
é outra, e é essa que virou teste: **mesmo cartão, mesma data de compra, mesmo
número de parcelas e descrições em que uma é começo da outra = uma compra só.**
O teste de prefixo é o que impede fundir duas compras de verdade que apenas
coincidam em data e prazo. Verificado revertendo a correção: sem ela, 4 testes
falham.

### Parcelamento de fatura não autorizado: compilado para o Itaú (21/09)
A Juliane relatou: *"o Itaú está parcelando automaticamente as minhas faturas e
isso não foi autorizado por mim"*. Ela **reconhece o de 26/06 no Black** — o
primeiro, feito por ela — e **não se recorda** dos posteriores. Vai mandar as
faturas que faltam e pediu um compilado para pedir cancelamento e ressarcimento.

Isso muda a natureza do trabalho: deixa de ser registro contábil e passa a ser
**peça de reclamação**. Daí as regras deste bloco.

**O que ela sabe mora na configuração, não no código nem no relatório.**
`configuracoes.json` → `parcelamentos_fatura[]`, com `autorizado: true | false |
null`. O script **não decide** o que foi autorizado: `null` é "ela não se
recorda", e é diferente de `false`. Deduzir autorização a partir do documento
seria inventar o fato central da reclamação.

**`scripts/parcelamentos-de-fatura.js`** (só leitura) reúne, por evento:
a fatura parcelada, a entrada, a dívida refinanciada, o IOF, as parcelas, o
custo, a **taxa efetiva calculada das próprias parcelas** (não copiada), quais
parcelas já foram cobradas e em qual fatura, e quais ainda vêm — que é o que dá
para cancelar antes de ser lançado.

**A fatura é identificada pela aritmética, não pela data.** Se
`entrada + dívida refinanciada` dá o total de uma fatura ao centavo, é aquela — e
isso de quebra **prova que a fatura inteira foi parcelada**. Foi assim que o
parcelamento de 31/07 se revelou da fatura de **Ago/26** (venc. 03/08), não da
de julho: R$ 8.000,00 + R$ 1.661,17 = R$ 9.661,17, exato. Quando não fecha, o
relatório **diz que não fecha** em vez de escolher a mais próxima em silêncio —
a força da prova é diferente, e a peça tem de dizer qual das duas tem.

Os quatro, em ordem:

| Cartão | Data | Dívida | Parcelas | Custo | Taxa | Reconhecido? |
|---|---|---|---|---|---|---|
| Black 4846 | 26/06 | R$ 5.250,61 | 4× 1.769,36 | R$ 1.826,83 | 338,67% a.a. | **sim** |
| Azul 3794 | 01/07 | R$ 11.417,46 | 4× 3.880,96 | R$ 4.106,38 | **358,56% a.a.** | não |
| Azul 3794 | 31/07 | R$ 1.661,17 | 4× 534,21 | R$ 475,67 | 245,80% a.a. | não |
| Infinite 0442 | 09/09 | R$ 1.251,56 | 4× 408,13 | R$ 380,96 | 271,09% a.a. | sim (comprovante) |

**R$ 6.789,84 de custo total**, dos quais **R$ 4.582,05 nos dois que ela não
reconhece**, e **R$ 4.949,38 de parcelas não reconhecidas ainda não cobradas** —
esse último é o número que importa para o pedido de cancelamento, porque ainda
não virou cobrança.

Mais **R$ 791,87** de multa, mora e encargos de refinanciamento cobrados depois.
Ficam em bloco separado de propósito: não são o preço do crédito, são o preço de
ele ter atrasado.

**Dois cuidados que valem para a próxima vez:**

1. **O compilado não pode se contradizer.** A primeira versão listava como
   "fatura faltando" duas faturas que ela mesma tinha acabado de identificar pela
   aritmética — a checagem de pendência ainda exigia vencimento igual à data do
   parcelamento. Num relatório que vai para o banco, isso destrói a credibilidade
   do resto.
2. **Parcelamento sem lançamento nenhum também conta.** O do 0442 ainda não teve
   parcela cobrada (a fatura de outubro não chegou), então não existe
   `Credito Por Parcelamento` para achar. Ele entra pelo `financiado_em_parcelas`
   da fatura + o contrato em Dívidas. Sem isso o compilado diria "3
   parcelamentos" havendo 4 — e num pedido de ressarcimento, faltar um é pior que
   errar um valor.

**A procedência de cada número está na peça**, porque ela perguntou e a distinção
importa: só o 0442 veio de comprovante que ela mandou; os outros três foram lidos
das próprias faturas e **nunca tinham sido confirmados por ela**.

### "PARC AUTOMATIC": o parcelamento automático apareceu no dado (21/09)
A Juliane mandou as faturas de **Ago/26 e Set/26 do Black**, e a de setembro tem
o lançamento que dá nome ao problema:

```
05/09   PARC AUTOMATIC 01/12                    1.734,19
05/09   CREDITO PARC AUTOMATICO                -9.700,82
05/09   IOF REFINANCIAMENTO DE                    219,37
```

**R$ 9.481,45 de dívida + R$ 219,37 de IOF, em 12× R$ 1.734,19.** Desembolso de
**R$ 20.810,28** — custo de **R$ 11.328,83**, mais que a própria dívida. Taxa
efetiva de **14,80% ao mês, 423,93% ao ano**: o crédito mais caro de todos os
cinco parcelamentos, e o único em 12 parcelas. **R$ 19.076,09 ainda não foram
cobrados** — é o que dá para cancelar.

O nome do lançamento é literalmente "automático". A fatura ainda traz, à parte,
"Parcelamento de fatura · Contratação em 26/06/2026 - Parcela 3/4", confirmando
pelo próprio banco o parcelamento que ela reconhece.

**Quatro defeitos reais no leitor de PDF, e os dois primeiros escondiam dinheiro:**

1. **A identidade do resumo estava errada desde que foi escrita.** Eu usava
   `anterior + pagamento + financiado + atuais = total`. **O saldo financiado
   não é uma parcela a mais: ele É `anterior + pagamento`** — somá-lo de novo
   conta a dívida velha duas vezes. Passou na primeira fatura só porque lá o
   saldo financiado era zero. A identidade certa é
   **`saldo financiado + lançamentos atuais + encargos = total`**, e o saldo
   financiado ganhou conferência própria.
2. **O corte de coluna da página 2 vinha da página 1.** Só a página 1 tem a
   linha de cabeçalho com dois "DATA"; as outras herdavam o corte dela, o texto
   da direita entrava colado na linha da esquerda e o lançamento deixava de
   casar. **R$ 3.875,81 sumiam de uma fatura só — incluindo o parcelamento
   automático inteiro.** Agora, sem cabeçalho, a página descobre a **calha**: a
   faixa vertical em branco entre as duas tabelas, aceita a 98% (exigir 100%
   falha por causa de uma descrição longa que a atravessa).
3. **O corte era na borda esquerda da calha**, e um valor que encostava nela
   perdia o último dígito — `1.734,19` virava `1.734,1` e o lançamento sumia
   inteiro. O corte é o **fim** da calha: onde a coluna direita começa, que é o
   mesmo que o segundo "DATA" devolve.
4. **Os encargos do mês não eram lidos.** Juros do rotativo, mora, multa e IOF
   de financiamento têm seção própria e **ficam de fora** do "Total dos
   lançamentos atuais", mas entram no total a pagar: R$ 848,60 numa fatura e
   R$ 818,31 na outra ficariam invisíveis. Agora viram lançamento
   `encargos_financeiros`, com conferência contra o subtotal impresso.

**Duas armadilhas na seção de encargos**, e a segunda só apareceu porque a
primeira foi corrigida: ela **não termina sozinha** (depois vêm "Simulação de
compras", "Limite de crédito", tudo com número), e quando todos os encargos são
zero o Itaú **nem imprime o subtotal**, então não há onde parar. Resultado da
primeira versão: R$ 152 mil de "encargo" numa fatura que não tinha nenhum. Duas
guardas: a seção fecha no próprio subtotal, e **só vira encargo o que tem rótulo
conhecido**. Mais uma terceira: ler encargo sem que a fatura imprima o subtotal
**recusa a fatura** — não há contra o que conferir.

**O PDF de Ago/26 vem com a camada de texto degradada** — o `pdftotext` injeta
espaço dentro de palavras e números (`Lan çamen tos`, `10.66 7,16`, `28/ 07`,
`Car tã o`). O conserto (juntar espaço entre dígitos, e procurar rótulo num
texto sem espaço, lendo o valor do texto original para não colar o número da
coluna vizinha) recuperou o cabeçalho inteiro, que **fecha**: total
R$ 10.667,16, anterior R$ 6.917,01, pagamento R$ 2.252,37 em 04/08, saldo
financiado R$ 4.664,64, lançamentos R$ 5.184,21, encargos R$ 818,31.

**Mas a itemização não fecha — faltam R$ 627,07 — e por isso a fatura foi
recusada.** Está certo recusar: é peça de reclamação contra o banco, e um
número inventado ali custa mais caro do que a lacuna. `-raw` não resolve
(recupera as palavras mas funde as duas colunas na mesma linha). **Pedir essa
fatura em XLS**, ou um PDF baixado de novo.

**O que as duas faturas corrigiram no dado gravado:** a de Set/26 do Black
estava com **R$ 3.197,56** (foto de ciclo em aberto) e é **R$ 6.284,18**; e as
faturas de Ago e Set constavam como **não pagas**, quando houve pagamento de
**R$ 2.252,37 em 04/08** e **R$ 1.066,72 em 04/09**.

Passa a haver **5 parcelamentos**: R$ 29.062,25 de dívida refinanciada,
**R$ 18.118,67 de custo**, dos quais **R$ 15.910,88 nos quatro que ela não
reconhece**, e **R$ 24.025,47 de parcelas não reconhecidas ainda não cobradas**.

### As 4 faturas do Black em XLSX: o Itaú cancelou o parcelamento automático (21/09)
A Juliane mandou as faturas do Black (4846) de **jul, ago, set e out/26 em
XLSX** — formato nativo, que o importador já lia. Três resultados, em ordem de
importância.

**1. As três já gravadas BATERAM.** `conferir-fatura.js` respondeu "já gravada,
e o conteúdo bate" para jul, ago e set — o que **confirma por fonte
independente** a leitura do PDF feita horas antes, inclusive a de agosto que o
leitor tinha recusado por faltar R$ 627,07 na itemização. A recusa foi prudente,
não paranoia: o cabeçalho que eu tinha recuperado estava certo, e agora a
itemização veio do arquivo certo.

**2. Em 21/09 o próprio Itaú CANCELOU o parcelamento automático**, integralmente.
A fatura de Out/26 traz:

```
04/09   Parc Automatico 2/12 ... 12/12     +19.076,09   (antecipa as 11 restantes)
21/09   Canc Credito Parc Cp               + 9.700,82   (estorna o crédito que o criou)
21/09   Canc Parc De Ref Cp  1/12 ... 12/12 −20.810,28  (cancela as 12 parcelas)
21/09   Estorno Iof                        −   219,37
```

Soma das três pontas com o que foi lançado em Set/26: **exatamente zero**. O
principal, as 12 parcelas e o IOF voltaram todos. **R$ 11.328,83 de custo
revertidos** sem que ela pedisse — a cobrança existiu e vale citar na
reclamação, mas não há o que estornar aqui.

Para o compilado saber disso, `parcelamentos-de-fatura.js` passou a casar cada
parcelamento com o seu cancelamento **pelo valor do crédito**, não pela data (o
cancelamento vem meses depois, em outra fatura). E só chama de **reversão
integral** quando as **três pontas** voltaram — crédito, todas as parcelas e o
IOF. Parcial é outra coisa, e numa peça de reclamação confundir as duas seria
grave.

**3. Quatro defeitos que só apareceram porque o dado novo os expôs**, e três
deles estavam na tela, não no importador:

- **`Parc Automatico` caía como `despesa`.** A regex de dívida parcelada não
  conhecia esse nome, então as 12 parcelas entravam como consumo e inflavam o
  mês em **R$ 20.810,28** de gasto que não existe — as compras que geraram a
  dívida já foram contadas uma a uma.
- **O primeiro estorno POSITIVO da base.** `Canc Credito Parc Cp` é +R$ 9.700,82
  porque desfaz um crédito (negativo). Enquanto todo estorno era negativo,
  "separar por sinal" e "separar por natureza" davam o mesmo número. Passaram a
  divergir, e **duas visões de Para Onde Vai somavam esse estorno como se fosse
  compra** — `filter(t => t.valor > 0)` em vez de `natureza === 'despesa' &&
  valor > 0`. Corrigido nas duas (eram bases separadas; consertar uma não
  consertava a outra) e também nos recálculos da suíte, que tinham o mesmo
  critério frouxo.
- **O teste "estorno bate com os negativos" quebrou com razão**, e afrouxá-lo
  seria errado. Virou uma afirmação mais forte e verdadeira: **estorno positivo
  só existe para cancelar crédito de parcelamento** — qualquer outro é erro.
- **O teste "nenhum contrato com duas parcelas no mesmo mês" também quebrou com
  razão**: as 11 parcelas antecipadas caem juntas em Out/26. Não é duplicação, é
  a reversão. A exceção é explícita e estreita — só vale para parcela que tem
  cancelamento correspondente no **mesmo mês**, e elas somam zero com ele.

**O 0442 e o 3794 continuam sem confirmação dela**, e o compilado diz o que
falta: as parcelas do 3794 que ainda não foram cobradas, as 4 do 0442, e a
fatura que o parcelamento de 01/07 quitou (a aritmética não fecha com nenhuma
importada).

Números atuais: **5 parcelamentos**, R$ 29.062,25 de dívida refinanciada,
**R$ 6.789,84 de custo ainda vivo** (dos quais R$ 4.582,05 nos não
reconhecidos), **R$ 4.949,38 de parcelas não reconhecidas ainda não cobradas**,
e **R$ 11.328,83 já revertidos pelo próprio banco**.

### "Fatura Paga" não quer dizer quitada — e o saldo que rola contado 3 vezes (22/09)
A Juliane perguntou: *"os parcelamentos do cartão azul estão corretos, eu estou
reparcelando mesmo... mas no Black ficou algum parcelamento pra trás?"*.
Responder isso exigiu olhar o Black inteiro, e o que apareceu não foi
parcelamento pendente — foi **dívida escondida por um rótulo**.

**Os dois parcelamentos do 3794 são dela.** `autorizado: true` nos dois, com a
frase dela na `observacao`. O compilado para o banco mudou de figura: com o
automático do Black cancelado pelo próprio Itaú e o Azul reconhecido, o custo
"não reconhecido" caiu de R$ 15.910,88 para **R$ 0,00**. A peça continua
existindo como registro do que foi cobrado, não como pedido.

**No Black não ficou parcelamento nenhum para trás:** o refinanciamento de
26/06 fechou as 4 parcelas (Jul, Ago, Set e **Out/26**), e o `PARC AUTOMATIC`
de 04/09 foi cancelado integralmente em 21/09. O contrato
`refin_fatura_4846_jun26` foi **encerrado** (`montante: 0`): com a 4ª parcela
já cobrada, as quatro estão visíveis dentro das faturas, e manter saldo no
contrato contaria o mesmo dinheiro duas vezes. Era exatamente o que a
`observacao` dele já mandava fazer no dia em que a fatura de outubro chegasse.

**O rótulo do XLSX mentia, e o importador acreditava.** O cabeçalho escreve só
`"Fatura Paga - Agosto/2026"`, sem valor, e o importador traduzia isso como
`pago = total`. As faturas do Black provam o contrário:

| Fatura | rótulo dizia | foi pago de verdade | rolou |
|---|---|---|---|
| Jul/26 | R$ 6.917,01 | **R$ 2.252,37** | R$ 4.664,64 |
| Ago/26 | R$ 10.667,16 | **R$ 1.066,72** | R$ 9.600,44 |

"Fatura Paga" quer dizer **"esta já não é a atual"**, não "foi quitada".

- **Quem sabe quanto foi pago é a fatura seguinte**: `pago desta = total desta −
  saldo anterior da seguinte`. Confere ao centavo com o `Pagamento Debito
  Minimo` impresso dentro dela — duas leituras independentes do mesmo fato.
- **Só corrige para baixo.** O caminho contrário (a seguinte trazer menos saldo
  do que o rótulo sugeria) não prova pagamento: crédito, estorno e cancelamento
  de parcelamento também reduzem saldo. Fica anotado para conferir.
- **Três guardas, e uma delas evita um erro caro:** fatura quitada **por
  parcelamento** não ficou em aberto — o saldo que rola é a dívida refinanciada,
  que já é cobrada em parcelas do outro lado. O Itaú nomeia a linha
  (`Pagamento Parcelamento Fatura`, não `Pagamento Debito Minimo`), e é por esse
  nome que a correção se abstém. Sem isso a fatura de **Jun/26** abriria um
  buraco de R$ 5.250,61 que já está dentro das parcelas. É documento, não
  aritmética: as duas situações deixam saldo na fatura seguinte.
- A segunda guarda exige que as **duas leituras concordem**; a terceira, que
  `pago_fonte` diga de onde o número veio — e ele só diz "saldo anterior da
  seguinte" quando foi de lá mesmo.
- **`"Fatura Não Paga"` não tinha regra**, caía em `desconhecida` e aparecia
  cru na tela. Pior: sem a frase "Você pagou", `pago` virava o total — uma
  fatura literalmente rotulada "não paga" entrava como quitada. Agora **só o
  rótulo `Fatura Paga` sozinho na linha significa quitada**; qualquer outro sem
  a frase não afirma pagamento nenhum. Set/26 do Black virou `paga_parcial`,
  R$ 1.953,56 de R$ 6.284,18.

**O segundo bug só ficou visível porque o primeiro foi corrigido.** Fatura não
quitada não desaparece: o que sobra vira o `saldo_anterior` da seguinte e é
cobrado de novo, dentro do total dela. A aba Cartões somava o `em_aberto` de
**todas** as faturas do ano — e assim contava a mesma dívida uma vez por mês em
que ela rolou. No Black: R$ 4.664,64 + R$ 9.600,44 + R$ 4.330,62 + R$ 11.911,63
= **R$ 30.507,33** para uma dívida que é o saldo da última fatura. Enquanto
julho e agosto apareciam quitadas, a soma dava certo **por acidente**.

`emAbertoQueNaoRolou(f)` desconta o que a fatura seguinte já carregou — o
**mínimo** entre os dois, não o valor cheio: se a seguinte trouxe menos, a
diferença ainda é dívida e continua aparecendo em vez de sumir. O KPI "Em
aberto no cartão" foi de R$ 47.953,45 para **R$ 31.734,81**, e o aviso passou a
dizer, linha a linha, quanto já rolou — mais uma frase explicando que o total
não soma linha a linha de propósito.

**O Painel não estava errado**: ele já olhava só as faturas do mês selecionado,
onde não há o que rolar. O erro vivia nos dois totais do ano.

5 testes novos, **verificados revertendo a correção** (sem ela o primeiro
falha): o KPI bate com a soma que desconta o que rolou e não com a ingênua,
**existe saldo rolado para o teste ter o que provar** (senão as duas somas
seriam iguais e ele passaria sozinho, sem testar nada), e cada saldo dito
"rolado" reaparece mesmo como saldo anterior da fatura seguinte.

**O que sobrou em aberto no Black, e é isso que ela tem para resolver:**
R$ 11.911,63 na fatura de Out/26 (vence 26/10) mais R$ 2.377,06 de Set/26 que a
foto de ciclo aberto de outubro ainda não reflete — e **R$ 1.600,43 de multa,
mora e encargos de refinanciamento** cobrados em 18/08 e 19/09, que são o preço
do atraso, não do crédito.

### Consumo, taxa e parcela: a aba Cartões separando as três (22/09)
A Juliane pediu: *"acrescente na aba cartões uma coluna pra mostrar o que é
juros e multa, as taxas sabe, pra eu saber quanto foi consumo do cartão e
quanto é taxas"*. A coluna "Do período" existia desde sempre e não respondia
isso — ela junta tudo.

`composicaoDaFatura(f)` quebra a fatura em **três**, não duas, porque são três
coisas com significados diferentes:

| | O que é | É gasto novo? |
|---|---|---|
| **Consumo** | compra de verdade, líquida do estorno dela | sim |
| **Taxas** | juros do rotativo, mora, multa, IOF, anuidade, encargo de refinanciamento (`encargos_financeiros`) | sim, mas não foi escolha de compra |
| **Parcelas** | `divida_parcelada` — parcela de fatura refinanciada | **não**: as compras já foram contadas na fatura em que aconteceram |

Fazer só "consumo x taxas" daria errado: sobraria a parcela de refinanciamento
sem lugar, e ela é grande (R$ 6.197,27 negativos numa fatura do Black). As três
somam exatamente o `cobrado` do cabeçalho — **é essa identidade que protege o
recorte**, e é ela que vira teste: se não fechar, alguma natureza caiu na coluna
errada e a tela estaria chamando de consumo um dinheiro que foi juro.

- **Taxa é líquida também.** Estorno de anuidade e de IOF entram negativos —
  R$ −219,37 em Out/26 do Black, o IOF devolvido do parcelamento cancelado. É
  o que ficou cobrado de verdade, não o que foi lançado.
- **KPI novo, "Juros e taxas": R$ 1.832,01 em 2026** nas faturas importadas,
  R$ 1.721,29 só no Black. É o único número da aba que ela consegue baixar sem
  deixar de comprar nada.
- **Fatura sem taxa mostra "—", nunca R$ 0,00** — com teste próprio.
- **O clique usa `fatura_origem`, não o mês.** Lançamentos não tem select de
  cartão; filtrar por mês traria a fatura dos outros cartões e as linhas do
  extrato, e o clique mostraria mais do que o número que o originou — a regra
  de "explodir valor" deste arquivo. `consumoDaFatura()` / `taxasDaFatura()`
  são predicados presos a `cartao|mes`.

**O que não entra aqui:** juros do cheque especial do Itaú e encargo do limite
do Bradesco também são `encargos_financeiros`, mas vêm do extrato, não de
fatura. Esta aba é de cartão; o custo do limite aparece em Para Onde Vai.

Testes novos por fatura (identidade, consumo exibido, taxa exibida ou "—"),
mais **um que exige que exista fatura com taxa** — sem isso as asserções de
valor nunca rodariam e o bloco passaria sem provar nada. **Verificado tirando
o ramo de taxa do código**: a taxa vai para consumo e as duas colunas falham em
todas as faturas. Suíte em **466 testes**.

O scraper da suíte lia a tabela por posição de coluna e precisou ser atualizado
junto — 3 colunas novas deslocam todas as seguintes.

### O CSV da conta, e três faturas que apareciam em aberto já estando pagas (22/09)
A Juliane mandou três arquivos: o **extrato da conta corrente Bradesco em CSV**
(formato novo), o **extrato "EM ABERTO" do 0013** puxado em 22/09, e a **fatura
fechada de 15/09** — esta já estava gravada e o leitor respondeu "confere" nos
dois cartões, sem dado novo. Os outros dois corrigiram R$ 1.395,65 de dívida
que a tela cobrava sem existir.

**O CSV é fonte melhor que o PDF**, e `importar-extrato-bradesco-cc.js` passou a
ler os dois: crédito e débito têm coluna própria (no PDF o sinal sai da
*posição* do número na linha) e o arquivo **declara o período que cobre**. O
saldo continua sem sinal, e a descoberta do sinal inicial segue sendo o que
revela a verdade: a conta estava em **−R$ 277,62** em 11/09 e fechou em
**+R$ 0,41** em 15/09.

**Defeito real que o CSV expôs: a mesclagem apagava o que estava fora da janela
do arquivo.** Ela substituía o **mês inteiro** de `extrato_bradesco_cc`, e este
CSV cobre só 13 a 22/09 — o IOF de 02/09 e o encargo de 08/09 (R$ 13,59, que
vieram do PDF) sumiriam sem ninguém notar. Agora cada arquivo diz o intervalo
que cobre e só dentro dele o gravado é trocado.

**Pix recebido sem nome só vira transferência própria se a outra ponta
existir.** O CSV escreve apenas `PIX RECEBIDO`, sem remetente — e carimbar todo
Pix recebido como dinheiro dela mudando de conta esconderia receita de verdade
no dia em que outra pessoa lhe mandar dinheiro. A prova vem do outro lado: uma
saída de mesmo valor, no mesmo dia, em conta dela já importada. Os dois Pix
(R$ 278,00 em 14/09 e **R$ 1.271,00 em 15/09**) têm a contrapartida no extrato
do Itaú. Sem essa prova o lançamento fica `nao_classificado`, para ela dizer.

**Três faturas estavam em aberto e já tinham sido pagas:**

| Fatura | Quanto | Como se sabe |
|---|---|---|
| 3987 Set/26 | R$ 887,40 | débito automático de **R$ 1.270,97** em 15/09 na conta corrente, que é exatamente 887,40 + 383,57 |
| 3711 Set/26 | R$ 383,57 | o mesmo débito — as duas são cobradas no mesmo documento |
| 0013 Set/26 | R$ 124,68 | `PAGAMENTO RECEBIDO - OBRI` de 15/09 no extrato do ciclo seguinte |

**Dois defeitos no leitor do extrato em aberto, e o primeiro mentia em
silêncio:**

1. **O mês do ciclo estava fixo no código** (`'Set/26'`, `'2026-09-15'`), de
   quando os arquivos eram de 30/08. Certo naquele dia, e errado em **qualquer
   extrato tirado depois de um vencimento** — este é de 22/09 e o ciclo aberto
   vence 15/10. Gravaria uma foto de ciclo aberto por cima da fatura fechada do
   mês anterior. Agora `ciclo_em_aberto()` lê a data do próprio extrato: o ciclo
   é o que vence no próximo dia 15 **depois** dela, e a escolha é impressa.
2. **O app imprime dois totais que discordam.** `Total para JULIANE BENETTI`
   diz **R$ 261,48** e `Total da Fatura em Real` diz **R$ 193,08** — e são os
   R$ 193,08 que a itemização reproduz ao centavo. Nos extratos de 30/08 os dois
   batiam, então a divergência é do documento, não da leitura (261,48 = 2×
   compras − pagamento, que não é conta de nada; parece defeito do próprio app).
   Fica com o total que a itemização prova, **avisando na saída** — e só quando
   há **um** cartão no documento: com vários, o subtotal por cartão é a única
   forma de saber quanto é de quem.

**Terceiro defeito, achado ao consertar o segundo:** a dedução do saldo anterior
pegava a fatura **mais recente** do cartão na base, não a última que venceu
**antes** daquele ciclo. Com o `financeiro.json` inteiro em mãos (fallback novo,
porque o `/tmp` só tem o que a última leitura produziu), a fatura do próprio
ciclo já podia estar gravada e o bloco nunca fecharia.

Fatura nova: **0013 Out/26, R$ 193,08**, vence 15/10, com os 8 lançamentos.

Efeito: o "em aberto no cartão" caiu de R$ 31.734,81 para **R$ 30.532,24**.
Suíte em **470 testes**, `conciliar.js` íntegro.

**A fatura oferece parcelamento a 12,50% a.m. / 310,98% a.a. (CET 13,05% a.m.,
335,85% a.a.)** — mesma faixa dos parcelamentos do Itaú. Está registrado aqui
porque é a oferta que aparece impressa todo mês.

### "Já paguei e continua aparecendo em aberto" — previsto x não dá para conferir (22/09)
A Juliane disse: *"percebi que já paguei algumas contas mas ainda aparece em
aberto no painel"*. Conferido antes de mexer: **o extrato do Itaú importado vai
só até 18/09** (última linha que de fato movimentou a conta) e o dia é 22/09.
Tudo que ela pagou nesses quatro dias é invisível para a dashboard. Nenhuma das
contas em questão aparece como paga no arquivo, e nenhuma está lançada duas
vezes — não havia erro de dado, havia arquivo velho.

**Mas a tela escondia a diferença, e essa parte era erro meu.** Conta prevista
que já venceu tem dois significados que a tabela de vencimentos dizia com a
mesma palavra, "previsto":

| | O que quer dizer | Como aparece agora |
|---|---|---|
| O extrato **alcança** a data e não traz o pagamento | ela realmente não apareceu lá | **previsto · não apareceu no extrato** |
| O extrato **não alcança** a data | a dashboard não tem como saber — pode estar paga | **não dá para conferir** |

É a mesma guarda que já impedia o fechamento do plano de acusar errado
(`extratoCobreAte`), agora ditando a linha da tabela, e pelo mesmo motivo:
**nunca dizer "você não pagou" onde a única coisa que se sabe é que falta
arquivo.** Abaixo da tabela, uma nota diz quantas contas estão nessa situação e
até que dia o extrato enxerga — só quando existe alguma.

**Conta paga por outro caixa nunca entra nessa conversa.** A primeira versão
carimbou a **Contabilidade STIMA** com "não apareceu no extrato" — e ela sai da
conta da Benetti UP, não deixa rastro no extrato pessoal por definição. Era
exatamente a acusação sem prova que este arquivo já proibia para o fechamento do
plano. `fora_da_conta` sai do julgamento.

Em Set/26: **4 contas** passaram a "previsto · não apareceu no extrato"
(condomínio, as duas escolas, IPTU — todas marcadas "deixo" por ela no plano) e
**1** a "não dá para conferir" (DAS do MEI, vence 20/09).

4 testes novos, **verificados revertendo a correção** (sem ela o primeiro
falha): conta vencida além do alcance não é dada como não paga, conta vencida
dentro do alcance diz que não apareceu, conta de outro caixa não é acusada, e
**existe conta vencida e prevista para o bloco ter o que provar** — sem esse
último os três primeiros passariam vazios. Suíte em **475 testes**.

**O que resolve de verdade é o arquivo novo**: exportar o extrato do Itaú até
hoje e importar. O bloco de pendências do topo não avisou porque o limiar é de
7 dias e o atraso era de 4 — e baixar o limiar transformaria o aviso em papel de
parede. A informação agora está onde ela é lida: na linha da própria conta.

### "Te mandei o extrato do Nubank e do Bradesco, verifique em todos" (22/09)
Eu tinha respondido olhando **só o extrato do Itaú**. A Juliane corrigiu — e
estava certa: existem quatro contas, e duas delas ela já tinha mandado. Olhando
as três, **uma das contas em aberto estava paga de verdade**.

- **Contabilidade STIMA, Set/26, R$ 405,00: paga em 18/09** pela conta da
  Benetti UP no Nubank. A tela continuava listando como a pagar, e o alerta do
  celular continuava mandando pagar — quatro dias depois de paga.
- **DAS do MEI (R$ 87,05, dia 20) e DAS-Simples Nacional (R$ 227,67, pago em
  21/09 pelo Nubank) são tributos diferentes**, não duplicata: em Ago/26 os dois
  foram pagos no mesmo dia, de contas diferentes, com valores diferentes (R$
  87,05 pelo Itaú, R$ 473,30 pelo Nubank). O do MEI segue sem prova — o extrato
  do Itaú para em 18/09.
- Condomínio, as duas escolas e o IPTU **não aparecem em nenhuma das três
  contas**. O extrato do Itaú alcança as datas deles e não traz o pagamento.

**O defeito: `saiDoCaixaDela` estava sendo usado para duas perguntas
diferentes.** Ele tira a conta PJ dos **totais** — certo, o dinheiro não saiu do
salário dela. Mas estava tirando também da **deduplicação**, e aí a projeção
prometia de novo uma conta já quitada. *Quem entra no total* e *o que prova que
a conta foi paga* são perguntas distintas: `jaLancadaNoMes(mes)` olha todas as
contas, `saidasForaDoCartaoDoMes(mes)` continua olhando só a dela.

Corrigido nos **dois** lugares que têm cópia da regra — a dashboard e o
`contas-a-vencer.js`, que alimenta o alerta do celular. O do alerta era o pior
dos dois: chega no telefone dela antes de decidir o que pagar.

**A conta que o outro caixa pagou não some da lista — aparece quitada**, com o
selo "pago pela conta da Benetti UP". Sumir em silêncio é o espelho do mesmo
problema: a linha existe para lembrar, e ela precisa ver que fechou. Sai dos
totais do mesmo jeito.

2 testes ajustados e 2 novos. Os dois que quebraram estavam **certos em
quebrar**: contavam as linhas marcadas `data-fora-da-conta` supondo que só
houvesse previstas, e agora há também as quitadas. O que exigia "o rodapé não
soma o boleto da empresa" passou a dizer explicitamente quando **não há** conta
de outro caixa em aberto no mês, em vez de passar vazio. Suíte em **476 testes**;
a correção do alerta verificada revertendo-a (sem ela, a STIMA volta a aparecer).

### O extrato até 22/09 chegou, e fechou a conta de setembro (22/09)
O arquivo veio com nome `itau_extrato_082026`, mas o período impresso é
**23/08 a 22/09**, emitido às 20:53 de 22/09 — é o extrato do dia, que era o que
faltava. **Fecha nos 18 intervalos de saldo**, sem resíduo. O de 13/09 e o de
05/09 foram podados pela regra de sobreposição (28 e 37 linhas descartadas) e
só contribuíram com os agendados mais distantes.

**O que ele resolveu:**

- **DAS do MEI: pago em 21/09**, R$ 87,05 — era o único item em "não dá para
  conferir". Confirma também que ele é mesmo outro tributo, pago três dias
  depois do DAS-Simples da empresa (R$ 227,67, Nubank, 21/09) e de conta
  diferente.
- **Claro de 21/09**, R$ 74,90 — segunda cobrança da operadora no mês, além dos
  R$ 149,80 de 08/09.
- **Cenira (R$ 646), locker (R$ 223) e van do Luca (R$ 480) deixaram de ser
  projeção**: estão no extrato como Pix agendado para 25 e 28/09, com valor
  exato. "Vence em 3 dias" em vez de "previsto".
- Com o extrato alcançando hoje, **"não dá para conferir" sumiu da tela** — a
  guarda funcionou e depois se apagou sozinha, que é o comportamento certo.

**O que ele confirmou, e não era o que se esperava:** condomínio, as duas
escolas e o IPTU **não estão no extrato**, agora que ele cobre o mês inteiro.
Não é lacuna de arquivo — é o plano dela, que marcou os quatro como "deixo".

**O que ele revelou:** a conta fechou 22/09 em **−R$ 1.061,35**, usando o limite.
Em 2026 o cheque especial já custou **R$ 781,05** em juros e IOF (R$ 233,75 só
em 26/05). E os R$ 1.349,00 de Pix agendado para 25 e 28/09 entram antes de o
salário compensar.

`conciliar.js` íntegro, suíte em **475 testes**.

### O saldo real do Mercado Pago, e o que 5 meses de atraso custaram (23/12)
A Juliane mandou quatro prints do app do Mercado Pago. **É o dado que este
arquivo pede desde 31/08**, quando registrou que o saldo dos três contratos
suspensos era "o do contrato original, não o saldo corrigido pelos encargos do
atraso" e que "sem pagamento, o valor real cresce".

**A conferência fecha de um jeito que não deixa dúvida:** cada valor gravado era
um múltiplo exato da parcela, e o do app é esse mais a mora.

| Contrato | Gravado (nominal) | App (23/12) | Encargo |
|---|---|---|---|
| Empréstimo Pessoal (05/06) | 16 × 1.294,38 = 20.710,08 | **20.873,06** | 162,98 |
| Parcelas Fixas (21/08) | 12 × 752,29 = 9.027,48 | **9.380,61** | 353,13 |
| Transferência Pix (21/08) | 10 × 1.254,57 = 12.545,70 | **13.065,92** | 520,22 |
| **Total** | 42.283,26 | **43.319,59** | **1.036,33** |

O total do app na tela de resumo é R$ 43.319,59 — bate ao centavo com a soma dos
três.

**A contagem das parcelas confirma a decisão dela de 31/08, e refina:** do
empréstimo de junho foram pagas 2 de 18 (a 3ª, de 28/08, está *parcialmente*
paga — R$ 919,13 onde a mora pediria mais de R$ 1.294); dos dois de 21/08 não
foi paga nenhuma. O app pede **R$ 12.173,38** para ficar em dia.

**O cadastro passou a guardar os dois números**, porque eles respondem perguntas
diferentes: `montante` é o que o credor cobra hoje, e `montante_nominal` é a soma
das parcelas sem encargo — era só este que existia. `montante_fonte` e
`montante_em` dizem de onde veio e quando, que é a disciplina do `total_fonte`
do 3711 e do `pago_fonte` das faturas.

**E o que o número revela é contraintuitivo, e muda a prioridade:**

| | |
|---|---|
| Mercado Pago, 3 contratos, ~5 meses sem pagar | **R$ 1.036,33** |
| Azul 3794, rotativo, **um** mês (fatura de 01/11) | **R$ 2.959,73** |

Não pagar o Mercado Pago por cinco meses custou **um terço** do que o rotativo
do Azul cobrou em um. A mora ali incide só sobre a parcela vencida; o rotativo
do cartão incide sobre o saldo inteiro, todo mês. **Se houver dinheiro para
escolher uma dívida, é a do cartão, não a do Mercado Pago** — ao contrário do
que o alerta vermelho do app sugere.

Dívida total hoje: **R$ 193.592,77** (R$ 49.112,31 de cartão, R$ 76.079,23 de
consignado, R$ 43.319,59 de Mercado Pago, R$ 21.314,76 da Cenira e R$ 3.766,88
de outras). Suíte em **538 testes**, `conciliar.js` íntegro.

### O formato mais usado era o único sem conferência de saldo (23/12)
A Juliane mandou os **extratos mensais fechados** de set, out e nov em PDF e,
em seguida, o **extrato diário em XLS de 23/12**. O XLS resolveu sozinho: ele
cobre **01/09/2026 a 05/01/2027** — quatro meses num arquivo, no formato nativo
que o importador já lia. Os três PDFs mensais ficam versionados como segunda
fonte; **construir um leitor para eles seria trabalho para obter um dado que o
XLS já dá melhor.**

**E foi o XLS que expôs o buraco: `conferirSaldos` nunca rodava nele.**
`lerExtratoXls` devolvia `saldos: null` e o dado estava no arquivo o tempo todo
— 59 linhas de `SALDO TOTAL DISPONÍVEL DIA` na quinta coluna, lidas e jogadas
fora. Ou seja: o formato que ela mais usa era o único **sem** a guarda que
recusa gravar leitura errada, a mesma que já achou um estorno de R$ 1.300,00
sumindo no PDF. Verificado dos dois lados: com um valor corrompido de propósito
a conferência acusa 4 intervalos e nomeia o dia; sem coletar os saldos, nada é
conferido.

**No primeiro uso ela acusou R$ 1.889,14 em 21/12 — e a culpa era da regra, não
do dado.** `conferirSaldos` tratava o último saldo como o "saldo em conta" do
topo do PDF, que **já abate o que está agendado**. No XLS isso não vale: lá o
último saldo é um `SALDO TOTAL DISPONÍVEL DIA` como qualquer outro, do último
dia que movimentou, e ele não sabe nada do que vem depois. A soma varria o
salário de 23/12 e os quatro Pix agendados para dentro de um saldo que fecha
antes deles. A conta do dia bate ao centavo (−410,03 + 318,05 = −91,98).
`saldoFinalIncluiAgendado` separa os dois; os três PDFs já versionados
continuam fechando.

**158 lançamentos importados**, set a dez, com os **58 intervalos de saldo
fechando**.

**Três regras que a truncagem derrubava, e uma natureza errada:**

- **`TOKIO MARIN`** — o extrato corta o "E" final de `TOKIO MARINE` e o seguro
  do carro (R$ 285,97) caía em `nao_classificado`. Sexta vez que essa mesma
  truncagem aparece.
- **`PAG BOLETO SEM PARAR`** — existia só a forma Pix da regra.
- **`EST SANASA`** — o estorno da conta de água (R$ 141,85, debitada e
  devolvida em 16/11) não tinha regra nenhuma.
- **E o estorno entrou POSITIVO.** A suíte acusou na hora: *"estorno positivo só
  existe para cancelar crédito de parcelamento"*. Estava certa — os outros 85
  estornos da base são negativos, que é o que faz a devolução **abater** o gasto
  em vez de somar. O importador do extrato gravava `Math.abs()` sem exceção;
  agora trata `estorno` como o importador do holerite já tratava.

**Lançamento fora de 2026 agora é recusado e DITO.** O extrato traz um Pix
agendado para 05/01/2027 (Claro, R$ 157,80). Gravado, ele cria um mês `Jan/27`
que nenhuma tela mostra — invisível, mas somando por fora: foi exatamente o que
fez o seletor de âmbito divergir da tela em R$ 157,80. Fica de fora com aviso,
e volta quando a dashboard abrir 2027.

**Quatro testes ficaram vermelhos sem nada estar quebrado, e três eram a mesma
armadilha de sempre** — a âncora em dado vivo, que este arquivo já documenta
três vezes:

1. *"Meses além das faturas importadas contêm só parcelas futuras"* — a premissa
   valia enquanto o extrato nunca passava das faturas. Agora passa: Dez/26 tem
   22 lançamentos de conta legítimos. Passou a olhar só o lançamento **de
   cartão**, que é onde a ausência da fatura seria defeito de verdade.
2. *"Cenira vem marcada como compromisso fixo"* (×2) — o Pix de dezembro virou
   lançamento real e ela saiu da projeção de **Out/26**, que o teste fixava.
   Agora procura o mês em que a conta está projetada.
3. *"Boleto de cartão bate com a fatura correspondente"* — **este não era teste
   preso a dado vivo, era achado real.** O teste aceitava qualquer fatura
   daquele mês, e comparou o boleto do Amazon de 23/11 (**R$ 337,34**) com a
   fatura do Azul (R$ 8.302,80), a única de novembro na base. A fatura tem de
   ser a do mesmo cartão — e a do **0013 de novembro nunca foi importada**.

Suíte em **538 testes**, `conciliar.js` íntegro.

**O que ficou em aberto:**

1. **Faturas de novembro e dezembro de todos os cartões.** O boleto de 23/11
   prova que a do 0013 existe e saltou de R$ 193,08 para **R$ 337,34**.
2. **Holerites de out, nov e dez** — 5 créditos de salário contam como receita
   sem o detalhe dos descontos (R$ 12.468,53).
3. **33 lançamentos sem regra, R$ 5.819,43**, entre eles o `PIX TRANSF COLEGIO`
   de R$ 2.637,00 e o `CRED CONSIGNAD` de −R$ 253,61 que volta no dia seguinte.

### A fatura que não traz dado novo, e o leitor dizendo por que recusou (25/10)
Logo depois, a Juliane mandou mais uma: a fatura do **3794 de 01/10**, que já
estava gravada desde 21/09. Arquivo diferente dos dois anteriores (md5 próprio),
então não é cópia repetida — é outra visão da mesma fatura.

**O leitor recusou, e estava certo:** a itemização lida dá R$ 14.774,63 contra os
R$ 15.128,18 impressos. A causa é a **camada de texto degradada**, a mesma já
documentada em 21/09: o `pdftotext` injeta espaço dentro de palavra
(`La nça me nt os`, `AP PLE.CO M /B ILLSAO PAU LO`), e aí a linha de lançamento não
casa com padrão nenhum. Quatro compras da Apple e uma da NanoNoble ficaram de
fora. Este PDF também não traz boleto nem linha digitável — são 5 páginas, sem a
ficha de compensação —, então as duas conferências novas do total não tinham onde
se apoiar.

**E ele não traz dado novo: todos os campos que imprime batem com o que já está
gravado** — vencimento, total, fatura anterior, pagamento de R$ 14.270,31, saldo
financiado zero, e o `Total dos lançamentos atuais` igual à soma dos **27
lançamentos** que já estão na base (vindos do XLSX, fonte independente). O
repasse de IOF de R$ 13,31 inclusive.

**O que mudou foi a mensagem de erro.** Era a segunda vez que esta mesma recusa
aparecia sem dizer o motivo, e a mensagem é lida exatamente quando ninguém lembra
o que fazer. Agora ela conta: quantos cabeçalhos de seção só foram achados
ignorando os espaços, que o cabeçalho da fatura fecha mas a itemização não, que
`-raw` não resolve (funde as duas colunas) e que **o caminho é pedir em XLS**.

O medidor não é um palpite sobre o arquivo: é o **próprio leitor registrando que
precisou do conserto** para achar cada rótulo (`reSemEspaco`, que já existia).
Nas duas faturas boas de hoje o contador fica em zero e nenhum aviso falso
aparece.

### Três nomes para a mesma escola, e o alerta acusando ela de não pagar (25/10)
A Juliane mandou as faturas do **4846 (venc. 26/10)** e do **3794 (venc. 01/11)** e o
**extrato de 26/08 a 25/10**. O extrato fecha nos 34 intervalos de saldo, sem
resíduo — e foi ele que expôs o pior defeito desta rodada.

**O alerta do celular estava dizendo que ela não pagou as duas escolas, com os
dois boletos pagos no extrato:** `PAG BOLETO ESC INF NO MUNDO CORES LTDA`
R$ 1.156,10 em 13/10 e `PAG BOLETO SERVICO SOCIAL DA INDUSTRIA` R$ 545,66 em
15/10.

A causa não estava no alerta: **o importador do extrato reescrevia a mesma conta
com nomes diferentes conforme a linha do banco.** A escola da Valentina saía como
`Escola Mundo Cores` ou `Escola da Valentina`; a do Luca, como `Sesi`,
`Escola do Luca` ou `Escola do Luca (SESI)`. Como `CHAVE_RECORRENTE` sai da
descrição **já reescrita**, três nomes viravam três contas: a projeção nascia da
família do `PAG TIT INT` e não enxergava o pagamento que chegou pela outra linha.

**É o espelho exato do erro de 23/09.** Lá uma regra apagava a distinção entre
**duas** contas (as duas Claro); aqui três nomes escondiam que é **uma**. E
`agruparPorLinhaDeBanco()`, que existe justamente para decidir isso pela linha do
banco, **só roda dentro de uma família** — com a família já partida em três, ela
nunca tem chance.

Corrigido onde é a causa: **uma conta, um nome.** As três regras de cada escola
passaram a escrever `Escola da Valentina` e `Escola do Luca` — que são as chaves
que `plano_do_mes` já guarda (`prev|escola da valentina`, `prev|escola do luca`),
então nenhuma decisão dela foi apagada. Os 6 lançamentos já gravados foram
renomeados junto; sem isso Jun/26 continuaria numa família própria, e a
reimportação não alcança mês cujo arquivo não existe mais.

**Teste novo, e ele de propósito não olha texto nenhum** — que é a lição que este
arquivo já registra duas vezes (*"filtro por descrição não responde 'esta conta
foi paga?' nesta base; o que responde é valor e data"*): **nenhuma conta projetada
pode ter, no mês projetado, um lançamento de caixa da mesma categoria e pessoa com
valor dentro da faixa histórica daquele perfil.**

- **A faixa, não o valor previsto.** A projeção é a mediana e a conta quase nunca
  chega na mediana: a Valentina foi paga em R$ 1.156,10 numa projeção de
  R$ 1.086,60. Exigir igualdade deixava passar justamente um dos dois casos.
- **Só lançamento de conta, nunca de fatura.** A primeira versão acusou falso:
  `encargos_financeiros`/Família existe nos dois lugares, e os R$ 217,97 de juros
  do rotativo do 4846 caíam dentro da faixa do juro do cheque especial
  (R$ 44,08 a R$ 233,75) sem ter nada a ver com ele. Recorrente nasce do extrato,
  então é no extrato que o pagamento dela tem de aparecer.

**Verificado revertendo os nomes**: o teste falha e nomeia as duas escolas.

### A devolução de um pagamento, provada pelas três fontes ao mesmo tempo (25/10)
A fatura do 4846 traz `Ajuste Débito R$ 4.559,34` dentro das compras, e o extrato
traz os dois lados: **`PGTO MIN ITAU UNICLASS MC BLA −4.559,34` em 07/10** e
**`SISPAG PIX ITAU UNIBANCO HOLDI +4.559,34` em 13/10**. Ela pagou o mínimo do
Black e **o banco devolveu o dinheiro seis dias depois** — e ainda assim a fatura
cobrou R$ 340,36 de juros, mora e multa. Por que a devolução aconteceu, só o Itaú
responde.

Isso são duas classificações, e as duas estavam erradas por omissão:

- **No cartão, `Ajuste Débito` caía como `despesa`** e inflava outubro em
  R$ 4.559,34 de gasto que não existe. Virou `natureza: ajuste` — que é o que a
  base já usa para a linha que lança o outro lado de um mesmo fato — e **continua
  no `cobrado`**, diferente de `pagamento`, que é o que mantém a tela batendo com
  o valor que a fatura cobra.
- **No extrato, `SISPAG PIX ITAU UNIBANCO HOLDI` caía como `receita`**, inflando
  o rendimento tributável do IRPF em R$ 4.559,34. Virou `transferencia` /
  `pagamento_fatura`, a mesma natureza do pagamento que ela desfaz. Regra presa na
  **entrada**: dinheiro saindo para o Itaú Holding é outra coisa.

**A suíte não pegaria a primeira sozinha, e isso era um buraco.** Com o recálculo
também excluindo `ajuste`, os dois lados passariam a concordar com um gasto
fantasma dentro. Teste novo, na forma genérica: **nenhuma despesa de cartão pode
ter o valor exato de um pagamento da mesma fatura.** É o espelho do teste que já
existia do lado do extrato, só que dentro da própria fatura.

Ele pegou três casos na primeira rodada e **dois eram falso positivo meu**, cada
um virando uma exclusão com motivo próprio:

1. **Compra cancelada** — `CTK*MGDASH 144,99` tem `CANCELAMENTO DE COMPRA
   −144,99` ao lado, na mesma fatura: já está neutralizada.
2. **Cobrança recorrente** — `SEGURO SUPERPROTEGIDO R$ 9,99` cai todo mês no
   3987, e as faturas de Jun e Jul/26 foram de R$ 9,99 cravados. Devolução de
   pagamento é evento único; o que a fatura cobra todo mês não é devolução.

E tinha um furo meu dentro do próprio teste: **o pagamento contava como o crédito
que neutraliza a linha**, e assim desarmava tudo. O que neutraliza uma compra é o
estorno dela, não a quitação da fatura passada. Sem essa linha o teste passava
mesmo com a devolução lançada como despesa — verificado revertendo a correção.

### `Pagamentos efetuados`: o mesmo campo com dois rótulos, e o total provado três vezes (25/10)
O leitor do PDF recusou a fatura do 3794. **Estava certo em recusar e errado no
motivo**: o Itaú imprime **dois rótulos diferentes** naquele campo do resumo —
`Pagamento efetuado em DD/MM/AAAA` quando houve um pagamento só, e **`Pagamentos
efetuados`** (plural, sem data) quando houve mais de um. O leitor só conhecia o
primeiro, então lia R$ 0,00, o saldo financiado não fechava e **uma fatura
perfeita era barrada**. A data continua saindo só do rótulo datado: no plural ela
não existe no documento.

**Mesmo com isso corrigido o resumo não fecha — e a culpa é do documento.** O
3794 imprime `Pagamentos efetuados −144,99` e `Saldo financiado 14.983,19`, mas o
`Total desta fatura` é `anterior + atuais + encargos` **sem abater os R$ 144,99**.
O 4846, com pagamento datado de verdade, abate.

**O que destrava é que o total é impresso três vezes.** Além do resumo, ele está
no boleto (`Valor do Documento`) e **dentro da linha digitável** — nos 47 dígitos
do Itaú, os 10 últimos são o valor em centavos. A linha digitável é a prova mais
forte, porque não depende de nenhum rótulo ter sido lido certo.

- **Duas impressões do total divergindo = recusa**, porque aí a leitura errou.
- **O resumo não fechar por exatamente o valor da linha de pagamento, com as
  outras duas impressões confirmando o total, vira AVISO** — e a divergência fica
  **declarada no dado** (`divergencia_documento`), como o `total_fonte` do 3711
  ficou. Sem isso, `saldo anterior = total − cobrado` não fecha e ninguém sabe por
  quê; com ela, a diferença tem nome, valor e motivo.
- **A declaração tem guarda própria para não virar a forma de calar o teste:** o
  valor dela precisa ser exatamente a diferença e precisa dizer o motivo.
  Verificado gravando o valor errado de propósito.

**De quebra, o teste da devolução explicou a divergência:** os R$ 144,99 dos
`Pagamentos efetuados` são exatamente a compra `CTK*MGDASH` cancelada em 29/09. O
Itaú parece ter contado esse cancelamento como pagamento **além** de listá-lo na
itemização; o total impresso credita uma vez só. É leitura, não fato — mas o
boleto manda, e ele cobra R$ 23.430,98.

### A truncagem do PDF, de novo, em três lugares (25/10)
A terceira, quarta e quinta vez que o mesmo defeito aparece. **Quando uma regra
casa texto da fatura, ela tem de casar também o texto cortado na largura da
coluna.**

- **`CANC PARC DE R`** (de `Canc Parc De Ref Cp`) não casava em
  `DIVIDA_PARCELADA`: **12 × −R$ 1.734,19 = −R$ 20.810,28** entravam como consumo.
  É o cancelamento do parcelamento automático que o próprio Itaú fez em 21/09.
  O mesmo texto também derrubava a exceção da suíte que permite as 11 parcelas
  antecipadas caírem juntas em Out/26.
- **`CANC PARCELA S`** (de `Canc Parcela Sem Juros - <lojista>`) perde o nome do
  lojista inteiro, e `foiEstornada()` casava o espelho **pelo nome**. Agora, em
  segundo lugar, casa pela **estrutura**: mesmo cartão, mesmo número de parcelas,
  e os dois totais zerando ao centavo. Duas compras diferentes coincidirem nas
  três coisas, com uma delas sendo linha de cancelamento, não acontece por acaso.
- **`DENTALKIDSCAMPINASBRA` e `OMEGA`** — o PDF imprime o estabelecimento **sem
  os espaços** que o XLSX tem e cortado. Nenhuma decisão nova: é a mesma
  classificação que esses estabelecimentos já têm na base (`dental ?kids`,
  `^omega\b`, mais `drogaria` na família de farmácia e `tagelatto`). Os sem
  regra caíram de 38 para 20.

**E a truncagem derrubou um discriminador que este arquivo documentava.** A regra
que mandava o pagamento do 0442 para o âmbito da Benetti UP nasceu (23/08) do
**"S" final de UNICLAS*S*** — mas o PDF entrega `FATURA PAGA Itau Uniclas`, e o
Black também é "Itau Uniclas*s* Black". Em 22/10 um pagamento de **R$ 4.550,14**
foi carimbado como do 0442 sem nada provar isso, e a fatura do 0442 daquele ciclo
era de R$ 1.604,01 — **menos de metade**. A regra agora exige o nome inteiro; o
texto truncado entra como pagamento de fatura genérico, Família. **Não saber de
qual cartão é um resultado; chutar o âmbito não é.**

### O que os três arquivos resolveram, e o que ficou aberto (25/10)
- **4846 Out/26 era R$ 11.911,63 (foto de ciclo aberto) e é R$ 18.358,98**, vence
  **26/10**. O 3794 ganhou **Nov/26 com R$ 23.430,98**, vence 01/11 — rolou
  R$ 14.983,19 e levou **R$ 2.959,73 de juros, mora e multa num mês só**.
- **0013 Out/26 marcada paga**: o extrato debita `PAG BOLETO BANCO BRADESCARD
  S A` de R$ 193,08 em 15/10 — exatamente o total, no dia do vencimento.
- **As duas escolas de outubro foram pagas** (13/10 e 15/10), e o boleto do SESI
  de R$ 545,66 em 15/10 responde a pergunta que estava aberta desde 23/09: **a
  parcela de outubro do carnê existe**.
- **Encargos financeiros de 2026 em R$ 6.036,87**, sendo R$ 3.061,42 no 3794 e
  R$ 2.061,65 no 4846.
- **Em aberto no cartão: R$ 49.305,39**, descontando o que rolou de uma fatura
  para a outra.

Em aberto, e nenhuma decidida por dedução:

1. **`PIX TRANSF COLEGIO19/10` de R$ 2.627,00.** "COLEGIO" já bateu mensalidade e
   ballet, então fica manual por decisão antiga deste arquivo. Não é a escola da
   Valentina nem a do Luca de outubro — as duas foram pagas por boleto dias antes.
2. **`FATURA PAGA Itau Uniclas` de R$ 4.550,14 (22/10): de qual cartão?** A
   aritmética aponta o Black (o 0442 daquele ciclo era R$ 1.604,01, e R$ 4.550,14
   é parcial plausível dos R$ 18.358,98), mas é inferência. A próxima fatura de
   qualquer um dos dois resolve.
3. **Por que o Itaú devolveu os R$ 4.559,34** do pagamento de 07/10.
4. **Holerite de outubro.** O extrato traz R$ 3.782,14 de salário (R$ 421,91 em
   15/10 + R$ 3.360,23 em 23/10) contando como receita sem o detalhe dos
   descontos; o Painel ainda projeta outubro pelo líquido de Set/26.
5. **10 lançamentos de extrato sem regra, R$ 3.418,32**, entre eles o
   `CRED CONSIGNAD` de −R$ 253,61 em 28/09 que volta no dia seguinte.

### 16 faturas do Itaú em XLSX, e a situação que não seguia o pagamento (23/12)
A Juliane mandou **16 faturas em XLSX** — os três cartões Itaú, de jul/26 a
jan/27. Seis já estavam gravadas e **bateram** (confirmação por fonte nativa do
que tinha sido lido de PDF), duas divergiam, oito eram novas.

**O XLSX é melhor que o PDF, e as duas divergências provam por quê:**

| | gravado (do PDF) | arquivo (XLSX) |
|---|---|---|
| 3794 Out/26 | 28 lançamentos | **31** |
| 3794 Nov/26 | 27 lançamentos | **26** |

- Os 3 a mais em Out/26 são o **IOF por compra**: o PDF imprime "Repasse de IOF"
  numa linha agregada e sem data (R$ 13,31), o XLSX lança os quatro separados,
  cada um colado na compra que o gerou — que é o que permite o IOF herdar a
  pessoa de quem comprou, regra que este arquivo já documentava e que a linha
  agregada não tinha como cumprir.
- O a menos em Nov/26 é um **pagamento que nunca existiu**. O PDF traz
  `Pagamentos efetuados −144,99` no resumo e o leitor criou um lançamento de
  pagamento; o XLSX não lista pagamento nenhum, e o cabeçalho não traz a frase
  "Você pagou". Era o cancelamento do `CTK*MGDASH` que o Itaú pôs no campo de
  pagamentos do resumo, estando ele já itemizado.

**E isso fechou a `divergencia_documento` declarada em 25/10.** Sem o pagamento
fantasma, o saldo anterior de Nov/26 é o total inteiro de Out/26 — R$ 15.128,18,
não os R$ 14.983,19 que o PDF imprimia — e **15.128,18 + 8.302,80 = 23.430,98**,
o total impresso, ao centavo. A divergência era o Itaú abatendo 144,99 do saldo
que rola; a cadeia do XLSX diz o número honesto. O campo saiu do dado.

**A correção do pagamento pela fatura seguinte pegou cinco faturas**, e duas
corrigem número que estava na tela:

- **4846 Set/26: pago era R$ 1.953,56 e é R$ 4.559,34.** O valor antigo vinha da
  foto de ciclo aberto de 22/09 (saldo anterior R$ 4.330,62); a fatura fechada de
  Out/26 traz **R$ 1.724,84**, e 6.284,18 − 1.724,84 = 4.559,34. **A base estava
  internamente contraditória desde 25/10** — Set/26 dizia que rolaram R$ 4.330,62
  e Out/26 dizia que chegaram R$ 1.724,84 — e ninguém tinha voltado em Set/26
  depois que a fatura fechada chegou.
- E esses R$ 4.559,34 são exatamente o pagamento de 07/10 **que o Itaú devolveu
  em 13/10** e relançou como `Ajuste Débito` dentro de Out/26. Agora a aritmética
  fecha dos dois lados: o saldo caiu com o pagamento e voltou com o ajuste.

**`FATURA PAGA Itau Uniclas` de R$ 4.550,14 (22/10): é do 0442, e a minha
inferência de 25/10 estava errada.** Naquele dia a aritmética apontava o Black
(a fatura do 0442 do ciclo era R$ 1.604,01, menos da metade) e ficou registrado
como inferência. A fatura do 0442 de Nov/26 traz o pagamento dentro dela, e
traz **dois**: R$ 1.604,01 em 02/10 e R$ 4.550,14 em 22/10, contra uma fatura de
R$ 1.604,01. O cartão ficou com **crédito de R$ 4.550,14** — `saldo_anterior`
negativo, consumido pelas compras de novembro (4.590,82 − 4.550,14 = 40,68, o
total da fatura). **Aritmética que aponta não é documento que prova**, e a
inferência estava marcada como tal justamente para o dia em que o documento
chegasse.

#### Quatro defeitos, três deles a mesma velha história
**1. A situação da fatura não seguia o pagamento corrigido, num dos dois
sentidos.** O importador sabia subir de `paga` para `paga_parcial` quando a
seguinte provava que sobrou saldo. Faltava o outro lado: quando ela prova que
**nada** foi pago, `pago` ia a zero e a situação ficava em `paga_parcial` — uma
fatura "parcialmente paga" com R$ 0,00 pago. É o mesmo erro do rótulo "Fatura
Paga" um degrau abaixo, e este **subestima o alarme** em vez de aumentá-lo.
Teriam entrado assim 3794 Out/26, 4846 Out/26 e 0442 Dez/26. `situacaoPeloPago()`
decide pelo `pago`; `aberta` e `parcelada` ficam intactas, porque ciclo em aberto
não é fatura esperando pagamento e fatura quitada por parcelamento tem o resto
cobrado em parcelas do outro lado.

**2. `Canc Parc De Ref Cp` caía em `estorno` no importador do XLSX** — a regra
existia só no leitor do PDF, criada em 25/10. É a **sexta vez** que uma regra
vive num importador e falta no outro. E aqui não é classificação, é natureza:
como `estorno` negativo, as 12 linhas **abatiam R$ 20.810,28 do gasto de Out/26**,
dinheiro que nunca foi consumo porque as compras que geraram a dívida já foram
contadas uma a uma. O `Canc Credito Parc Cp` (+R$ 9.700,82) ia junto.

**3. `Ajuste Débito` idem — e foi o teste de 25/10 que apontou.** Escrito naquele
dia justamente porque a suíte não pegaria o erro sozinha, ele acusou
`4846 Out/26 R$ 4.559,34 Ajuste Débito` na primeira rodada da reimportação. O
ajuste fica dentro de `compras` para continuar no `cobrado`, como no leitor do
PDF: tirá-lo faria a diferença virar saldo anterior fantasma. A prova de que as
duas leituras concordam é o `cobrado` de 4846 Out/26 — **R$ 16.634,14 nas duas**,
PDF e XLSX, lidos com um mês de distância.

**4. `PAG BOLETO ITAU UNIBANCO HOLDING S.A.` entrava como despesa.** A fatura
paga por **boleto**, forma que não existia no importador do extrato (havia Pix,
débito e `FATURA PAGA`). Em 03/11 isso cobrou duas vezes os mesmos R$ 40,68 — uma
no extrato e outra na fatura do 0442 de Nov/26, que é exatamente esse valor. Quem
achou foi o teste de boleto duplicado, na primeira importação em que as duas
pontas existiam ao mesmo tempo. De qual cartão é o boleto o extrato não diz, então
fica Família: **não saber é um resultado; chutar não é.**

#### O teste que contava pagamentos era âncora em dado vivo
"Cada fatura tem ao menos um pagamento registrado" comparava **o número de
pagamentos com o número de faturas**. Valia enquanto toda fatura vinha sendo
paga; com o Black e o Azul parados há meses, fatura sem pagamento nenhum é a
verdade, e o teste ficou vermelho sem nada estar quebrado. É a **quinta vez** que
esse mesmo defeito aparece neste arquivo.

A forma presa ao mecanismo é per-fatura e mais forte: **toda fatura com `pago > 0`
tem o pagamento lançado dentro da fatura seguinte** — é lá que o Itaú (e o
Bradesco) o imprime. Se o cabeçalho declara pagamento e a seguinte não o traz, o
dinheiro existe no resumo e em lançamento nenhum, que é o estrago que o teste
antigo tentava vigiar.

**Na primeira rodada ela acusou o 3711 — e estava certa em acusar, pelo motivo
errado.** "3711 Set/26 (pago R$ 383,57) — nada em Out/26": o pagamento está lá, no
bloco do **3987**, porque os dois são cobrados no mesmo documento e o Bradesco
imprime o débito inteiro dentro do bloco de um deles. O agrupamento passou a ser
por **cartão de cobrança** (`agrupa_cobranca_com`), pulando as faturas do mesmo
mês — dois números cobrados juntos têm fatura do mesmo mês e nenhum paga o outro.
Mesma lição de 23/09: ler por número, cobrar junto.

**Três testes novos, e o terceiro existe porque a identidade do cobrado é cega:**

1. **Nenhuma fatura marcada `paga`/`paga parcial` está com pagamento zerado** — e
   o par, nenhuma marcada `paga` deve mais do que foi pago. **Verificado
   revertendo a correção**: falha nomeando as três faturas.
2. **Toda fatura paga tem o pagamento dentro da seguinte**, com o guarda de que
   existe fatura paga conferível.
3. **Nenhum cancelamento muda de balde em relação à linha que ele cancela.**
   Cancelar compra devolve consumo (`estorno`); cancelar parcelamento devolve
   dívida (`divida_parcelada`). O par sempre soma zero — o que não pode é
   **atravessar a fronteira** entre "é consumo" e "não é", porque aí o dinheiro
   sai de um lado e entra no outro. **A identidade `gasto = cobrado − dívida −
   ajuste` não pega isso**: os dois lados andam juntos e ela continua fechando.
   Sem o teste, o único que reagia era um contador de categorias (44 contra 43),
   que não nomeia nada. **Verificado revertendo a regra**: ele acusa
   `Canc Credito Parc Cp (estorno) × Credito Parc Automat (divida_parcelada)` e
   `Canc Parc De Ref Cp (estorno) × Parc Automatico (divida_parcelada)`.

#### As três faturas de Jan/27 ficaram de fora, e isso agora é decisão urgente
`0442 Jan/27` **R$ 10.671,33**, `3794 Jan/27` **R$ 29.495,77** e `4846 Jan/27`
R$ 103,11 — **R$ 40.270,21** que a dashboard não pode mostrar, porque
`ANO_DASHBOARD` é 2026. Gravadas, criariam um mês que nenhuma tela mostra,
invisível e somando por fora: foi o que os R$ 157,80 da Claro de 05/01/2027
fizeram com o seletor de âmbito, e numa fatura de cartão o estrago é de outra
ordem de grandeza. O guarda do importador do extrato foi replicado aqui.

**Mas elas são lidas e usadas assim mesmo, e isso é de propósito:** a fatura
seguinte é quem prova quanto foi pago na anterior, então a de Jan/27 é evidência
sobre Dez/26 mesmo sem poder ser mostrada. O corte é só na hora de gravar.

**E o 4846 Jan/27 mostra por que a correção só vale para baixo:** ele é ciclo
aberto com 1 lançamento e `saldo_anterior` zero, o que sugeriria que os
R$ 27.103,05 de Dez/26 foram quitados. Não há linha de pagamento nenhuma. O
guarda das "duas leituras que divergem" recusou corrigir, que é exatamente o
comportamento certo: ciclo recém-aberto ainda não mostra o saldo que rolou.

#### A pasta do repositório não era importável de uma vez
`faturas-itau/` passou a ter, para quatro faturas, **duas versões que não batem** —
a foto do ciclo aberto e a fatura fechada, ou o mesmo conteúdo com rótulo de
situação diferente. O importador **para** nesse caso, que é a guarda contra somar
a mesma fatura duas vezes, e com isso a pasta inteira deixava de ser importável.

As quatro superadas foram para `faturas-itau/superadas/`, com um LEIA-ME dizendo
qual substituiu qual e por quê. **Nada foi apagado**: a foto do ciclo aberto é a
procedência do número que estava gravado antes de a fatura fechada chegar. Com
isso, `DIR_FATURAS=faturas-itau` reconstrói a base **sem nenhuma diferença nos
cabeçalhos** — conferido rodando por cima e comparando.

#### Regras novas
- **`(ckt|ctk)\*+affiliates`** — o Itaú escreve o prefixo da processadora Cakto
  das duas formas, `Ckt**` e `Ctk*`, com um ou dois asteriscos, e a fatura de
  Nov/26 trouxe `Ctk*affiliates Pr`, que não casava. O que identifica o lojista é
  o que vem **depois** do prefixo, então `ctk*mgdash` e `ctkmarilia` continuam de
  fora — são outros lojistas na mesma processadora.
- **`google cloud`** → `ferramentas`/Benetti UP, mesma família de
  Hostinger/OpenAI/Anthropic. Não é Google Ads, que tem regra própria. **Inferido
  do padrão já documentado, não confirmado por ela.**

#### O que os números dizem, e é o que importa
**O rotativo dos dois cartões parados está cobrando mais do que o salário dela.**

| Mês | Juros, mora e multa de cartão |
|---|---|
| Jan a Jul/26 | menos de R$ 100/mês |
| Ago/26 | R$ 856,42 |
| Set/26 | R$ 1.116,11 |
| Out/26 | R$ 236,58 |
| **Nov/26** | **R$ 6.504,17** |
| **Dez/26** | **R$ 8.086,38** |

Nov e Dez juntos: **R$ 14.590,55** — e crescendo, porque o rotativo incide sobre
o saldo inteiro e o saldo inclui o juro do mês anterior. O total do ano passou de
R$ 5.237,48 para **R$ 16.862,10**.

- **Em aberto no cartão: R$ 49.112,31 → R$ 68.100,56** (3794 R$ 28.838,99 ·
  4846 R$ 27.103,05 · 0442 R$ 9.190,95 · 3987 R$ 2.711,31 · 3711 R$ 256,26),
  já descontando o que rolou de uma fatura para a outra.
- **Dívida total: R$ 193.592,77 → R$ 212.581,02.** Os R$ 18.988,25 a mais são as
  faturas de novembro e dezembro chegando, e **R$ 11.624,62 deles são juro**.
- **0442 Dez/26 é R$ 9.190,95** — o cartão de tráfego pago voltou a carregar
  volume (R$ 4.590,82 em Nov/26 e R$ 9.190,95 em Dez/26).

Suíte em **580 testes**, `conciliar.js` íntegro.

**O que continua em aberto, e nenhuma decidida por dedução:**

1. **Abrir 2027 na dashboard.** Três faturas e um Pix da Claro já estão fora, e
   em dias o ano vigente deixa de existir na tela. É decisão dela.
2. **Por que o Itaú devolveu os R$ 4.559,34** do pagamento de 07/10, cobrando
   R$ 340,36 de juros e multa por cima.
3. **Holerites de out, nov e dez.**
4. **Faturas de nov e dez do 0013, 3987 e 3711** (Bradesco). O boleto de 23/11
   prova que a do 0013 existe e saltou para R$ 337,34.
5. **33 lançamentos de extrato e 116 de fatura sem classificação.** Entre os de
   fatura: `Di Gaspi`, `Pg *Applyfy Digi`, `Nanonoble`, `Campinas Shopping`,
   `Assiny*almeida`, `Pg *Mg Digital`, `Ggmax`, `Mp*melimais`, `Ctk*mgdash`.
6. **3 lançamentos de `Mensalidade - Plano Do Cartão` (R$ 0,00 líquido) seguem
   sem categoria** nas faturas de Ago e Set/26 do 3794, cujos arquivos não vieram
   neste lote. A regra existe; só alcança o mês que for relido.

### 2027 aberto: seletor de ano, e por que trocar o número seria errado (23/12)
A Juliane pediu para abrir 2027. **Trocar `ANO_DASHBOARD` de 26 para 27 era o
caminho óbvio e teria apagado 2026 inteiro da tela** — o histórico, as dívidas, a
projeção das recorrentes e o ano-calendário que ela ainda vai declarar no IRPF
entregue em 2027. Virou **seletor**, como o de âmbito, e os dois anos convivem.

**O mês continua pertencendo a um ano só, de propósito.** Fluxo de Caixa,
"vs. média anterior", "Pago em <ano>" e o IRPF são contas anuais por natureza;
juntar 24 meses numa lista só faria cada uma delas misturar dois
anos-calendário.

- `anoDashboard` é estado (`localStorage`), não constante. Abre no ano vigente
  se ele tiver dado; senão no mais recente que tiver. Ano guardado que não
  existe mais no arquivo é descartado — senão a tela abriria vazia sem dizer por
  quê.
- **Os anos vêm do próprio dado** (`anosComDado()`), nunca de uma lista no
  código: no dia em que chegar a primeira fatura de 2028 o botão aparece
  sozinho. Ele lê as transações **cruas**, não `todasTransacoes()` — perguntar
  "que anos existem?" a uma função já filtrada por ano devolveria sempre o ano
  selecionado.
- **O seletor só aparece com mais de um ano.** Botão único que não escolhe nada
  é papel de parede, a mesma regra do bloco de pendências.

**Havia duas cópias de `ANO_DASHBOARD` e de `mesNoEscopo`, e a segunda sombreava
a primeira** dentro de `popularFiltros()`. Com a constante virando estado isso
deixaria os selects de Lançamentos filtrando por um ano congelado enquanto o
resto da tela mudava. A cópia local foi removida.

#### `faturasDoCartao()` era uma função para duas perguntas
Ela devolvia **todas** as faturas, sem corte de ano, e era usada tanto para
somar o que a tela mostra quanto para achar "a fatura seguinte". Com um ano só
as duas coisas eram a mesma; com dois, misturar é caro nos dois sentidos:

| | |
|---|---|
| vista sem corte | Jan/27 somaria dentro do total de 2026 |
| cadeia com corte | o saldo rolado de Dez/26 pareceria dívida nova em Jan/27 |

O segundo é a dupla contagem já documentada em 22/09, agora na fronteira do ano.
Agora `faturasDoCartao()` é a **vista** do ano selecionado e `todasAsFaturas()`
é a **cadeia**, usada por `emAbertoQueNaoRolou`, por `pagamentosQueQuitaram`,
pela pendência "o ciclo seguinte já devia ter chegado" e pela lista de fatura em
atraso — esta última percorre a cadeia para olhar a seguinte mas **só emite
linha do ano selecionado**.

**Verificado deixando a vista sem corte**: 3 testes falham, e o "em aberto no
cartão" de 2026 salta de R$ 30.070,62 para R$ 70.340,83 somando Jan/27 dentro
do ano errado.

**O efeito disso no número, e ele é tranquilizador:** o em aberto de 2026 caiu
de R$ 68.100,56 para **R$ 30.070,62** — não porque dívida sumiu, mas porque o
saldo do Azul e do Infinite rolou para as faturas de Jan/27, onde aparece maior.
Somando as duas vistas, R$ 70.340,83: cada saldo rolado aparece **uma vez**, no
ano da fatura que hoje o carrega.

#### O IRPF não calcula ano que a tabela não cobre
Faixa, parcela a deduzir e limites valem para **um ano-calendário só**. Com o
seletor, a aba calcularia o imposto de 2027 com a tabela de 2026 e entregaria um
número com cara de fato. É a regra de ouro dos dados aplicada a uma **conta** em
vez de a uma célula: onde não há tabela, a tela diz que não há.

**O arquivo já descrevia o ano em prosa, em dois lugares que se contradiziam e
que nenhum código lia:** `_nota` fala dos limites da declaração de 2026 e
`_nota_tabela_progressiva` do ano-calendário 2026, enquanto os campos de topo
diziam `ano_calendario_de_referencia: 2025`. Virou campo —
**`ano_calendario_da_tabela`** — e é lido. **Verificado desligando a guarda:** a
tela passa a imprimir "Ano-base 2027" com os números de 2026.

#### A projeção das recorrentes ia parar sozinha em 1º de janeiro
`perfilDasRecorrentes()` filtrava o histórico por `mesNoEscopo`. Com o seletor em
2027, em 1º de janeiro **toda conta ficaria com um mês de histórico** — abaixo do
piso de 3 — e a previsão do mês inteiro sumiria em silêncio. É o Painel voltando
a dizer "só cartão", exatamente o defeito que a projeção pela mediana existe para
corrigir, e dispararia sozinho na virada.

**O histórico atravessa o ano; a projeção, não.** "Esta conta existe e quanto
costuma custar" é pergunta sobre o passado; quem continua preso ao ano é o alvo
(`recorrentesFaltandoEm(mes)`), que recebe um mês. São duas perguntas diferentes
sobre o mesmo dado, como já eram "quem entra no total" e "o que prova que a conta
foi paga". Corrigido nas três cópias (tela, `contas-a-vencer.js` e o recálculo
independente da suíte).

#### O alerta do celular cobrava três vezes o que ela deve — e isso é anterior a hoje
Achado ao testar uma janela que cruza o ano. **`contas-a-vencer.js` nunca
aprendeu a descontar o saldo que rolou**, regra que a tela tem desde 22/09:
ele somava o `em_aberto` cru de toda fatura da janela. **Oitava vez que uma
regra vive num lugar e falta no outro** — e esta é a pior delas, porque chega no
telefone dela antes de ela decidir o que pagar.

Só aparecia quando a janela cruza um mês, que é rotina. Em **28/11 com 5 dias**
ele dizia *"pagamento parado R$ 74.957,39"* listando o Azul de Nov/26
(R$ 23.430,98) **e** o de Dez/26 (R$ 28.838,99) — e o saldo anterior deste é
exatamente aquele.

E o bloco **saía da janela**, então dizia coisas diferentes conforme o dia: em
28/11 (depois da primeira correção) ficava vazio com R$ 50 mil parados, em 30/12
mostrava tudo. Mas ele não é lista de vencimento — existe para o valor parado
não sumir da tela. Agora é **onde a dívida está hoje**: por cartão de cobrança, a
fatura mais recente cujo saldo ainda não rolou, independente da janela. Estável
em qualquer data: **R$ 56.701,93**.

**Verificado revertendo os dois descontos:** 2 testes falham e o alerta volta a
anunciar **R$ 181.136,40** de fatura parada — mais de três vezes o real. Os
testes são a forma genérica: nenhuma fatura listada pode ter o saldo já rolado
para outra, e o total tem de ser menor que a soma ingênua do `em_aberto`.

#### Os dois testes de escopo afirmavam que só existe um ano
*"Todos os lançamentos estão no escopo de 2026"* e *"Nenhuma fatura de ano
anterior"* ficaram vermelhos — por a dashboard ter crescido, não por defeito.
O que eles protegiam de fato continua valendo e virou a afirmação certa:
**nenhum lançamento nem fatura cai fora dos anos que alguma tela mostra** —
data absurda (um 2019 digitado errado) some de todas as visões e soma por fora,
que é o estrago original dos R$ 157,80 da Claro de 2027.

**E a suíte passou a FIXAR o ano** (`trocarAno(ANO)`) em vez de torcer para o
navegador abrir no mesmo. Sem isso, em 1º de janeiro de 2027 a tela mostraria
2027 e a referência compararia 2026: **todo total divergiria sem nada estar
quebrado**. É a âncora em dado vivo que este arquivo já documenta cinco vezes, e
desta vez o gatilho tinha data marcada.

**Quatro recálculos da suíte misturavam escopo e sem-escopo**, e isso era
invisível com um ano só: `faturas` e `todas` sem corte contra `divida`/`ajuste`
com corte (a identidade do cartão divergia pelos 20 lançamentos de Jan/27), e o
`porAmbito` sem corte contra um `todasTransacoes()` que tem.

#### O que entrou, e o que ainda não dá para ver
As três faturas de Jan/27 e o Pix da Claro de 05/01/2027 foram importados. Os
dois importadores passaram a aceitar `['2026','2027']` — **o filtro não some**,
porque além do escopo ele é a guarda contra data absurda.

| Fatura | Vence | Total | Lançamentos |
|---|---|---|---|
| 3794 Azul | 01/01 | **R$ 29.495,77** | 7 |
| 0442 Infinite | 01/01 | **R$ 10.671,33** | 12 |
| 4846 Black | 26/01 | R$ 103,11 | 1 |
| | | **R$ 40.270,21** | |

**O 4846 de Jan/27 mostra por que a correção do pagamento só vale para baixo:**
é ciclo aberto, com 1 lançamento e `saldo_anterior` zero, o que sugeriria que os
R$ 27.103,05 de Dez/26 foram quitados. Não há linha de pagamento nenhuma, e o
guarda das "duas leituras que divergem" recusou corrigir — ciclo recém-aberto
ainda não mostra o saldo que rolou. Por isso o Black aparece nas duas vistas
sem dupla contagem: Jan/27 só traz o que é dele.

Suíte em **593 testes**, `conciliar.js` íntegro (55 faturas reconciliam).

**O que falta para 2027 ficar completo, e nada disso é dedução:**

1. **A tabela do IRPF de 2027**, quando a Receita publicar. Até lá a aba diz que
   não calcula aquele ano, em vez de calcular errado.
2. **Holerites de out, nov e dez/26** — ainda pendentes, e agora também os de
   2027 quando vierem.
3. **Faturas de nov e dez do 0013, 3987 e 3711** (Bradesco).
4. **O extrato de janeiro**, que é o que vai dizer o que de fato saiu.

### A dashboard zerada depois do deploy, e o salvamento que apagou tudo (23/12)

Depois do `atualizar.sh`, a Juliane mandou o print: **tudo zerado**. Painel com
"Sem dados", seletor de mês vazio, seletor de ano vazio.

**A primeira hipótese estava errada, e a própria tela desmentiu.** Eu disse que
devia ser `financeiro.json` com marcador de conflito do `git stash pop` — JSON
inválido faz `readFinanceiro()` devolver `null` e `/api/dados` responder 404.
Quebrei o arquivo de propósito aqui para comparar, e as duas telas **não são
iguais**:

| | 404 (JSON inválido) | a tela dela |
|---|---|---|
| `renderizarTodas()` | nunca roda — o `throw` vem antes | **rodou** |
| Blocos do Painel | caixas cruas, vazias | **"Sem dados · Use Ferramentas → Importar"** |
| Topo | **"⚠ Erro ao carregar dados"** | nada |

A mensagem "Sem dados" é desenhada pelo código, e o aviso de erro não existia.
Só há um estado que produz isso: **o servidor respondeu 200 com um arquivo
válido e vazio.** O dado não estava corrompido — tinha sido apagado.

**A causa é a tela gravar o objeto inteiro de volta.** `salvarDadosAutomatico()`
faz `POST /api/dados` com `JSON.stringify(dadosGlobais)`. Se a carga falha — a
aba estava aberta quando o PM2 reiniciou no deploy — `dadosGlobais` fica `{}`, e
o salvamento seguinte escreve esse `{}` por cima do arquivo bom. O servidor
respondia **200** e a tela dizia **"✓ Salvo"**. Pior: `salvarDadosAutomatico()`
**repete uma vez** quando falha, com um comentário dizendo que isso cobre
justamente o servidor reiniciando num deploy — então a segunda tentativa
insistia em gravar o vazio.

Recuperado do próprio repositório (`git checkout HEAD -- data/financeiro.json`),
com cópia do arquivo de antes em `data/backups-deploy/` para o caso de ele ainda
guardar decisão dela: **2610 lançamentos de volta**.

**O guarda: o que está cheio no disco não pode chegar vazio.** Antes de gravar,
o servidor compara cada coleção do corpo com a do arquivo e **recusa com 409** se
alguma iria de cheia para vazia, dizendo quais e de que tamanho.

- **A regra não é "nada pode vir vazio"**: `pessoas`, `investimentos`, `receitas`
  e `despesas` estão legitimamente vazias no arquivo. É a forma exata do
  estrago, sem limiar inventado — nada de "recusar se perder mais de X%".
- **Vale só no `POST /api/dados`**, que é substituição total vinda do navegador.
  As outras duas rotas que gravam (importar carga, apagar carga) montam o
  payload a partir do arquivo que o próprio servidor acabou de ler, então não
  têm como carregar o vazio de uma aba velha.
- **Recusar pode, em tese, barrar uma ação legítima** — apagar a última dívida
  pela tela. Aceita-se, e a assimetria é o argumento: uma recusa custa um aviso,
  e o erro que ela impede custa o arquivo inteiro.
- **`writeFinanceiro()` virou atômica** (escreve ao lado e renomeia). Processo
  morto no meio da escrita deixava um JSON truncado; agora deixa o arquivo
  antigo inteiro. É a mesma perda por outro caminho.

**A tela passou a dizer POR QUE foi recusada.** Ela mostrava só
`servidor respondeu 409` — um número que não diz o que fazer. Agora lê o corpo
da resposta, e mais duas coisas mudaram no mesmo lugar:

1. **Não repete numa recusa.** O 409 é decisão do servidor, não falha de rede;
   repetir só repete o erro e esconde o aviso atrás de uma segunda tentativa. A
   repetição continua valendo para falha de rede, que é o caso para o qual ela
   foi escrita.
2. **O aviso de recusa fica até ser clicado**, em vez de sumir em 15s como os
   outros. Ele significa "esta aba está sem os dados"; sumir sozinho é como não
   ter avisado. E o texto genérico terminava em **"tente de novo"**, que é o
   conselho errado — quem resolve é recarregar.

6 testes novos, **verificados desligando o guarda de propósito** (3 falham, e o
arquivo é de fato esvaziado — só a gravação legítima do teste seguinte o repõe):
o objeto vazio é recusado, a recusa nomeia as coleções com o tamanho, o arquivo
fica **byte a byte** intacto, e — a outra metade, que importa igual — **o
salvamento legítimo continua sendo aceito e não muda nada do arquivo**. Guarda
que recusa tudo protege o arquivo impedindo a Juliane de usar a tela.

**Os POST desses testes não passam pelo `dadosGlobais` da página**, de propósito:
a essa altura da suíte ele pode carregar resíduo de teste, e gravá-lo é
exatamente o acidente que já apagou o plano de verdade dela uma vez. O corpo sai
do arquivo em disco. Todos os gravadores usam `JSON.stringify(x, null, 2)`, então
devolver o próprio arquivo é round-trip canônico — e um dos testes prova isso
comparando o texto byte a byte.

**Para a próxima vez: feche as abas da dashboard antes de rodar o deploy.** O
guarda agora impede o estrago, mas a aba velha continua sendo uma aba sem dados.

Suíte em **599 testes**, `conciliar.js` íntegro.

### A mesclagem que apagou 25 dias de agosto, e a guarda que se apagou junto (23/12)
A Juliane perguntou se todos os dados do ano estavam na dashboard, se faltava
coisa e se tudo fechava. Medindo, apareceu um buraco que ninguém tinha visto:
**o extrato do Itaú de agosto tinha só os dias 26 a 31.** De 1 a 25/08 não
existia nada — nem salário, nem condomínio, nem escola. Agosto aparecia com
R$ 6.989 de consumo onde os meses vizinhos têm R$ 12 a 18 mil.

**A causa não era arquivo faltando, era o importador.** A mesclagem substituía
o **mês inteiro** (`mesesLidos.has(t.mes_vencimento)`). Quando o extrato de
26/08 a 25/10 entrou, ele apagou os dias 1 a 25 de agosto que já estavam
gravados e que aquele arquivo não tem como conhecer.

É exatamente o defeito corrigido no importador do **Bradesco** em 22/09 — e que
nunca foi levado para o do Itaú. **Nona vez que uma regra vive num importador e
falta no outro.** Agora cada arquivo diz o período que cobre (`janelaDe`, que já
existia para podar sobreposição) e só dentro dele o gravado é trocado.

Reimportando os três extratos guardados, **voltaram 4 lançamentos de 24 e
25/08**, entre eles o crédito do salário de R$ 2.834,19.

**E a recuperação expôs o segundo defeito, que é mais sutil e mais perigoso.**
A guarda que marcava agosto como incompleto era a contradição *"o mês tem
holerite e o extrato não traz o crédito do salário"* — e ela **se apagou no
instante em que o crédito do dia 25 voltou**, com 23 dias do mês ainda
faltando. Guarda que some quando parte do dado volta deixa o mês pela metade
parecendo inteiro, e aí a tela volta a dizer que ela não pagou conta que o
arquivo nunca teve como mostrar.

**`cobertura.extrato_itau`**: o período que os arquivos declararam cobrir,
gravado pelo importador e acumulado (cobertura é conhecimento, não foto da
última importação). É a resposta **simétrica** de `extratoCobreAte()` — a
partir de quando o extrato enxerga.

- **Mês fechado que a cobertura toca pela metade é incompleto**, e a tela diz o
  que falta: *"faltam os dias até 22/08"*, em vez do motivo antigo que deixou
  de ser verdade.
- **Mês inteiramente fora da cobertura é DESCONHECIDO, não incompleto.** Os
  extratos de jan a jul entraram antes de isto existir; acusá-los seria inventar
  defeito. Não saber é um resultado.
- **Mês que ainda não terminou não é julgado**: o extrato não tem como cobrir
  dia que não aconteceu.

5 testes, com a cobertura **injetada em memória** em vez de presa a agosto estar
furado — amarrar o teste ao defeito o deixaria vermelho no dia em que ela
importasse o extrato que falta. É a quinta vez que essa armadilha aparece.
**Verificado desligando a guarda: 2 falham.**

**O que a auditoria mostrou de resto**, e é tranquilizador: nenhuma dupla
contagem, as 55 faturas reconciliam, todo líquido de holerite bate ao centavo
com o crédito no banco, e **nenhum buraco na numeração de parcelas** — que é o
sintoma clássico de fatura não importada. Sem classificação: 215 lançamentos,
R$ 16.867,64 sobre R$ 388.678,06 de despesa no ano, **4,3%**.

**Três faturas estão marcadas como quitadas sem terem sido**, cada uma provada
pelo saldo anterior da seguinte: 4846 Mar/26 (R$ 45,00), 4846 Abr/26 (R$ 89,40)
e **3794 Jul/26 (R$ 5.217,46** — pagou R$ 8.155,89 de R$ 13.373,35). É o defeito
do rótulo "Fatura Paga" documentado em 22/09, que não alcançou essas três. Não
muda a dívida de hoje, muda o histórico de quanto ela pagou em cada mês. **Em
aberto.**

**O Azul não tem fatura de Jun/26 e isso NÃO é fatura perdida:** o vencimento
mudou do dia 20 para o dia 1º nesse período, maio deixou saldo zero e julho
começa em zero. A cadeia fecha.

### A conta do Mercado Pago: o credor confisca na fonte (23/12)
A Juliane mandou os extratos de set a dez da conta Mercado Pago dela (pessoa
física) — a pendência que este arquivo pede desde 31/08. **Quinta fonte, e a
mais estranha das cinco: a conta nunca guarda dinheiro.**

Nos 13 movimentos, sem exceção: entra dinheiro e **sai no mesmo dia** como
`Débito por dívida — Empréstimos Mercado Pago`. O saldo volta a R$ 0,00 sempre.

**Isso corrige o que este arquivo afirma desde 31/08.** Os 3 empréstimos do
Mercado Pago constam como *"não estão sendo pagos"*, decisão dela — e eles
**estão** sendo pagos, só que não por ela: **R$ 655,78 entre setembro e
dezembro**, tomados na fonte. É parte da explicação do número que surpreendeu na
mesma semana: a dívida do Mercado Pago cresceu só R$ 1.036,33 em cinco meses de
atraso, porque isto abatia por baixo. **O saldo cadastrado não muda** — veio dos
prints do app de 23/12, que já refletem os confiscos.

**As duas pontas têm naturezas e âmbitos diferentes, de propósito:**

| | natureza | âmbito | por quê |
|---|---|---|---|
| entrada (Kiwify, Mercado Livre) | `receita` / `receita_afiliados` | **empresa** | é receita do negócio de afiliados, confirmado por ela |
| saída (o confisco) | `divida_parcelada` | **pessoal** | abate empréstimo pessoal dela |

**A entrada vai para o âmbito empresa porque o IRPF só olha
`ambito === 'pessoal'`** — é isso que impede receita de afiliados de inflar o
rendimento tributável dela. Mesmo tratamento, e mesmo motivo, do PIX da CSRA
Brasil já documentado: a Benetti UP é a única empresa cadastrada aqui e não vale
criar um terceiro âmbito. **Perguntado a ela antes, como aquele bloco manda.**

Dinheiro do negócio quitando conta pessoal já é padrão nesta base (a Benetti UP
pagou R$ 16.855 dos mesmos empréstimos) — aqui acontece sozinho, no mesmo dia.

**`extrato_mercado_pago` entrou em `ORIGENS_DE_OUTRO_CAIXA`** nos três lugares
que têm cópia da regra (tela, `contas-a-vencer.js` e o recálculo independente da
suíte, que **falhou com razão** em todos os 12 meses antes disso). Nada ali sai
da conta do Itaú.

`scripts/importar-extrato-mercadopago.js`, com a disciplina dos outros: **duas
conferências** (saldo inicial + movimentos = saldo final, e a soma das entradas
e das saídas bate com os totais impressos no cabeçalho), md5 contra cópia
repetida, guarda de ano, mesclagem **por janela** — a lição de hoje, aplicada de
saída — e grava só com `--aplicar`. Os quatro extratos fecham nas duas provas.

**Dois defeitos meus que a suíte pegou na primeira rodada:**

1. **O extrato usa o MESMO "ID da operação" nas duas pontas do confisco**, então
   o id do lançamento colidia. O sentido completa a chave, e é estável:
   reimportar gera o mesmo id.
2. **"Nenhum contrato com duas parcelas no mesmo mês" falhou, e estava certo em
   falhar.** O Mercado Pago não cobra parcela, ele confisca: valor irregular,
   quantas vezes caírem — 5 só em dez/26. A premissa "um contrato cobra uma
   parcela por mês" não vale para dinheiro tomado na fonte. A exceção é
   **estreita** (`origem === 'extrato_mercado_pago'`), porque afrouxar o teste
   para todo mundo esconderia a duplicação de verdade que ele existe para pegar.

**Os PDFs não foram versionados no repositório** (os outros extratos são), então
reconstruir esta fonte do zero exige pedir os arquivos de novo.

Suíte em **603 testes**, `conciliar.js` íntegro.

### As faturas do Bradesco de nov e dez, e o 3711 que nunca constava pago (23/12)
A Juliane mandou 6 PDFs do Bradesco. Cinco são faturas fechadas e **as nove
leituras fecham** (`total = saldo anterior + soma dos lançamentos`, e a soma dos
subtotais bate com o total do documento nos três meses de dois cartões).

| | Nov/26 | Dez/26 |
|---|---|---|
| 3987 | **R$ 4.410,44** · 92 lançamentos | **R$ 3.337,56** · 75 |
| 3711 | **R$ 394,33** · 9 | **R$ 30,38** · 1 |

**O vencimento mudou do dia 15 para o dia 28** entre outubro e novembro.

**Desconfiei de um erro que não existia, e conferir antes de afirmar foi o que
evitou escrever besteira.** As faturas de Out e Nov apareciam como pagas, e o
`saldo_anterior` da seguinte era exatamente o total delas — o que, numa fatura
do Itaú, significaria que rolou inteira. **No Bradesco não:** `saldo_anterior` é
o total da fatura anterior, não o que ficou devendo, e o pagamento vem como
linha negativa dentro da seguinte. Está nos dados: `PAGTO. POR DEB EM C/C` de
**R$ 2.967,57 em 15/10** e **R$ 4.804,77 em 30/11**. Os dois meses foram pagos
por débito automático, como ela decidiu em 23/09.

**Mas havia um erro real, e maior do que parecia: o 3711 nunca constava pago.**
`importar-faturas-bradesco.py` agrupava por **número de cartão** para achar "a
fatura seguinte". Como o documento imprime o débito inteiro dentro do bloco de
um dos dois, o "seguinte" do 3711 não tinha pagamento nenhum — e as faturas dele
de set, out e nov ficavam todas em aberto: **R$ 1.034,16 de dívida que o próprio
documento desmente** (1.270,97 = 887,40 + 383,57, e assim por diante).

É a mesma lição de 23/09 — **ler por número, cobrar junto** — que a tela e a
suíte já tinham aprendido e o importador não. **Décima vez que uma regra vive
num lugar e falta no outro.**

**Agrupar por vencimento não resolveria:** o 0013 vence no mesmo dia 15 e é
outro documento. Quem responde "estas faturas são cobradas juntas?" é
`agrupa_cobranca_com`. O teto por fatura continua (`min(pagamento, total)`), e o
que sobra passa para o outro cartão do mesmo documento — sem ele, o 3987 de
Set/26 voltaria a ter dívida negativa.

Teste novo, na forma genérica: **duas faturas do mesmo documento não podem
divergir no pagamento** — um documento, um débito. **Verificado revertendo o
importador: ele falha e nomeia o mês.** Suíte em **638 testes**, `conciliar.js`
íntegro.

**O que ficou em aberto, e nada foi decidido por dedução:**

1. **Existe um cartão 8960 que a dashboard não conhece**, com R$ 296,88 no ciclo
   aberto. Nunca apareceu em fatura fechada nenhuma.
2. **O extrato em aberto não fecha** (os subtotais por cartão não somam o total
   declarado) e por isso foi recusado — comportamento certo. O total que ele
   declara é **R$ 4.652,52**.
3. **`ler-extratos-abertos-bradesco.py` deduz o ciclo pelo "próximo dia 15"**, e
   isso deixou de valer quando o vencimento virou dia 28: ele apontou 15/01/2027
   para um ciclo que vence 28/01. Com o extrato recusado isso não gravou nada
   errado, mas a regra precisa sair do código e ler a data do próprio documento.
4. **Faturas de nov e dez do 0013 (Amazon) continuam faltando** — o último ciclo
   gravado é Out/26.

Em aberto do Bradesco hoje: **R$ 3.367,94** (3987 R$ 3.337,56 + 3711 R$ 30,38),
vencendo **28/12**.

### O sétimo cartão, e o extrato que eu disse que não fechava (23/12)
A Juliane confirmou que o **8960** é dela. Ele apareceu pela primeira vez no
extrato EM ABERTO de 23/12, com 4 lançamentos e R$ 296,88, e **nunca saiu em
fatura fechada nenhuma**. São 7 cartões agora, não 6.

**Que ele é cobrado junto com o 3987 não é suposição — a aritmética do documento
prova:** saldo anterior 3.367,94 (que é o total do documento de dezembro:
3.337,56 + 30,38) + 957,32 do 3987 + 30,38 do 3711 + 296,88 do 8960 =
**R$ 4.652,52**, o total declarado, ao centavo. Cadastrado com
`agrupa_cobranca_com: '3987'`.

**E isso corrige o que eu disse horas antes.** Registrei que o extrato em aberto
"não fecha" porque o leitor não achou os subtotais impressos por cartão. O
documento fecha; o que falhou foi a leitura de um campo. A diferença importa:
*"o documento está inconsistente"* e *"não consegui ler um campo dele"* levam a
ações opostas — a primeira manda pedir outro PDF, a segunda manda consertar o
leitor. **Recusar continuou certo** (sem subtotal não há contra o que conferir
bloco a bloco), mas o motivo que eu dei estava errado.

**O que continua sem resposta sobre o 8960:** que produto é, se tem anuidade, e
desde quando existe. Nenhuma fatura fechada dele chegou.

**Um teste ficou vermelho sem nada estar quebrado, pela sexta vez.** *"Cartão
virtual X e o físico Y têm fatura no mesmo mês"* exigia mês em comum de **todo**
cartão agrupado — e o 8960 não tem fatura importada nenhuma, porque o único
documento que o menciona foi recusado. Agora a asserção só vale para o cartão
que **tem** fatura própria, e um guarda global novo (*"existe par de cartões
cobrados juntos com fatura no mesmo mês"*) é quem impede o bloco de passar
vazio. **Verificado desagrupando o 3711: 2 testes falham.**

Suíte em **640 testes**, `conciliar.js` íntegro.

### O extrato de agosto apareceu, e o agendado que inventava cobertura (23/12)
A Juliane mandou um XLS do Itaú que parecia mais um — e era **o extrato de
agosto que faltava desde 31/08**: 59 linhas em agosto, onde a base tinha 12.
Período real **01/07 a 01/09**.

**Ele quase apagou quatro meses.** `janelaDe` monta a janela do arquivo pela
última data que ele contém — e este traz quatro Pix **agendados** para 25/12,
28/12 e 05/01. Com isso ele reivindicava cobertura até janeiro, e a mesclagem
por janela (corrigida horas antes) teria trocado set a dez inteiros pelas **4
linhas** que ele tem nesses meses.

**Agendamento não é cobertura:** o arquivo não enxerga aquele dia, só sabe que
existe uma ordem. É a mesma regra que `extratoCobreAte()` já aplica desde 09/09,
agora na mesma pergunta num segundo lugar. O corte é a **data de emissão do
próprio arquivo**, não `hoje()` — assim a janela de um extrato não muda conforme
o tempo passa e os agendados viram passado.

**E os agendados vinham triplicados.** A poda de sobreposição tira o que cai
*dentro* da janela de um arquivo mais novo, e agendado fica *fora* de toda
janela por definição — então cada arquivo que os lista trazia a sua cópia, e a
gravada antes era preservada por estar fora da janela. Dedup nas duas frentes,
com a contagem sendo o **máximo que um único arquivo reporta**, nunca a soma: se
um extrato lista dois Pix iguais no mesmo dia, os dois existem.

Agosto foi de 12 para **40 lançamentos** — e, ao contrário do que escrevi na
hora, **não falta dia nenhum**. Eu disse "faltam os dias 1 a 21" sem conferir: o
arquivo cobre 01/07 a 01/09 e traz agosto inteiro (03, 04, 05, 07, 10, 11, 13,
14, 17, 18, 19, 20, 21, 24, 25, 26, 27, 28 e 31 — o dia 1º caiu num sábado).
São **19 dias com movimento, mais que os vizinhos** (jun 17, jul 16, set 17), e
o saldo do dia fecha nos 36 intervalos, que é a prova de que nenhuma linha ficou
de fora entre dois saldos impressos. Escola da Valentina e do Luca não aparecem
em agosto porque ela de fato não pagou — as duas saíram em 23/09, cada Pix
batendo ao centavo com o seu boleto do carnê.

A Juliane cobrou isso no dia seguinte (*"eu já mandei o extrato com os dias de
agosto, você não viu?"*). Tinha mandado, e estava importado desde o commit
anterior. **Antes de repetir uma pendência numa mensagem, medir de novo** — a
nota tinha sido escrita antes da reimportação e ficou valendo sozinha.

**E o arquivo que trouxe agosto nunca tinha sido versionado.** Ele foi importado
e ficou só na pasta de uploads da sessão, que não sobrevive. Guardado agora em
`extratos/itau_extrato_20261223_1735.xls`, junto com o das 12:33.

**Defeito real achado ao conferir isto: a cobertura gravada reivindicava 13 dias
que nenhum arquivo enxerga.** `cobertura.extrato_itau` estava em
`2026-07-01 a 2027-01-05`, e 05/01 é a data de um **Pix agendado** — exatamente
o que a regra "agendamento não é cobertura" existe para recusar. A correção de
`janelaDe` tinha entrado *depois* da primeira gravação da cobertura, e **cobertura
acumula e nunca encolhe**: o valor errado ficou gravado para sempre, sem nenhuma
importação futura o desfazer.

Isso não causou acusação falsa hoje (mês que ainda não terminou não é julgado),
mas causaria em 1º de janeiro: a tela diria que dezembro está coberto até 05/01 e
**não cobraria os dias 24 a 31**. Corrigido recomputando o campo — limpei e
reimportei os dois arquivos, e a cobertura passou a `2026-07-01 a 2026-12-23`.
Conferido que o dado não mudou: 2892 lançamentos antes e depois, 563 linhas de
extrato, R$ 400.588,05 de despesa, e **nenhuma linha só de um lado** na
comparação chave a chave.

**A lição é sobre o tipo do campo, não sobre este valor:** campo que acumula
conhecimento não se corrige sozinho quando a regra que o alimenta muda. Toda vez
que uma regra de leitura for corrigida, **conferir o que ela já gravou** — o
histórico não é recalculado por uma correção no código.

### "O ciclo em aberto tem de contar" (23/12)
Ela corrigiu uma decisão minha: *"o extrato em aberto deve ser considerado, pois
é referente a próxima fatura que vencerá, o que já está sendo gasto na fatura"*.
Está certa, e a dashboard já tratava assim o Itaú — `situacao: 'aberta'` existe e
os ciclos abertos do 0442 e do 4846 estão na base. O Bradesco ficava de fora só
porque o leitor recusava o documento.

**Três coisas precisaram mudar, e duas delas eram erro meu:**

1. **O leitor recusava por não achar um campo, e eu disse que o documento não
   fechava.** Ele fecha. Quando **nenhum** bloco imprime subtotal, o documento
   ainda se prova: `soma dos saldos anteriores + soma de todos os itens` tem de
   dar o total declarado — 3.367,94 + 957,32 + 30,38 + 296,88 = **4.652,52**, ao
   centavo. Aí o subtotal de cada bloco é derivado, e o que se deriva é conferido
   contra um número que o documento **imprime**. É a mesma disciplina do saldo
   anterior deduzido: derivar só vale se com o valor derivado o documento fechar.
2. **O ciclo não se deduz do calendário.** A regra era "o que vence no próximo
   dia 15 depois da data do extrato", e ela supõe que a fatura fecha no dia do
   vencimento. O Bradesco fecha antes: o extrato de 23/12 convive com a fatura de
   28/12 **já fechada**. Quem responde é a última fatura fechada já lida — o
   ciclo aberto é o **depois** dela. O documento confirma sozinho: o saldo
   anterior do extrato é 3.367,94, o total do documento de dezembro.
3. **O dia do vencimento saiu do código.** Estava fixo em 15 e o Bradesco mudou
   para 28; agora é lido da última fatura fechada.

Entrou **Jan/27 do Bradesco: R$ 4.652,52** (3987 R$ 4.325,26 · 8960 R$ 296,88 ·
3711 R$ 30,38), vencendo 28/01. Desse total, R$ 3.367,94 é dezembro rolando — só
**R$ 1.284,58 é gasto novo**.

**E isso expôs uma confusão entre duas perguntas.** O alerta do celular
descartava da lista de vencimentos a fatura cujo saldo já rolou — e sumia com
uma cobrança real de R$ 3.367,94 a cinco dias do vencimento. *Quanto se deve* e
*o que vence* são perguntas diferentes: o desconto do saldo rolado existe para o
**total** não contar a mesma dívida duas vezes, e é isso que o bloco de
"pagamento parado" faz. A lista de vencimentos mostra o que vence.

**No Bradesco o desconto nem seria prova de nada:** o `saldo_anterior` da fatura
seguinte é o **total** da anterior, paga ou não — Nov/26 foi quitada por débito
automático e aparece inteira no saldo de Dez/26.

**Três testes tiveram de aprender coisas novas**, todos por a dashboard ter
crescido, nenhum por defeito: o grupo de cobrança pode ter **mais de dois**
números (o 8960 entrou), e a suíte fixa o ano, então mês de outro ano não pode
ser cobrado da tela — que não o renderiza por desenho.

Suíte em **641 testes**, `conciliar.js` íntegro.

### O Amazon fechou o ano, e o ciclo em aberto passou a ser por cartão (23/12)
A Juliane mandou as cinco faturas fechadas do **0013 (Amazon)**, de ago a dez, e
o extrato em aberto dele. **As cinco conferem**, e com elas a última pendência
de fatura do ano fechou:

| 0013 | Ago | Set | Out | Nov | Dez |
|---|---|---|---|---|---|
| total | 73,27 | 124,68 | 193,08 | **337,34** | **236,86** |

Os R$ 337,34 de novembro confirmam o boleto de 23/11 que este arquivo já usava
como prova de que a fatura existia. **Todas pagas** — o Amazon é o único cartão
em dia.

**E o lote expôs que a correção de uma hora antes era global demais.**

1. **O ciclo em aberto era deduzido da última fatura fechada de QUALQUER
   cartão.** Funcionou enquanto só havia um documento Bradesco; com dois, o
   Amazon (que vence dia **15**) herdaria o vencimento do Visa (que passou para
   o dia **28**). Agora é **por cartão**.
2. **Cartão sem fatura fechada própria segue o cartão com que é COBRADO.** O
   8960 nunca teve fatura fechada, então não havia o que consultar e ele ficava
   num ciclo errado; `agrupa_cobranca_com` responde — é o mesmo documento, com o
   mesmo vencimento.
3. **O extrato em aberto do Amazon não fechava por falta do saldo anterior**, e
   o mecanismo que o deduz exigia um subtotal que este documento não imprime —
   um dependia do outro. Com um cartão só no documento, o saldo anterior é o que
   falta para a soma dar o total declarado: 75,99 − (−160,87) = **236,86**. E
   isso sozinho seria número inventado, então **só é aceito porque bate com a
   última fatura fechada do cartão** — duas fontes independentes dizendo o
   mesmo.

**Um teste falhou sem nada estar quebrado, pela sétima vez.** *"Cartão lista as
compras parceladas não canceladas"* contava 124 e a tela mostrava 123: o Amazon
parcelou uma compra em 4 com a **primeira parcela em Jan/27**, e a suíte fixa o
ano em 2026. A tela não mostra outro ano por desenho. O teste passou a contar só
as compras com alguma parcela no ano fixado.

**Em aberto no cartão, hoje: R$ 72.132,15** — 3794 R$ 29.495,77 · 4846
R$ 27.206,16 · 0442 R$ 10.671,33 · 3987 R$ 4.325,26 · 8960 R$ 296,88 · 0013
R$ 75,99 · 3711 R$ 60,76. São **65 faturas** gravadas e **2.892 lançamentos**.

Suíte em **655 testes**, `conciliar.js` íntegro.

### As 3 armadilhas da auditoria, consertadas antes de dispararem (24/12)
A auditoria de 23/12 (cinco recortes em paralelo, só leitura, relatório em
`financeiro/AUDITORIA-2026-12-23.md`) achou 14 defeitos, 7 lacunas de arquivo e
**6 armadilhas armadas** — defeito que ainda não tinha causado estrago. A Juliane
escolheu começar pelas três com consequência marcada.

#### 1. O alerta do celular ia acusá-la de não pagar o Bradesco, a partir de 29/12
Rodando `contas-a-vencer.js --hoje 2026-12-29 --dias 3` — que é exatamente como a
rotina diária das 7h roda — o bloco **"JÁ VENCEU e não apareceu no extrato"**
listava a fatura do Visa Bradesco de **R$ 3.367,94**.

**A frase era falsa duas vezes.** Essa fatura sai por **débito automático**
(decisão dela, 23/09) e o pagamento **nunca** aparece no extrato do Itaú, porque
sai da conta Bradesco. Exigir que apareça lá é a acusação sem prova que esta
dashboard inteira existe para não fazer.

**A tela nunca fez isso**, e é dela que vem o desenho certo:
`julgavelPeloExtrato` (`public/index.html`) só julga contra o extrato o que é
**previsto**; fatura e lançamento real ganham o selo neutro *"venceu há N dias"*.
O alerta jogava tudo que vencia num balde só. **Décima primeira vez** que a mesma
regra vive num lugar e falta no outro.

O bloco virou três, porque são três afirmações de força diferente:

| Bloco | O que afirma | Quem entra |
|---|---|---|
| **JÁ VENCEU** | a data passou, e só | fatura e lançamento real |
| **JÁ VENCEU e não apareceu no extrato** | o extrato alcança a data e não traz o pagamento | previsão julgável |
| **JÁ VENCEU e não dá para conferir** | o extrato não alcança a data | previsão fora do alcance |

**O terceiro bloco é a metade que faltava, e ela era pior que a acusação.**
Previsão vencida que o extrato não alcança não caía em bucket nenhum e **sumia do
alerta** — enquanto a tela a mostra com o selo "não dá para conferir" e a nota
dizendo até onde o extrato enxerga. Em 15/01/2027 isso eram **R$ 3.807,84**
desaparecendo em silêncio: o consignado em conta, o condomínio, as duas escolas, a
vaga de carro. Sumir leva junto a cobrança.

#### 2. O `configuracoes.json` podia ser apagado pela tela, como o `financeiro.json` foi
`POST /api/configuracoes` **não tinha o guarda** criado horas antes para o
`financeiro.json`, e `writeConfiguracoes` era um `writeFileSync` direto — **não
atômico**. Nenhuma das duas proteções tinha chegado lá.

E esse arquivo deixou de ser inofensivo faz tempo: guarda os **7 cartões** (com o
`pagamento_suspenso` do Black e do Azul), as **4 `recorrentes_encerradas`**, os
`compromissos_inadiaveis` e as contas cadastradas. Esvaziado pelo mesmo acidente
— aba aberta durante o reinício do PM2, mais um clique em Configurações — o
Painel passaria a cobrar **~R$ 56 mil** como "sai da conta" e as quatro contas
encerradas voltariam a ser projetadas.

- `perdasDaGravacao(novo, atual, colecoes)` ganhou o terceiro parâmetro, e
  `COLECOES_DA_CONFIGURACAO` lista as dez coleções do arquivo. Mesma regra, não
  um limiar novo: **o que está cheio no disco não pode chegar vazio.**
- `writeConfiguracoes` virou atômica (escreve ao lado e renomeia).
- **`salvarConfiguracoes()` passou a DIZER quando é recusada.** Ela engolia o
  erro no console — a aba continuava parecendo que tinha salvado, que é
  exatamente como o outro arquivo foi apagado. Agora lê o corpo da resposta e
  mostra o aviso que fica até ser clicado, como `salvarDadosAutomatico()`.

#### 3. O próximo extrato da conta PJ apagaria setembro inteiro
`importar-extrato-nubank-pj.js` era **o último importador que mesclava por mês**,
o defeito que apagou 25 dias de agosto no Itaú (23/12) e que o do Bradesco já
tinha corrigido em 22/09. **Nona vez** que essa mesma regra faltou num importador.

O extrato atual cobre **24/07 a 21/09** — começa e termina no meio do mês. O
próximo arquivo (que começa em 22/09 ou depois) teria apagado **Set/26 inteiro**
desta conta: a receita da Maree de R$ 11.576,46, o DAS-Simples, a contabilidade e
o aporte, nenhum deles conhecido por ele.

O período vem do que o **próprio documento declara** (`"24 DE JULHO DE 2026 a 21
DE SETEMBRO DE 2026"`, convertido por `isoDoPeriodo`), e sem ele o importador
**aborta** em vez de cair no mês — porque não saber qual é a janela não autoriza
trocar o mês inteiro.

#### Os testes, e o que o primeiro deles errou
12 testes novos. **Verificados quebrando o código de propósito, um de cada vez:**
sem a separação do alerta, 3 falham; sem o guarda da configuração, 3 falham **e o
arquivo é de fato esvaziado**; sem a mesclagem por janela, 3 falham.

**O teste de origem do defeito nasceu fraco e isso só apareceu na verificação.**
A primeira versão casava a **grafia exata** da versão antiga
(`meses\w*\.has(t.mes_vencimento)`) — e a minha própria reescrita do defeito,
com um `new Set(...)` inline, passou por baixo dele. Teste que procura o texto do
erro antigo só pega o erro antigo.

Refeito como afirmação **positiva**, que não depende de grafia nenhuma: **o
predicado que decide o que a mesclagem substitui tem de olhar a DATA do
lançamento.** As quatro cópias têm formas diferentes (`origem !==` com `||`,
`origem ===` com `&&`, em uma ou duas linhas), então a busca atravessa linha — e
exclui o filtro por `holerite_elektro` do importador do Itaú, que não tem nada a
ver com mesclagem e fazia o teste acusar falso. Verificado de novo com a segunda
grafia: aí ele pega.

Mais o par de sempre: **tem de existir fatura vencida na data testada** (senão o
bloco "JÁ VENCEU" passaria vazio) e **coleção cheia na configuração** (senão o
guarda não teria o que proteger).

Suíte em **668 testes**, `conciliar.js` íntegro. Nenhum arquivo de dado foi
alterado por esta rodada.

**As outras três armadilhas continuam em aberto**, e estão no relatório: estorno
virando receita em três dos cinco importadores, reimportar os dois arquivos do
Bradesco juntos duplicando R$ 278,00, e a lista fixa de anos nos importadores
contra os anos que a tela deriva do dado.

### Os erros de dinheiro da auditoria, e a correção minha que estava errada (24/12)
Depois das três armadilhas, a Juliane mandou seguir para os erros de dinheiro na
tela. Esta rodada fechou cinco, e o bloco mais útil deste registro é o terceiro:
**uma das correções estava errada e só não foi enviada porque eu conferi antes.**

#### 1. R$ 4.991,94 de reembolso de viagem abatendo despesa de jan a jun
A decisão de 30/08 está escrita na própria `nota_classificacao` de 15
lançamentos: o Airbnb de dez/25 foi da família estendida, e os Pix de Fabio,
Rogério e Miriam são o reembolso da parte de cada família — `transferencia` /
`reembolso_viagem_familia`, nem receita nem despesa.

**Só 4 lançamentos receberam o tratamento.** Os outros ficaram como `estorno`,
que **é consumo**: o valor negativo **abatia** o gasto. Efeito, por mês:

| | Jan | Fev | Mar | Abr | Mai | Jun |
|---|---|---|---|---|---|---|
| a mais, agora | 562,00 | 1.039,78 | 1.078,40 | 548,40 | 264,40 | 743,40 |

E a categoria `viagem` de 2026 passou de **R$ 4.178,39 para R$ 8.414,77** — antes
mostrava menos da metade do gasto real.

Junto foi a `DEV PIX FABIO GOMES01/05` (R$ 377,78), que este arquivo já mandava
corrigir em 30/08 (*"as 2 DEV PIX Fabio Gomes … mesma correção"*) e onde só a de
R$ 264,40 tinha sido feita.

**O `SISPAG PIX M. M. G. BARBOSA` (R$ 407,63) NÃO foi junto.** Tem o mesmo padrão
— entrada, mesmo dia dos dois Fabio de 04/05, mesma classificação manual — mas
não tem a nota de 30/08 e nenhuma regra conhece esse nome. Parece um quarto
parente reembolsando, e "parece" não basta. Ficou como
`transferencia`/`nao_classificado`: **não infla o rendimento tributável e não
abate despesa**, que é o que "não sei" custa em cada direção. Pergunta aberta.

**As regras já existiam e estão certas** (`PIX (TRANSF|QRS) (ROGERIO|MIRIAM|FABIO
G)` com `entrada: true`). O que furou foi a classificação manual de meses cujos
arquivos não existem mais para reler, e `--reclassificar` só toca
`nao_classificado`.

#### 2. O importador do Nubank PJ era o único fora da convenção de sinal
O comentário dizia que *"o resto da base usa negativo para entrada"* — e isso
**nunca foi verdade**. No extrato do Itaú e no do Bradesco o `valor` é positivo e
o sentido vive em `tipo`; **só `estorno` é negativo**, que é o que faz a devolução
abater o gasto. Os 3 aportes na empresa estavam gravados como −R$ 1.450,00
enquanto a outra ponta, no Itaú, é +R$ 1.450,00.

#### 3. A correção do "em aberto" do Bradesco que eu fiz errado, e como percebi
A auditoria registrou que a fatura do Visa que vence **28/12** (R$ 3.337,56, não
paga) **não aparece no "em aberto no cartão" de 2026** — o alerta mostra, a aba
cala. Comecei consertando pelo lado errado: marquei os quatro cartões Bradesco
com uma flag dizendo que ali o `saldo anterior` é o total da anterior, e fiz
`emAbertoQueNaoRolou` não descontar nada nesses cartões.

**Conferindo antes de enviar, o dado desmentiu a correção.** O `saldo_anterior`
do 3987 de Jan/27 é **R$ 3.367,94**, que é exatamente 3.337,56 + 30,38 — ou seja,
**a dívida de dezembro está dentro da fatura de janeiro**. Contar as duas é
contar a mesma dívida duas vezes. O comportamento original estava **certo para o
total**: cada saldo rolado aparece uma vez, no ano da fatura que hoje o carrega.

O que a auditoria confundiu foi *quanto se deve* com *o que vence* — a mesma
distinção que este arquivo fez em 23/12 e que eu tinha citado de volta para ela
horas antes. A fatura não some: ela aparece na lista de vencimentos e no alerta.

**Mas havia um erro de verdade do lado, e é o do 23/09 de novo: quem carrega o
saldo é o DOCUMENTO, não o número do cartão.** O Bradesco cobra 3987, 3711 e 8960
na mesma fatura e imprime o saldo anterior do grupo dentro do bloco de um deles.
Olhando pelo número, o 3711 de Dez/26 (R$ 30,38) tinha o "seguinte" dele com
saldo anterior **zero** e não era descontado — aparecendo nos **dois** anos.
**Décima segunda vez** que essa mesma lição aparece.

- O "seguinte" passou a ser do **grupo de cobrança** (`agrupa_cobranca_com`).
- **O desconto é proporcional à parte desta fatura no aberto do grupo naquele
  mês.** Dar a cada uma o `min(aberto, carregado)` cheio descontaria mais do que
  a seguinte de fato carregou quando ela traz menos — e esconder dívida é
  exatamente o que esta função existe para impedir.
- Corrigido nas **quatro** cópias: a tela, o alerta e **duas** dentro da suíte.

Efeito: em aberto de 2026 de R$ 27.133,43 para **R$ 27.103,05**, 2027 inalterado
em R$ 44.998,72, total **R$ 72.101,77** — os R$ 30,38 contados uma vez só.

#### 4. Três saldos de dívida que tinham congelado
| | Estava | Agora | Por quê |
|---|---|---|---|
| **Cenira** | 21.314,76 | **18.730,76** | o cadastro declarava a fórmula com 3 parcelas pagas; o extrato mostra **7** (jun a dez) |
| **Parcelamento 0442** | 1.632,52 | **0,00** | as 4 parcelas já foram cobradas dentro das faturas — a mesma dupla contagem que zerou o `refin_fatura_4846_jun26` em 22/09 |
| **Escola Valentina ago/26** | 1.408,92 | **1.450,78** | o valor estava na conta de 24/09 (45 dias) e são **136**; cresce R$ 0,46/dia |

Os três ganharam `montante_fonte` e `montante_em`, a disciplina de procedência
que veio do `total_fonte` do 3711. O contrato do 0442 **continua na lista** com
montante 0: o histórico não some.

Dívida cadastrada: R$ 144.480,46 → **R$ 140.305,80**.

#### 5. R$ 268,90 deduzindo indevidamente na declaração
- **`RD SAUDE ONLINE`** é a holding da Raia Drogasil — farmácia, e existe exceção
  no IRPF exatamente para isso. A string não estava na lista, e o mesmo
  comerciante **deduzia num cartão e não deduzia no outro**.
- **`Santana E Amaral Papel`** deduzia como instrução porque a regra e a exceção
  usam "papelaria" inteiro e o cartão corta em "Papel". `papel(?!aria)` cobre a
  truncagem sem duplicar o que já casava.

#### Os testes
6 testes novos, **verificados quebrando o código e o dado de propósito**:

- **Todo estorno de extrato devolve uma despesa que existe.** É a forma genérica
  do erro nº 1: `estorno` abate gasto, e isso só está certo quando o gasto
  existe. Dinheiro que entra sem ter saído antes não é devolução. Hoje restam 2
  estornos de extrato e o único legítimo (`EST SANASA`) tem o par.
- **Nenhuma linha de extrato tem valor negativo fora de estorno** (o nº 2).
- **Nenhum saldo dado como "não rolou" está dentro do documento seguinte** — o
  espelho do teste que já existia, e o que pega a dupla contagem do nº 3. Sem
  ele, a tela e o recálculo erram **juntos** e concordam.
- Mais os guardas de sempre, e a asserção por fatura passou a olhar o
  **documento** seguinte em vez da fatura do mesmo número.

Suíte em **673 testes**, `conciliar.js` íntegro.

**A lição que vale guardar desta rodada:** relatório de auditoria é evidência,
não veredicto. Dos 14 erros apontados, um estava errado — e ele parecia dos mais
claros. Conferir o dado antes de corrigir custou dez minutos e evitou enviar uma
dupla contagem de R$ 3.367,94 em nome de consertar um buraco que não existia.

### O pró-labore que ela não recebe, e o isento que sumia da tela (24/12)
A Juliane respondeu as duas perguntas que estavam abertas: *"o dinheiro da
benetti up tem sido usado para cobrir as contas da casa, da mesma forma os
valores recebidos pelo hugo"* e, sobre o Pix de R$ 407,63, *"sim, ela é amiga
que estava na viagem"*.

**A primeira confirma o que o topo deste arquivo já afirmava e o dado
contradizia o ano inteiro.** `Pró-labore (Juliane não recebe)` está escrito
aqui desde agosto, e mesmo assim 9 lançamentos entravam como
`receita`/`pro_labore` — **R$ 38.870,77**. Mais os 20 do Hugo como
`receita`/`contribuicao_casa`, **R$ 17.050,00**. Os dois inflavam a base do
IRPF em **R$ 55.920,77**, ~**R$ 15.378** de imposto na faixa de 27,5%.

| | antes | agora |
|---|---|---|
| Rendimento tributável | R$ 130.825,62 | **R$ 74.904,85** |
| Falta pagar | R$ 15.924,86 | **R$ 903,21** |

**As duas continuam `receita`, e essa é a parte que eu errei primeiro.** Comecei
marcando o dinheiro do Hugo como `transferencia` — tira da base do IRPF, que era
o objetivo. Só que `receitas()` filtra `natureza === 'receita'`: o valor sumiria
junto do **"Receitas do mês" do Painel**, até **R$ 3.200 num mês** (Nov/26),
R$ 17.050,00 no ano. Esse dinheiro entra na conta e paga conta de verdade.
Esconder dinheiro que chegou é o espelho de prometer dinheiro que não vem, e o
Painel é justamente a tela que ela usa para se programar. Medi mês a mês antes
de deixar assim, e troquei.

**"Quanto entrou" e "quanto a Receita tributa" são duas perguntas** — a mesma
distinção que este arquivo já fez entre *quem entra no total* e *o que prova que
a conta foi paga*. A resposta de uma não pode apagar a outra. As duas categorias
entraram em `CATEGORIAS_RECEITA_NAO_TRIBUTAVEL`, ao lado de `restituicao_irpf` e
`venda_usados`.

**E aí apareceu o defeito que estava lá desde que a lista foi criada:
`apurarIrpf()` fazia `return` e o valor sumia da aba inteira.** Com duas
categorias pequenas isso passava; com R$ 38.870,77 vira o maior número da tela
desaparecendo em silêncio. **A declaração tem campo próprio para rendimento
isento**, e qual campo recebe a retirada da empresa — lucro distribuído (isento)
ou pró-labore (tributável) — **é decisão do contador, que só pode decidir se vir
o número**. Bloco novo, "Rendimento isento e não tributável", **R$ 60.425,56**,
com cada categoria pelo nome, clicável, e dizendo quanto a retirada custaria de
imposto se o contador a classificar como pró-labore (R$ 10.689,46).

**O que a dashboard não decide, e está dito na tela:** ela registra o fato que a
Juliane afirmou (o dinheiro cobre conta da casa, não é pró-labore). A
classificação fiscal da saída de uma PJ para a sócia não vem do que o dinheiro
pagou — vem do contador.

**A amiga da viagem** (`SISPAG PIX M. M. G. BARBOSA`, 04/05, R$ 407,63) virou
`reembolso_viagem_familia`, o quarto da mesma viagem do Airbnb de dez/25. Regra
nova no importador, **travada na entrada**: dinheiro saindo para a mesma pessoa
seria outra coisa.

#### O aviso da mesclagem gritava no caso certo
As três regras novas valem pouco se a próxima importação não as usar, então
rodei o importador em simulação. Ele acusou os 30 lançamentos como *"classificados
à mão, sem regra"* — e **isso era falso**: as regras reproduzem a classificação.
O filtro era `classificado_por !== 'regra_extrato'`, e eu tinha marcado os 30
como decisão dela.

**"Classificado à mão" e "vai se perder" não são a mesma coisa.** Quando a
decisão vira regra — que é exatamente o que este mesmo aviso recomenda —, nada se
perde. Aviso que grita no caso bom ensina a ignorar o aviso inteiro, a mesma
razão pela qual o bloco de pendências do topo só aparece quando há o que fazer.

**E separar os dois revelou um terceiro caso, que é o perigoso:** uma regra que
casa e **discorda** do que está gravado. Aí a importação não perde a decisão —
troca por outra, **em silêncio**. Ganhou bloco próprio (⛔), com `gravado X →
regra Y` linha a linha. **Verificado revertendo a regra do Hugo para `receita`:
ele acusa os 11 lançamentos da janela, um a um.** No estado certo a saída é
`✔ 14 classificações feitas à mão já viraram regra`.

3 testes novos, **verificados fazendo `apurarIrpf` voltar a descartar em
silêncio** (2 falham): existe receita isenta para o bloco ter o que provar, toda
categoria isenta aparece **pelo nome** na tela em vez de sumir, e o total do
bloco bate com o dado.

Suíte em **676 testes**, `conciliar.js` íntegro.

**Continua em aberto, e nenhuma decidida por dedução:** o auxílio-creche
(R$ 6.517,80) e R$ 3.150,50 de receita `nao_classificado` seguem na base
tributável — são os dois itens que faltam para o saldo virar restituição.

### "Quitada por parcelamento" não quer dizer paga, e a guarda vigiava o vazio (24/12)
Seguindo os erros de dinheiro da auditoria, o item nº 5 dizia que a reimportação
de 23/12 apagou o `financiado_em_parcelas` das faturas e que **os dois testes de
regressão criados em 09/09 para impedir esse dinheiro de sumir passavam vazios
desde então** — a guarda existia e não vigiava nada.

**A auditoria estava certa no sintoma e errada na causa.** O campo não foi
apagado por acidente: o importador **nunca soube preenchê-lo**. Ele tinha um
ramo que se abstinha por inteiro quando a fatura seguinte declara
`Pagamento Parcelamento Fatura`, mantendo `pago = total`. A abstenção protege de
uma dupla contagem real (baixar o `pago` abriria no cartão um buraco do tamanho
da dívida que já está sendo cobrada em parcelas) — **mas paga por isso afirmando
que saiu da conta um dinheiro que não saiu**: R$ 1.382,94 no 0442 de Set/26,
onde saíram R$ 131,38 de entrada.

**Não ficar em aberto e ter sido pago são coisas diferentes, e o campo para a
segunda já existia.** A identidade de 09/09 é `em_aberto = total − pago −
financiado`. Registrando o rateio, `em_aberto` continua zero — a dupla contagem
segue impedida — e os dois números passam a dizer a verdade. A própria mensagem
daquele ramo já afirmava isso ("o saldo que rolou virou parcela"); o que faltava
era gravar.

#### A correção rodava cedo demais para alcançar o que já estava gravado
Ela operava sobre as faturas **recém-lidas**, antes da mesclagem — então só
alcançava mês cujo arquivo veio na importação, e `faturas-itau/` não tem todos.
Quatro faturas gravadas declaravam pago maior do que a cadeia prova, e **nenhuma
importação futura as alcançaria**. Passou a rodar sobre o conjunto depois da
mesclagem. É a mesma lição do `--reclassificar` no extrato.

| Fatura | pago dizia | a seguinte prova | o que é |
|---|---|---|---|
| 4846 Jun/26 | R$ 5.801,78 | **R$ 551,17** | entrada do refinanciamento de 26/06 |
| 0442 Set/26 | R$ 1.382,94 | **R$ 131,38** | entrada do parcelamento de 09/09 |
| 3794 Jul/26 | R$ 13.373,35 | **R$ 8.155,89** | R$ 5.217,46 rolaram |
| 4846 Mar/26 | R$ 9.039,35 | **R$ 8.994,35** | R$ 45,00 rolaram |
| 4846 Abr/26 | R$ 7.140,33 | **R$ 7.050,93** | R$ 89,40 rolaram |

As duas entradas batem **ao centavo com os comprovantes** já documentados aqui
(21/09 e 09/09) — são fontes independentes concordando.

**E a regra teve de ser travada no Itaú.** Rodando depois da mesclagem ela passou
a ver o Bradesco, onde `saldo_anterior` é o **total** da fatura anterior, paga ou
não: deu 17 "divergências" falsas de saída e, no dia em que uma passasse pela
conferência, corromperia o pagamento de uma fatura correta. Quais cartões são do
Itaú sai da **origem dos lançamentos**, não de "Itau" aparecer no nome do cartão
— cartão novo com outro rótulo ficaria de fora em silêncio.

**O caso ambíguo não foi decidido.** No 3794 de Ago/26 a seguinte sugere MAIS
pago do que o rótulo, e o crédito do parcelamento de 01/07 (R$ 11.417,46) não
bate com os R$ 5.217,46 que rolaram. A guarda de "só corrige para baixo" se
absteve, que é o comportamento certo: **qualquer das duas leituras erradas
esconde dívida ou conta duas vezes.** Só o arquivo resolve.

#### Bug real que a reimportação expôs: o importador do Itaú mexia no Bradesco
`vincularParcelas()` reescreve `id_compra` e rodava sobre **todos** os
lançamentos — 65 do Bradesco e 12 do extrato, fontes com importador próprio.
Numa reimportação isso **partiu em duas** a compra em 4× do cartão Amazon de
Jan/27: a parcela 3/4 vem com a descrição cortada (`AMAZON BR *Amazon BR Sa`) e
caiu num `id_compra` diferente do das parcelas 1/4 e 2/4.

**Quem achou foi o teste de 21/09**, escrito exatamente para esse defeito. Ele
ficou vermelho logo depois do primeiro `--aplicar`, e a comparação contra a cópia
de antes mostrou os 7 lançamentos com `id_compra` trocado. Restrito a
`origem === 'cartao_credito_itau'`: zero lançamentos de outra fonte tocados.

#### A guarda dormente acordou, e a primeira asserção dela estava errada
Com o campo preenchido, o teste de 09/09 passou a exigir contrato em Dívidas com
`montante > financiado` — e falhou: o contrato do 0442 foi **encerrado com
montante 0 em 24/12**, de propósito, porque as 4 parcelas já foram cobradas
dentro das faturas e manter saldo contaria a mesma dívida duas vezes.

O que o teste protege é que **o dinheiro não sumiu da tela**, e há dois jeitos
legítimos de ele estar lá: saldo vivo no contrato, **ou** as parcelas visíveis
como lançamento. As 4 do 0442 estão, somando R$ 1.632,52 — mais que o financiado,
porque crédito custa juro, que é o que a asserção original queria dizer.

**Teste novo, na forma genérica, e é ele que faltava:** *nenhuma fatura do Itaú
declara pago maior do que a fatura seguinte prova*. As duas guardas do
`financiado_em_parcelas` ficam **vazias** quando o campo não é preenchido —
passam sem provar nada —, então sozinhas nunca pegariam um `pago` inflado.
**Verificado devolvendo o dado de antes: ele falha e nomeia as cinco faturas, uma
a uma.** Mais o par de sempre, de que existe fatura com seguinte para conferir.

#### O que mudou no número, e o que não mudou
- **"Pago em 2026": R$ 235.181,80 → R$ 199.126,60.** A queda é maior que os
  R$ 11.854,03 corrigidos porque três faturas deixaram de ser "quitadas" e saem
  inteiras desse KPI, aparecendo na coluna de em aberto.
- **"Em aberto no cartão" não mudou: R$ 27.133,43.** Os três saldos rolaram para
  a fatura seguinte e continuam descontados. **A dívida não cresceu** — o que
  ficou honesto foi o histórico de quanto ela pagou em cada mês.

Suíte em **688 testes**, `conciliar.js` íntegro.

**Dos erros de dinheiro da auditoria, continuam em aberto:** os 69 lançamentos de
cartão que o importador do Bradesco não classifica por não ler
`regras-classificacao.json` (R$ 2.770,81), o saldo dos 4 consignados parado em
28/08 (~R$ 4.787), as parcelas de consignado de folha de out a dez (R$ 4.690,86,
que dependem dos holerites), a parcela futura do Bradesco invisível por
`parcela_numero: null` (R$ 929,55) e a conta avulsa dentro do KPI "Parcelas por
mês" (R$ 1.408,92), que é decisão dela.

### O importador do Bradesco não lia as regras, e corrigir isso quase quebrou 4 certas (24/12)
Erro de dinheiro nº 2 da auditoria: **69 lançamentos de cartão que não dependem
dela**. A causa é estrutural e já tem nome neste arquivo — o importador do
Bradesco tem **13 regras próprias** e não lê as **59** de
`regras-classificacao.json`, que é onde as decisões dela moram. **Décima terceira
vez que uma regra vive num lugar e falta no outro.**

Medindo antes de mexer: **39 lançamentos casavam com regra que já existe** —
Transurc, Tagelatto, Apple, papelaria, Carrefour, Rocha Auto Peças, Marcia de
Carla. Todas decisões dela, já documentadas aqui, que a dashboard simplesmente
não aplicava naquela fonte.

**A correção óbvia era deixar o arquivo mandar, e ela estava errada.** Conferindo
o que aconteceria com os **300 já classificados**, o arquivo discordava em
quatro — e um dos quatro é absurdo:

| Gravado hoje | O arquivo diria | |
|---|---|---|
| `alimentacao` (padaria ×3) | `alimentacao_fora` | decisão própria desta fonte, 23/09 |
| `alimentacao` (`VITORIA MAX SUPERMERCA`) | **`assinatura`** | coincidência de substring |

Um supermercado virando assinatura é exatamente o defeito que em 23/08 fez
`classificar.js` ser restrito ao cartão do Itaú (`"posto"` casando dentro de
`"Imposto de renda retido"`). **O remédio não é excluir a fonte inteira, é não
deixar a regra desfazer o que já foi decidido:** as regras próprias do importador
vêm primeiro, o arquivo entra como **fallback** para o que elas não cobrem.

**E o mesmo cuidado pegou um falso positivo entre os 39.** `PARQUE DOM PEDRO`
casava como `lazer` pelo padrão `parque` — e Parque Dom Pedro é um **shopping**,
não um parque. O padrão nunca tinha casado nada legítimo em lugar nenhum da base:
estreitado para `parque aquatico|parque de diversoes|parque tematico`, que é o
que a regra quer dizer. Os dois lançamentos continuam sem classificação, porque
**a dashboard não sabe o que ela comprou num shopping** — e isso é um resultado.

#### `--so-preencher`: separar preencher de corrigir
A regra nova vale para a próxima importação; o que já está gravado é alcançado
por `classificar.js aplicar`, que **sobrepõe** — foi assim que os 48
`educacao_profissional` foram corrigidos em 24/08, e é o comportamento certo
quando ela muda de ideia sobre uma regra.

Só que rodá-lo agora traria junto **duas sobreposições no Itaú** (Aichatapp →
`assinatura`, Cakto → `ferramentas`, R$ 764,56), que são decisão e não eram o
que eu tinha ido fazer. **Sobrepor é decisão; preencher o que ninguém
classificou não é** — misturar os dois obriga a escolher entre deixar R$ 2 mil
sem classificação e reescrever classificação que já estava certa.
`--so-preencher` faz só a segunda metade. As duas sobreposições continuam
disponíveis, e são dela.

**40 lançamentos classificados, R$ 1.918,12** — sem classificação de 319
(R$ 23.060,91) para **279 (R$ 21.142,79)**. A despesa total não mudou
(R$ 400.210,27 dos dois lados), que é a prova de que classificação move dinheiro
**entre** categorias e não para dentro nem para fora.

Entre os 40 estão os **3 `Mensalidade - Plano Do Cartão`** que este arquivo
listava como pendentes desde 23/12 (*"a regra existe; só alcança o mês que for
relido"*) — eram alcançáveis o tempo todo, por este caminho.

**Teste novo, e ele de propósito não cita fonte nenhuma:** *nenhum lançamento de
cartão fica sem classificação tendo regra que o cobre*. Vale para
`^cartao_credito_` — hoje Itaú e Bradesco, amanhã o que entrar. **Verificado
devolvendo o dado de antes: falha e nomeia os 40.** Mais o par de sempre, de que
existem lançamento de cartão e regra para conferir.

A classificação do Python foi conferida direto na função, sem reimportar PDF
(a armadilha de duplicar R$ 278,00 ao reimportar os dois arquivos do Bradesco
continua aberta): os 4 que deviam passar a casar casam, **padaria segue
`alimentacao`**, **`VITORIA MAX` não vira `assinatura`** e **Parque Dom Pedro
continua sem classificação**.

Suíte em **690 testes**, `conciliar.js` íntegro.

**Continuam em aberto, dos erros de dinheiro:** o saldo dos 4 consignados parado
em 28/08 (~R$ 4.787), as parcelas de consignado de folha de out a dez
(R$ 4.690,86, que dependem dos holerites), a parcela futura do Bradesco
invisível por `parcela_numero: null` (R$ 929,55) e a conta avulsa dentro do KPI
"Parcelas por mês" (R$ 1.408,92), que é decisão dela. Dos 279 sem classificação,
**71 são do cartão do Bradesco e 91 do extrato** — esses dependem de ela dizer o
que são.

### Pendências de dado que a dashboard não tem como resolver sozinha (31/08)
1. **Extrato Itaú fechado de agosto/26** — o arquivo importado vai só até 28/08
   e não traz o crédito do salário nem ~6 débitos que existem em todos os meses
   anteriores (DAS do MEI, aluguel de garagem, escola da Valentina, escola do
   Luca, faxina). Todo número de agosto está apoiado num extrato parcial. A
   projeção pela mediana cobre isso na tela, mas marcada como previsão.
2. **Extrato do Mercado Pago** — R$ 15.310 liberados em 21/08 sem rastro de
   onde entraram (no mesmo dia saíram R$ 19.270,31 pagando o cartão 3794, o que
   bate com o que ela já tinha confirmado: os empréstimos foram tomados em parte
   pra pagar fatura da empresa). As 3 parcelas estão **suspensas por decisão
   dela** (ver acima), então não precisam virar lançamento agora — mas quando o
   pagamento voltar, o extrato do Mercado Pago é o que permite lançá-las.
3. **Extrato Nubank PJ da Benetti UP** — paga as faturas do 0442 e do 3794.

### Painel com cards fixos em "não cadastrado" (29/08)
A Juliane reportou "a aba Painel não está funcionando corretamente", sem
mais detalhe — mandei um agente investigar a fundo (rodar a suíte, abrir a
página de verdade com Playwright, recomputar os números direto do JSON)
antes de mexer em qualquer coisa, já que "não está certo" sozinho não diz
o que está errado.

- **Achado real**: os cards "Receitas do mês" e "Parcelas de dívida" em
  `renderizarPainel()` eram **texto fixo** ("não cadastrado"), nunca
  calculados — sobraram de antes de existir a importação de holerite
  (23/08) e a aba Dívidas ser populada (28/08). `receitas()` e a soma de
  `divida_parcelada` do mês já existiam e tinham dado real (ex: Jan/26,
  R$14.670,66 de receita e R$2.036,57 de parcela), mas o Painel nunca
  consultava nenhum dos dois. Corrigido pra usar os valores de verdade,
  caindo em "não cadastrado" só quando o mês realmente não tem holerite
  ou parcela lançada (ex: Out/26, mês ainda sem folha importada).
- O bloco "Resultado do mês" dizia "ainda não dá para calcular sobra ou
  falta" de forma fixa — falso desde que a receita passou a existir.
  Agora mostra de verdade **Receita − Gasto = sobrou/faltou** quando há
  receita do mês, e só mantém o aviso antigo nos meses sem holerite.
- De quebra, o card "Fatura do cartão" tinha nome errado: o `liquido` que
  ele mostra vem de `todasTransacoes()`, que já soma consumo de **todas**
  as origens (cartão, extrato, folha), não só cartão. Renomeado pra
  "Gasto do mês".
- **Mês padrão corrigido pra mês vigente (29/08)**: a tela abria no mês
  mais recente disponível, que podia ser um mês futuro com fatura ainda
  em aberto e quase sem lançamento (ex: Out/26, 4 lançamentos, R$489,17)
  — gerava um "vs. média anterior" tipo "-94%" em verde, parecendo boa
  notícia quando era só fatura incompleta. A Juliane pediu explicitamente
  que a aba abra sempre no mês vigente (`mesVigente()`, calculado por
  `new Date()`, não pelo último mês que aparecer na lista) — só cai de
  volta pro comportamento antigo (última fatura real) se o mês vigente
  ainda não tiver nenhum lançamento.
- **"Parcelas de dívida" também caía em "não cadastrado" por engano**: a
  checagem original era `soma > 0`, mas agosto teve um crédito de
  R$11.417,46 (**não é seguro cancelado** — é o lado "crédito" da mesma
  fatura renegociada do cartão Azul/3794 já documentada em "Fatura
  renegociada" mais abaixo: `Cred Parc Fat Seguro` estorna o valor
  integral pra ele ser cobrado em 4x como `Parc Fatura Seg`; "Seguro" aqui
  é o nome do produto de parcelamento de fatura do Itaú, não uma apólice
  cancelada) que deixa a soma líquida do mês **negativa** mesmo com
  parcela de verdade lançada. Trocado pra checar a **quantidade** de
  lançamentos daquela natureza no mês, não o sinal da soma — assim o
  card mostra o valor negativo de verdade em vez de esconder atrás de
  "não cadastrado".
- **Os 2 empréstimos do Mercado Pago tomados em agosto (R$6.310 e
  R$9.000) nunca tinham virado lançamento de verdade** — desde que
  mapeei as dívidas (28/08), eu só tinha registrado o resumo do contrato
  em `dividas` (saldo, parcela, prazo), sem nunca criar a transação real
  da liberação do dinheiro em `fluxo_mensal.transacoes`. Isso deixava os
  dois **invisíveis** em Painel, Lançamentos e Para Onde Vai — só
  apareciam na tabela de Contratos de Dívidas & Patrimônio. A Juliane
  notou isso ao ver "Parcelas de dívida: não cadastrado" em agosto e
  esperar ver os empréstimos que tinha acabado de tomar. Adicionadas as
  2 transações reais (`natureza: emprestimo`, `categoria:
  emprestimo_tomado`, `origem: mercado_pago`, novo — primeira vez que
  essa origem aparece, já que não existe importador pra essa conta) —
  igual já tinha sido feito pro empréstimo da Cenira. Isso não muda
  "Parcelas de dívida" (que é sobre pagar parcela, não sobre tomar
  empréstimo novo — são naturezas diferentes de propósito), mas faz os
  dois aparecerem em Lançamentos e Para Onde Vai quando ela procurar.
  As parcelas de pagamento desses dois (a partir de setembro) ainda não
  existem como lançamento — só serão lançadas quando de fato saírem da
  conta.
- **Painel ganhou clique explosivo pra Lançamentos (29/08)**, igual já
  existia em Para Onde Vai, Dívidas, Fluxo de Caixa e IRPF: os 3 cards
  com dado real (Receitas do mês, Gasto do mês, Parcelas de dívida — "vs.
  média anterior" ficou de fora por ser uma comparação, não um filtro) e
  as linhas da tabela "Resultado do mês" (Receita do mês, Compras do
  período, Estornos e cancelamentos).
- O teste "Painel informa o que não está cadastrado" só checava se a
  string aparecia em algum lugar da aba, no mês que abrisse por padrão —
  quebrou quando o padrão passou a ser o mês vigente (que pode ter tudo
  cadastrado). Corrigido para navegar explicitamente até um mês sem
  holerite antes de checar, em vez de depender de qual mês é "hoje".

### Abas fora de sincronia entre si (29/08)
A Juliane pediu para um agente validar que todas as 7 abas "estão se
conversando" — os mesmos dados, vistos de ângulos diferentes, deveriam
sempre bater. Mandei um agente comparar número a número entre abas antes
de mexer em qualquer coisa; ele achou 3 divergências reais, todas
corrigidas e reverificadas com Playwright depois.

- **Painel e Fluxo de Caixa discordavam do "gasto do mês"** — o Painel
  soma `gastos + estornos` (estorno tem valor negativo, então abate o
  gasto), mas `dadosFluxoDeCaixa()` filtrava só `t.valor > 0`, jogando
  fora o abatimento do estorno. Mesma conta, resultado diferente: Jan/26
  divergia em R$8.321,19. Corrigido pra `despesaDoMes` somar todo
  `ehConsumo(t)` sem filtrar o sinal, igual ao Painel já fazia.
- **Dívidas & Patrimônio nunca respeitava o seletor Pessoal/Benetti
  UP/Tudo somado** — nem `contratosDeDivida()` nem a tabela de Contratos
  (que lê `dadosGlobais.dividas` direto) tinham o equivalente de
  `noAmbito()`. Trocar de Pessoal pra Benetti UP nunca mudava os R$
  142.119,45 de dívidas nem os R$ 8.885,26 de parcela mensal, quebrando a
  aditividade (pessoal + empresa = tudo) que o resto do app respeita.
  Como `dívidas`/`investimentos` são registros declarativos sem campo
  `ambito` (só `pessoa`), a correção usa `ambitoDaPessoa(d.pessoa)`
  comparado ao seletor atual, com passagem livre em "tudo somado".
- **3 cliques do Imposto de Renda mostravam mais lançamentos do que o
  card representa** — violando a regra já documentada acima ("Explodir
  valor em Lançamentos") de que o clique tem que reproduzir exatamente o
  número que o originou:
  - "Rendimento tributável" filtrava só `natureza: receita`, sem excluir
    PLR/13º (que têm tributação exclusiva e ficam de fora desse total).
  - "Imposto já retido" filtrava só `categoria: imposto_renda`, sem
    excluir a rubrica `/405` (o IR retido sobre a PLR, que é separado).
  - As linhas por pessoa dentro de Saúde/Instrução (e das demais
    deduções) não respeitavam a exceção de não-dedutível (farmácia dentro
    de Saúde, papelaria dentro de Instrução) nem excluíam lançamentos com
    `natureza: ajuste` (achado ao testar o clique: um acerto retroativo de
    R$3,52 do plano odonto vazava pro filtro mesmo não entrando na conta
    do card).

  Os filtros de Lançamentos são só igualdade simples (um select por
  campo) — não davam conta de "exceto X" ou "campo Y diferente de Z".
  Em vez de inventar novos selects na tela só para esses casos raros,
  `irParaLancamentos()`/`irParaLancamentosPessoal()` ganharam um 2º
  argumento opcional: um predicado JS (`naoEhCategoria(...)`,
  `naoCasaDescricao(padrao)`, `naoTemRubrica(rubrica)`, `apenasPositivo`)
  aplicado depois dos filtros normais, guardado numa variável de módulo
  (`filtroExtra`) sem select correspondente. Ele nunca fica pendurado:
  toda chamada de `aplicarFiltros()` sem esse 2º argumento (botão
  "Filtrar", ou outro clique que não precise dele) volta a zerar
  `filtroExtra` — só vale para o clique que acabou de acontecer.

### Explodir valor em Lançamentos (23/08)
Clicar num valor em Para Onde Vai, Dívidas & Patrimônio ou Fluxo de Caixa pula
para a aba Lançamentos já filtrada pelos mesmos critérios que compuseram
aquele número (`irParaLancamentos()` em `public/index.html`).

- **Lançamentos deixou de ser só despesa/estorno.** Antes a aba usava
  `todasTransacoes()` (só consumo — exclui receita, dívida parcelada,
  transferência etc.), o que fazia qualquer clique vindo de Dívidas (tudo
  `divida_parcelada`) ou da coluna Receita do Fluxo de Caixa sempre devolver
  zero resultado. Agora usa `transacoesDoAno()`, que traz qualquer natureza —
  e por isso ganhou um filtro **Natureza** (antes só existia Tipo
  Entrada/Saída, que mistura receita com pagamento e estorno). Os cards de
  resumo (Total/Estornos) continuam somando só `despesa`/`estorno` de
  propósito, senão receita ou dívida inflaria um número que devia significar
  gasto.
- Categoria e pessoa exibidas em Para Onde Vai são só formatação
  (`rotuloCategoria`); o clique usa o valor cru gravado no lançamento, não o
  rótulo.
- Em Dívidas, o link usa `busca` com a descrição exata do contrato (mais
  `natureza: divida_parcelada`) — é o mesmo agrupamento por descrição que
  `contratosDeDivida()` já faz, então sempre bate com o que a tela mostra.
  Parcela **a vencer** não é clicável: é projeção, não existe como
  lançamento ainda — só a **paga** abre.
- Em "Fatura paga a menor", a linha inteira filtra a fatura (mês + conta,
  já que duas faturas de cartões diferentes podem cair no mesmo mês); a
  célula de custo tem o próprio clique, mais específico (mês seguinte +
  categoria `encargos_financeiros`) — por isso ela impede a propagação do
  clique da linha (`event.stopPropagation()`), senão o clique mais genérico
  sobrescreveria o filtro certo.
- **Imposto de Renda também ficou clicável (28/08)**: os dois cards
  (Rendimento tributável, Imposto já retido), cada linha de pessoa dentro
  de um grupo dedutível (Saúde, Instrução, Previdência) e cada linha de "O
  que não deduz" abrem em Lançamentos. Usa `irParaLancamentosPessoal()`,
  não `irParaLancamentos()` direto — o IRPF ignora o seletor de âmbito do
  topo (é sempre pessoal), então clicar um valor com "Benetti UP" ou "Tudo
  somado" selecionado força o seletor de volta para Pessoal antes de
  filtrar, senão o clique abriria um filtro que não bate com o número que
  o originou. "Deduções que aproveitam" e "Desconto simplificado" ficaram
  de fora: são somas com teto por pessoa aplicado, não um filtro único.

### Imposto devido x retido: falta pagar ou vai restituir? (28/08)
A Juliane perguntou se as deduções que já tinha lançado eram suficientes pra
restituir o imposto retido. A aba até então só mostrava as peças soltas
(rendimento, deduções, retido) sem nunca montar a conta final — foi
implementado em `apurarIrpf()`/`renderizarIrpf()` (`public/index.html`) e
`data/regras-irpf.json`.

- **PLR e 13º são tributação exclusiva/definitiva na fonte** — têm tabela
  própria (isenção até R$8.214,40/ano, bem mais alta que a do salário) e,
  uma vez retidos, esse imposto é final: não somam com o rendimento
  tributável normal, e não entram no ajuste (a pagar ou a restituir) da
  declaração anual, só aparecem como informação. Excluí-los do "rendimento
  tributável" foi a correção mais importante — contar tudo junto (como a
  aba fazia antes) inflava a base e fazia parecer que faltava muito mais
  imposto a pagar do que falta de verdade. Identificados por categoria
  (`plr`, `decimo_terceiro`) na receita, e por rubrica (`/405`) no imposto
  retido — `CATEGORIAS_TRIBUTACAO_EXCLUSIVA` no código.
- **Tabela progressiva anual em `regras-irpf.json`** (`tabela_progressiva_anual`):
  é a mesma tabela mensal usada pra reter na fonte, com cada faixa e cada
  parcela a deduzir multiplicada por 12 — é assim que a Receita monta a
  tabela anual, não é uma tabela calculada à parte.
- **A Lei 15.270/2025 mudou a tabela de 2026**: isenção subiu pra R$5.000/mês
  (R$60.000/ano), com redução parcial até R$7.350/mês (R$88.200/ano) — um
  redutor aplicado *depois* do cálculo normal pela tabela. Não implementado:
  o rendimento da Juliane já passa de R$88.200/ano bem antes de agosto, então
  esse redutor nunca chega a valer pro caso dela. Documentado no `_nota`
  do JSON para o dia em que isso deixar de ser verdade (licença, mudança de
  renda) — nesse caso o cálculo atual vai superestimar o imposto devido.
- **A modalidade usada pro cálculo (completa ou simplificada) é a que sobra
  menos a pagar** (ou restitui mais), comparando os dois saldos — mesmo
  critério que já decidia qual delas "rende mais" antes de existir esse
  bloco nas deduções.
- Isso é sempre **parcial**: só os meses já lançados. O aviso deixa isso
  explícito porque salário, dedução e retenção dos meses que faltam vão
  mudar a conta até dezembro.
- Tabelas (progressiva e da PLR) e o redutor da Lei 15.270/2025 verificados
  via busca na web em 28/08 — como não achei acesso direto ao gov.br a
  partir daqui, cheguei nos números cruzando várias fontes secundárias que
  concordavam entre si. Vale conferir contra a Receita Federal se um dia os
  valores mudarem de novo.

### Dependentes no IRPF (28/08)
A Juliane perguntou se os dependentes tinham entrado na conta de falta
pagar/restituir — não tinham: o bloco "Dependentes" sempre foi só
informativo, nunca somava em `somaDeducoes`, porque quem é dependente é
decisão dela e do contador, a dashboard não tem como adivinhar.

- Marcado com `dependente_irpf: true` na pessoa, em
  `data/configuracoes.json` — hoje só **Valentina e Luca**. `apurarIrpf()`
  soma R$2.275,08 por pessoa marcada, só na declaração completa (o
  desconto simplificado já é um substituto fixo de 20% da renda, não soma
  com dedução por dependente).
- **O Hugo ficou de fora de propósito, e a conta confirma que deve ficar
  assim.** Ela mencionou "3 dependentes, meus filhos e meu marido", mas
  declarar cônjuge como dependente obriga a somar a renda inteira dele na
  declaração dela. Ele é taxista, ~R$2.000/mês (~R$24.000/ano) — somando
  isso na faixa de 27,5% dela, o imposto extra (~R$6.600) fica bem maior
  que a economia da dedução por dependente (R$2.275,08 × 27,5% ≈ R$625):
  **perderia uns R$5.975 líquidos** se declarasse ele. Não marcado em
  `configuracoes.json` — e não deveria ser, a menos que a renda dele mude
  muito.

### Dívidas & Patrimônio cadastrada (28/08)
A aba `dividas` estava vazia desde o início — a Juliane mandou aos poucos
(prints do Itaú, Mercado Pago, portal do CRC-SP, boletos de escola) os
dados de tudo que está em aberto, e isso foi cadastrado de vez em
`financeiro.json` (`dividas`, 12 contratos).

- **Os 4 consignados do Itaú (débito em conta + 3 descontados na folha)
  não são dívida nova** — já apareciam todo mês como `divida_parcelada`
  vindos do extrato e do holerite. O que faltava era o **nível de
  contrato**: valor total, parcelas restantes, saldo devedor — que só um
  print do "Resumo de empréstimos contratados" do Itaú (não vem em
  lançamento nenhum) tem. Cruzado com sucesso: a parcela de cada um bate
  exatamente com a rubrica já lançada (1CT1, 1CT2, MCT0).
- **3 empréstimos do Mercado Pago são dívida nova de verdade**, tomados
  em 2026: R$14.000 (linha de crédito, 05/06), R$6.310 e R$9.000 (ambos
  21/08, mesmo dia — os dois últimos com CET de ~100-106% a.a., crédito
  caro). Conta pessoal, confirmado pela Juliane.
- **As taxas dos dois empréstimos de 21/08 vieram trocadas na primeira
  leitura** — o ID do empréstimo (#1414088008) da tela de "Condições"
  batia com o de R$14.000, não com o de R$6.310 como eu tinha assumido
  por terem chegado juntos na mesma mensagem. Corrigido depois que a
  Juliane mandou a tela de pagamento mostrando "Empréstimo pessoal,
  parcela 3 de 18" pro de R$14.000 — 18 parcelas de R$1.294,38, juros
  69% a.a., CET 105,62% a.a. O de R$6.310 fica com as taxas certas (juros
  91,82% a.a., CET 100,43% a.a., 12x R$752,29).
- **Empréstimo de pessoa física é da mãe da Juliane (Cenira Gomes
  Ferreira)**: ela tomou um "Crédito Parcelado" (R$10.000 liberados, 36x
  R$645,91, R$23.252,76 no total) pra emprestar pra filha, que paga de
  volta R$646/mês direto pra ela via Pix. Saldo cadastrado é estimado
  (total do contrato da mãe menos R$3.600 já pagos, confirmado por
  WhatsApp entre elas) — não vem de extrato oficial, por isso a nota no
  campo `observacao` avisando que pode estar impreciso.
- **Prints antigos podem contaminar o mapeamento** — a Juliane mandou
  duas telas do consignado de R$38.500 com "parcela 21 de 60" e
  "vencimento 01 jun 2025", números bem diferentes do que já estava
  cadastrado (parcela 35/60, saldo do resumo de 28/08/26). Ela confirmou
  que eram prints antigos e para confiar no extrato/resumo mais recente
  — o cadastro não mudou por causa deles. Fica registrado o alerta: ao
  receber print de empréstimo, checar a data antes de usar o número.
- **Contas fixas em atraso também entraram como "dívida"** mesmo sem ser
  financiamento de prazo longo: CRC-SP (anuidade, 2 parcelas), IPTU +
  lixo (4 parcelas), mensalidade de agosto da Escola Valentina e do Luca.
  Fazem o mesmo sentido na aba: são compromisso que falta pagar.
- **Bug real encontrado e corrigido nesse processo**: a tabela de
  Contratos usava `moeda(d.montante)` direto, que trata `null`/`undefined`
  como `0` — então os itens sem saldo conhecido (linha de crédito do
  Mercado Pago, Cenira) apareciam como "R$ 0,00", parecendo quitados.
  Violava a "regra de ouro dos dados" já documentada neste arquivo. Agora
  mostra "não cadastrado" nesses casos, e os KPIs de total (Dívidas,
  Patrimônio líquido) ganharam uma nota avisando que a soma é parcial
  quando algum contrato está sem saldo. `moeda()` em si não mudou — é
  função genérica usada em dezenas de lugares onde zero de verdade é
  legítimo; o fix foi só na tabela de Contratos.
- **Segundo bug, achado quando a Juliane conferiu o extrato de verdade
  (29/08)**: o depósito de R$10.000 da Cenira (12/05/26) estava
  classificado como `natureza: receita` no extrato — inflando a renda
  tributável dela em R$10 mil (chegava a afetar até o cálculo de IRPF).
  Corrigido pra `natureza: emprestimo` / categoria `emprestimo_tomado`,
  mesmo padrão já usado pro consignado. As 3 parcelas de R$646 já pagas
  (jun, jul, ago) também foram corrigidas de `despesa` pra
  `divida_parcelada` / categoria `emprestimo_familiar` — o saldo estimado
  por WhatsApp (R$3.600 pagos) estava errado por isso: o extrato mostra
  só R$1.938 pagos de verdade (3×R$646). Saldo corrigido pra R$21.314,76,
  faltam 33 de 36 parcelas. Regras persistentes adicionadas em
  `importar-extrato-itau.js` (`PIX.*CENIRA`, separadas por `entrada` e
  por `valorEntre` pra não confundir com os dois PIX antigos abaixo.
- **Os dois PIX antigos pra Cenira (R$300 em jan/26, R$500 em abr/26) são
  ajuda de custo**, não empréstimo — a Juliane confirmou que eram pra
  ajudar a mãe a pagar conta do mês, antes mesmo do empréstimo de R$10 mil
  existir. Categoria nova `ajuda_familiar` (`despesa`, não dedutível no
  IR — adicionada em `nao_dedutivel` de `regras-irpf.json`), com uma
  terceira regra em `importar-extrato-itau.js` pra qualquer Pix futuro
  pra Cenira fora da faixa de valor da parcela do empréstimo.
- **Duas visões da mesma dívida convivem de propósito**: a tabela
  "Contratos" (dados que a Juliane digitou/print) mostra o saldo devedor
  real (já descontando amortização) e quando quita; o bloco "Fluxo de
  caixa das dívidas", mais abaixo, é calculado ao vivo a partir dos
  lançamentos e mostra o fluxo de caixa mês a mês. Não é duplicação: os
  números de saldo diferem de propósito (um é o valor contábil real vindo
  do banco, o outro é a soma nominal das parcelas que faltam, sem
  desconto) — se ela estranhar dois números diferentes pro mesmo
  empréstimo, é por isso.
- **`observacao` de cada dívida nunca aparecia na tela (29/08)**: quando
  enriqueci os 4 consignados do Itaú com número de contrato, datas e
  custo total do financiamento, gravei tudo certinho no campo
  `observacao` do JSON — mas a tabela "Contratos" nunca lia esse campo em
  lugar nenhum, então a Juliane não via nada de novo mesmo com o dado já
  salvo e deployado. A Juliane perguntou "por que você não atualizou",
  quando na verdade tinha atualizado — só não estava aparecendo. Corrigido
  mostrando `observacao` como legenda pequena embaixo do nome de cada
  linha da tabela.

### `atualizar.sh` guarda e devolve edição pendente sozinho (29/08)
A Juliane notou que rodar só `deploy` tinha "parado de funcionar" — na
verdade nunca funcionou sozinho quando havia edição pendente da tela; o
que mudou foi a frequência: como ela mexe na dashboard entre um deploy e
outro quase toda vez, o `git pull --ff-only` recusava quase sempre,
exigindo `git stash -u` manual antes e `git stash pop` depois.

- `atualizar.sh` agora faz esse stash sozinho: guarda antes do pull (só se
  `git status --porcelain` não estiver vazio) e devolve depois que o
  deploy termina (reinício do PM2 e health check incluídos) — voltou a
  bastar rodar `deploy` puro.
- **Conflito de verdade não é escondido.** Se o `git stash pop` não
  conseguir mesclar sozinho (a mesma parte do arquivo mudou dos dois
  lados), o script avisa claramente e para (`exit 1`) sem tentar resolver
  — a edição fica guardada no stash (nunca descartada) e o arquivo de
  trabalho fica com os marcadores de conflito do próprio git, prontos pra
  alguém decidir à mão. Testado em repositório descartável nos dois
  caminhos (merge limpo e conflito de propósito) antes de valer pra valer
  — nos dois casos nada se perde.

### Edições na tela não estavam sendo salvas (24/08)
A Juliane relatou: editou a categoria de um lançamento, rodou `deploy` depois,
e a classificação tinha sumido. A causa real **não foi o deploy** — testei o
`git pull --ff-only` do `atualizar.sh` e confirmei que ele recusa sobrescrever
um arquivo com edição não commitada, não descarta silenciosamente.

A causa de verdade: `server.js` usava `bodyParser.json()` sem `limit`, que
por padrão aceita só **100kb** de corpo — e `financeiro.json` sozinho já
passa de **2MB**. Todo `POST /api/dados` (que manda o arquivo inteiro) vinha
voltando `413 Payload Too Large`, e `salvarDadosAutomatico()` só logava o
erro no console, sem nenhum aviso na tela. **Toda edição feita pela interface
nunca foi salva de verdade**, não só essa — o bug existe desde que o arquivo
passou de 100kb. Corrigido com `bodyParser.json({ limit: '20mb' })`.

Duas camadas a mais pra isso não voltar a acontecer em silêncio:
- `salvarDadosAutomatico()` agora mostra um aviso visual — "✓ Salvo" (some
  em 1,5s) ou, se falhar mesmo depois de uma tentativa automática de novo,
  um aviso vermelho que fica na tela até ser clicado ou 15s passarem.
- `atualizar.sh` agora faz backup de `financeiro.json` e dos outros arquivos
  de dados editáveis pela tela (`financeiro/data/backups-deploy/`, fora do
  git) antes de cada `git pull`, e imprime uma mensagem clara se o pull for
  recusado — rede de segurança extra, caso a causa de uma próxima perda seja
  outra.

**O nginx do VPS tinha o mesmo limite de tamanho, em duas camadas.** Mesmo
depois de corrigir o `server.js`, o 413 continuou vindo do nginx, que por
padrão só aceita 1MB de corpo (`client_max_body_size`) — bem menor que o
`financeiro.json`. E não bastou corrigir um bloco: o VPS tem **dois** blocos
de config servindo esse domínio na porta 443 (HTTPS, o que a Juliane usa de
verdade) — um dedicado em
`/etc/nginx/sites-available/financeiro.descontoirresistivel.com.br`, e outro
**combinado** dentro de `/etc/nginx/sites-available/descontoirresistivel.conf`
(`server_name descontoirresistivel.com.br www.descontoirresistivel.com.br
financeiro.descontoirresistivel.com.br;` numa linha só — esse é o que estava
realmente ativo). Os dois agora têm `client_max_body_size 20m;`. Documentado
em `DEPLOY_VPSFINANCEIRO.md`, mas só o arquivo dedicado — se o VPS for
reconstruído do zero, conferir se o bloco combinado em
`descontoirresistivel.conf` (compartilhado com os outros sites do domínio
`descontoirresistivel.com.br`) também precisa da diretiva.

### Edição em Lançamentos: seleção e replicação (24/08)
Categoria e Pessoa deixaram de ser `prompt()` de texto livre — agora abrem um
`<select>` (`editarCategoriaSelect()`, `editarPessoaSelect()`) com os valores
que já existem nos dados (mais "+ Outro..." pra criar um novo). Antes exigia
digitar o valor exato de cabeça, sem nenhuma lista.

Editar **categoria, pessoa ou Fixa/Variável** de um lançamento agora pergunta
se deve replicar a mudança pros outros lançamentos com a **mesma descrição**
(`aplicarEdicaoComReplicacao()`, comparação por descrição normalizada —
minúsculo, espaços colapsados). Fica sempre atrás de um `confirm()`: nunca
aplica em lote sem a Juliane autorizar antes, e o texto do diálogo já mostra
quantos lançamentos seriam afetados. Não vale para os outros campos editáveis
(data, valor, parcela etc.) — esses são fato de cada lançamento, replicar
seria errado.

**Editar a pessoa também tem que atualizar o âmbito junto.** `ambito`
(pessoal/empresa) é um campo gravado no lançamento, não recalculado a cada
render — `noAmbito()` confia nele. Trocar a pessoa para Benetti UP sem
recalcular `ambito` deixava o campo velho, e o lançamento vazava pro filtro
errado no seletor do topo (achado pela Juliane: despesa de
`educacao_profissional` da Benetti UP aparecendo sob o filtro Pessoal).
`aplicarEdicaoComReplicacao()` agora recalcula `ambito` pelo cadastro em
Configurações (`ambitoDaPessoa()`) sempre que o campo editado é `pessoa` —
tanto no lançamento clicado quanto nos replicados. Mesmo critério que os
scripts de importação e o `classificar.js` já usavam do lado do servidor.

### Classificação em lote (24/08)
Filtra (por descrição, categoria, o que for) e aplica Categoria, Pessoa ou
Fixa/Variável a todos os lançamentos que sobraram no filtro de uma vez
(`aplicarClassificacaoEmLote()`) — pra quando há muita coisa igual pra
reclassificar e não vale a pena clicar lançamento por lançamento.

- **Exige algum filtro ativo antes de aplicar.** Sem isso, "aplicar em lote"
  mudaria os 1912 lançamentos de uma vez sem querer — `algumFiltroDeLancamentosAtivo()`
  recusa com um aviso se nenhum campo de filtro estiver preenchido.
- Só uma confirmação para o lote inteiro (não uma por lançamento, ao
  contrário da replicação por descrição) — o texto do `confirm()` mostra o
  campo, o valor novo e a quantidade exata antes de aplicar, porque não dá
  pra revisar item por item quando são centenas.
- Editar pessoa em lote também recalcula `ambito` pra cada lançamento
  (mesma `ambitoDaPessoa()` da edição individual).

### Fixa x Variável e o mês expansível no Fluxo de Caixa (24/08)
Toda despesa (`natureza: despesa`) ganhou um campo editável `fixa_variavel`
(`fixa` ou `variavel`), coluna própria em Lançamentos — clicar no selo
alterna entre os dois (`alternarFixaVariavel()`).

- **O campo começa com um palpite, não fica em branco.** Sem valor gravado,
  `classificacaoFixaVariavel()` cai no mesmo critério que já existia
  (`ehFixa()`: categoria fixa — assinatura, moradia, educação, utilidades,
  serviços, ferramentas — ou parcelada) antes de perguntar à Juliane. O
  campo explícito sempre vence sobre o palpite assim que ela clica.
- **Compra parcelada conta como fixa** mesmo em categoria variável (ex:
  viagem parcelada) — o valor mensal é conhecido e se repete, que é o
  sentido de "fixa" aqui: previsibilidade de caixa, não necessidade do gasto.
- **A projeção do Fluxo de Caixa passou a usar essa classificação.** Antes a
  estimativa de mês futuro era uma média única do gasto avulso (não
  parcelado). Agora se divide em `estimativaFixa` e `estimativaVariavel`,
  cada uma com sua própria média histórica e seu próprio piso (`Math.max`
  contra o que já foi lançado numa fatura aberta) — separados, para um gasto
  variável alto no mês não satisfazer artificialmente o piso do fixo.
- **Clicar no mês, na aba Fluxo de Caixa, expande a composição do saldo**
  (`toggleFluxoDetalhe()`): mês realizado mostra receita e despesa agrupadas
  por categoria (despesa ainda separada em fixa/variável); mês previsto
  mostra o compromisso item a item (cada parcela de dívida/cartão a vencer)
  mais as duas estimativas. Linha "a vencer" no compromisso não abre em
  Lançamentos — é projeção, ainda não existe como lançamento.

### Pessoal x empresa
A Juliane tem a **Benetti UP**, empresa de marketing digital, e as contas ainda
não estão separadas na prática — o mesmo cartão traz gasto da casa e da empresa.
É a razão principal de ela precisar deste controle.

- Pessoa cadastrada com `tipo: "empresa"` em `configuracoes.json` define o
  campo `ambito` do lançamento (`pessoal` ou `empresa`).
- Seletor no topo da dashboard: **Pessoal** (padrão) / **Benetti UP** / **Tudo somado**.
- **A aba Cartão & Faturas nunca filtra por âmbito** — a fatura é obrigação de
  pagamento e vem inteira, misturada mesmo. As abas de análise (Painel,
  Lançamentos, Para Onde Vai) filtram.
- Facebook/Meta/Google Ads → `trafego_pago` / **Benetti UP**.

### Faturas: situação e rotativo
Cada fatura guarda `situacao` (paga, paga_parcial, fechada, aberta),
`total_fatura`, `saldo_anterior`, `pago` e `em_aberto`.

**O total da fatura não é o gasto do mês.** Quando a anterior não foi quitada,
o saldo rola com juros e entra no total sem aparecer linha a linha. Somar o
total como despesa contaria a mesma coisa duas vezes. Use `cobrado`
(lançamentos do período) para gasto e `total_fatura` para obrigação.

### Fatura renegociada
A Juliane parcelou o pagamento do total de algumas faturas, e as parcelas vêm
cobradas nos meses seguintes (`Parc Fatura Seg`, `Parcela de Refinanciamento`,
`Credito Por Parcelamento`).

**A parcela não é consumo novo** — as compras que geraram a dívida já foram
contadas uma a uma na fatura em que aconteceram. Ficam com
`natureza: "divida_parcelada"`: saem dos totais de gasto e do Para Onde Vai, e
aparecem na aba Dívidas com quanto falta pagar. Contá-las como despesa inflava
agosto, setembro e outubro em R$ 4 a 6 mil cada.

Os **juros, IOF e encargos** do parcelamento são custo novo de verdade e seguem
como despesa, na categoria `encargos_financeiros`.

Na aba **Cartão & Faturas** a parcela continua aparecendo: a fatura cobra ela, e
tirar faria a soma da tela não bater com o valor a pagar. O `cobrado` do
cabeçalho também a inclui.

### Fatura parcelada: a dívida muda de lugar, não some (09/09)
A Juliane parcelou a fatura de Set/26 do 0442 (R$ 1.382,94) direto no app do
Itaú: entrada de R$ 131,38 em 09/09 e **4x R$ 408,13** vencendo de 01/10/26 a
01/01/27. Conferido contra o comprovante, linha por linha — saldo a financiar,
IOF, juros e total batem todos.

**O custo:** desembolso de R$ 1.763,90 por uma dívida de R$ 1.382,94 — R$ 380,96
de juros e IOF. Juros de **12,4% ao mês (314,63% ao ano)**, **CET 338,31% ao
ano**. É o crédito mais caro de todos os contratos cadastrados: os três do
Mercado Pago, que já eram caros, ficam entre 100% e 106% de CET anual.

Três coisas mudaram no dado, e a terceira só apareceu porque um teste quebrou:

1. **A fatura de Set/26 saiu de "em aberto"** — `situacao: 'parcelada'` (selo
   novo), `pago: 131,38`, `em_aberto: 0`. Deixar em aberto faria o Painel cobrar
   em setembro um valor que ela já resolveu. O "sai da conta" de Set/26 caiu de
   R$ 8.845,54 para R$ 7.462,60, exatamente os R$ 1.382,94.
2. **A fatura de Out/26 perdeu o saldo anterior.** Ela tinha sido importada
   antes do parcelamento e trazia os R$ 1.382,94 como saldo rolado — o que só
   valeria se tivesse ido para o rotativo. Zerado, com observação; a parcela de
   R$ 408,13 entra quando a fatura real de outubro for importada.
3. **`financiado_em_parcelas` no cabeçalho da fatura.** O teste "saldo em aberto
   é a soma do que cada fatura deve" quebrou, e estava certo em quebrar: a
   identidade `em_aberto = total − pago` não fecha numa fatura parcelada, porque
   o resto **não evaporou, mudou de lugar**. O campo guarda para onde foi
   (R$ 1.251,56), a identidade virou `total − pago − financiado_em_parcelas`, e
   dois testes novos exigem que todo valor financiado tenha contrato
   correspondente em Dívidas e que esse contrato custe mais que o financiado —
   senão o dinheiro sai do cartão e some da tela.

**Ao registrar um parcelamento de fatura, fazer os três juntos.** Mexer só na
fatura esconde a dívida; mexer só em Dívidas deixa o cartão cobrando duas vezes.

O contrato ficou com `pessoa: Benetti UP`, seguindo o âmbito dos lançamentos do
0442 (a fatura era 82% gasto da empresa) — mas o parcelamento está no nome da
Juliane, e isso está anotado na observação.

### Fatura paga a menor (rotativo)
Pagar menos que o total é **tomar crédito**: o saldo rola para a fatura seguinte
e o banco cobra por carregar. Foram 5 faturas assim em 2026, R$ 15.267,11
financiados.

- **O principal que rola não é despesa** — são as mesmas compras sendo
  carregadas, já contadas quando aconteceram. Ele não vem linha a linha: só
  engorda o `total_fatura` da seguinte e reaparece como `saldo_anterior`.
- **O custo de carregar é despesa financeira**, categoria `encargos_financeiros`:
  juros, mora, multa, IOF e encargos de refinanciamento. Nunca despesa comum.
- **Anuidade e IOF de compra internacional também são despesa financeira**, mas
  não são custo do rotativo — seriam cobrados de qualquer jeito. Ficam fora do
  "custo desse crédito" da aba Dívidas, senão o crédito parece mais caro do que foi.
- O IOF que acompanha uma compra (`Iof Internacional - Hostinger`) herda a
  **pessoa** de quem comprou. Fixar Família jogaria para a casa o IOF de
  assinatura da Benetti UP.

### Fluxo de Caixa (previsto x realizado)
Um mês é **realizado** ou **previsto** pela data de calendário de verdade
(`new Date()` no momento do render comparado ao `mes_vencimento`), nunca por
ter ou não ter lançamento — uma fatura aberta de setembro já traz algumas
compras antes mesmo de setembro chegar, e isso não faz setembro virar passado.

- **Mês passado**: mostra receita e despesa reais, comparadas com a **média do
  próprio ano**. Não existe orçamento cadastrado para comparar — a média é a
  única referência honesta disponível.
- **Mês futuro** soma duas coisas que a tela nunca mistura:
  - `compromisso` — parcela de dívida (`divida_parcelada`) e de compra no
    cartão que **já se sabe o valor exato**, vencida ou projetada a partir da
    última parcela conhecida de cada contrato/compra.
  - `estimativa` — o resto do gasto (mercado, combustível, farmácia), que não
    está contratado mas se repete todo mês. Calculada pela média do gasto
    avulso (`!eh_parcelada`) dos meses já realizados.
- **Compromisso nunca é só o projetado.** Uma fatura pode fechar com
  vencimento num mês futuro trazendo uma parcela **já lançada de verdade**
  (`divida_parcelada` ou `despesa` parcelada com `mes_vencimento` à frente de
  hoje) — isso não é projeção, é fato, e entra no compromisso do mês em vez de
  ficar de fora. Ignorar isso subestimou o compromisso de setembro/2026 em
  R$ 6.184,53 na primeira versão.
- **O que já apareceu numa fatura aberta é piso, não substitui a estimativa**:
  `Math.max(mediaAvulsa, avulsaJaLancadaNoMes)` — a fatura aberta só reflete o
  que aconteceu até a data do arquivo, o mês continua enchendo.
- Receita futura é a média das receitas já realizadas — **inclui PLR e
  adiantamento**, que puxam a média para cima. É estimativa, não promessa; a
  tela avisa isso.
- Respeita o seletor de âmbito (Pessoal / Benetti UP / Tudo somado), ao
  contrário do Imposto de Renda, que é sempre pessoal.
- **A abertura de um mês futuro não repetia o resumo simples (29/08)**: a
  Juliane clicou pra expandir setembro e só viu "Compromisso" + "Estimativa
  fixa" + "Estimativa variável" soltos, sem nenhuma linha dizendo "recebe X,
  paga Y, falta/sobra Z" — que é a pergunta que essa aba existe pra
  responder. A linha fechada já mostrava isso, mas ao abrir o detalhe ela
  perdia essa âncora. `detalheFluxoPrevisto()` agora abre com um resumo em
  português simples repetindo recebe/paga/sobra-falta, e explicitando que
  compromisso + estimativa fixa + estimativa variável = despesa (a soma
  nunca era mostrada, só os três números separados, e ela tinha que somar
  de cabeça).

### Múltiplos cartões
Três cartões: **4846** (Itaú Black, pessoal), **0442** (Visa Infinite, quase
só tráfego pago) e **3794** (Azul). A chave de uma fatura é **cartão + mês** —
só o mês faria a fatura de um cartão sobrescrever a do outro.

### Regra de ouro dos dados
**Onde não há dado cadastrado, a tela diz "não cadastrado" — nunca R$ 0,00.**
Zero parece informação e induz leitura errada. Foi exatamente isso que fez a
Juliane desconfiar da dashboard na primeira versão.

### Faturas do cartão
- Sempre importar do **XLSX original do Itaú**, nunca deduzir mês de fatura a
  partir da data da compra. A fatura traz cada parcela com a data da compra
  original, então deduzir empilha parcelas de meses diferentes no mesmo mês.
- A coluna **Parcelamento** da fatura traz "Parcela N de M" — usar isso, não inferir.
- Linhas de **"Pagamento Débito Automático"** e **"Pagamento Com Saldo"** são
  quitação da fatura anterior, **não são despesa**. Ficam com `natureza: "pagamento"`
  e são excluídas de todo total de gasto.
- Reconciliar contra o valor **cobrado** (soma dos lançamentos), não contra o
  **pago** — eles diferem quando há saldo, crédito ou encargo.
- Não existe dia de fechamento fixo no código: cada fatura carrega o próprio
  vencimento, lido do arquivo.
- **O mês da fatura vem do vencimento, nunca do nome da aba.** O Itaú nomeia a
  aba pelo ciclo: o 0442 e o 3794 fecham num mês e vencem no dia 1º do seguinte,
  então a aba diz "Fatura 06-26" e o vencimento diz 01/07/2026. Pelo regime de
  caixa isso é julho. Lendo a aba, duas faturas seguidas do mesmo cartão caem na
  mesma chave cartão+mês e uma sobrescreve a outra — foi o que fez quatro
  faturas parecerem não enviadas.
- **Nunca somar duas leituras da mesma fatura.** A mesclagem protege contra
  reimportar uma fatura já gravada, mas não contra ler a mesma fatura duas vezes
  na mesma rodada. Cópia repetida do mesmo arquivo é ignorada; versões que
  divergem no conteúdo param a importação em vez de serem escolhidas em
  silêncio.
- **Parcela faltando denuncia fatura faltando.** Buraco na numeração ("parcela 3,
  depois parcela 5") quase sempre é a fatura daquele mês que não foi importada,
  não erro de leitura.

### Holerite (Elektro)
A Juliane é analista na **Elektro Redes**. O salário cai no **Itaú, ag. 341700,
c/c 00806-4** — a conta vem lida do próprio comprovante, não fixada no código.

Entra o **provento bruto como receita** e **cada desconto como lançamento
próprio**. Guardar só o líquido esconderia que R$ 1.310/mês vão embora em
consignado antes de o dinheiro chegar, e que plano de saúde e previdência são
despesa recorrente.

- O mês é o da **data de crédito**, não o de referência (regime de caixa). A PLR
  caiu em 31/03 e conta em março.
- A classificação vem da **rubrica** (`M010`, `/314`, `1CT1`), não do texto da
  descrição — o código é estável entre os meses, o texto varia.
- **Tudo é da Juliane**, exceto o plano de saúde: Bradesco Saúde, Odonto e
  coparticipação médica descontam na folha dela mas cobrem a casa toda, então
  ficam com **Família**.
- **Consignado** (`1CT1`, `MCT0`) é `divida_parcelada`, não despesa: quita
  empréstimo, não é consumo novo.
- **Retificação de competência** (abril acerta março) fica como `ajuste`: lança
  o mesmo valor como provento e como desconto, e contar um lado só criaria
  receita ou despesa do nada.
- Cada comprovante é conferido contra o próprio líquido antes de gravar. Rubrica
  sem regra **para a importação** em vez de entrar sem classificação.

### Férias e adiantamento de PLR pelo holerite (28/08)
Julho/26 trouxe três comprovantes numa competência só: o **adiantamento de
férias** (10 dias, pago em 08/07, separado do salário), o **salário do mês**
(24/07) e um **adiantamento de PLR** (31/07). Cada um tem rubricas próprias,
novas em relação ao que já existia:

- **Férias** (`MZ00`/`MC03` + as médias `0AM1/0AM4/0AM7` no comprovante de
  férias e `1AM1/1AM4/1AM7` no salário do mês, mais `066N`/`M389`/`MCP0`) →
  `receita` / categoria nova **`ferias`**. O sistema de folha recalcula
  férias junto do fechamento mensal, então os dois comprovantes trazem
  proventos de verdade com valor coincidente — não é a mesma entrada
  duplicada, ambos batem contra o próprio líquido de cada comprovante.
- Os descontos sobre férias (`M388` INSS, `54AN` previdência, `548N` e
  `MCP1`) seguem a mesma lógica dos descontos normais de folha, só que
  calculados sobre o valor de férias em vez do salário do mês — `despesa`,
  nas categorias `inss`/`previdencia_privada`/`ferias`.
- **`/355` "Desc.adiant.férias c/trib"**, no salário de 24/07, é o mesmo
  mecanismo do `6F5N` (desconto do adiantamento da PLR, já documentado
  acima): o adiantamento de férias já entrou como receita real no
  comprovante de 08/07, e essa linha só fecha a competência contábil no
  salário do mês — `ajuste`, senão a mesma férias contaria como despesa ao
  contrário.
- **`10UN` "Adiantamento PLR"** → `receita` / categoria `plr` (mesma
  categoria de `/B10`). O desconto de imposto de renda que acompanha
  (`/405`) já tinha regra.
- Todos os três comprovantes de julho conferem contra o próprio líquido, e o
  extrato da conta confirma os créditos — a conciliação (`conciliar.js`)
  fechou sem nenhuma pendência.

### Extrato da conta (Itaú)
Terceira fonte, ao lado da fatura e do holerite. Traz o que as outras não veem:
boleto, débito automático, PIX e o custo do cheque especial. Conta corrente
**ag. 0642, c/c 00806-4** — a mesma em que o salário cai.

**O risco é contar duas vezes.** O extrato repete, como movimento de caixa,
coisas que já entraram linha a linha por outra fonte. Ficam com
`natureza: "transferencia"` — aparecem, mexem no saldo, e não entram em receita
nem em despesa:

- **crédito do salário**, que o holerite já lançou como provento e descontos;
- **pagamento da fatura**, cujas compras já estão lançadas uma a uma;
- **PIX entre contas próprias** da Juliane, nos dois sentidos.

Isso só vale se a outra fonte existir: **sem o holerite do mês, o crédito do
salário volta a contar como receita**, senão a renda daquele mês desaparece. O
script avisa quando faz isso — ao importar o holerite que faltava, reimporte o
extrato.

Decisões que a Juliane tomou (23/08):
- **PIX de/para "Juliane"** → conta dela em outro banco, transferência.
- **PIX da Benetti UP para ela** → `pro_labore`, receita pessoal.
- **PIX dela para a Benetti UP** → aporte na empresa, fora do consumo.
- **PIX do Hugo** → `contribuicao_casa`, receita.

Outros pontos:
- **"Credito Consignado N/60"** é um **quarto** empréstimo, além dos três da
  folha: R$ 1.402,67/mês debitados direto na conta.
- **"Credito Consignado" sem parcela e positivo** é liberação de empréstimo:
  `natureza: "emprestimo"`. Dinheiro entrando que é dívida, não renda.
- **Juros do limite e IOF** são `encargos_financeiros` — custo do cheque especial.
- **DAS do MEI** é imposto da empresa: âmbito **Benetti UP**.
- Lançamento com data futura é **PIX agendado**: fica com `status: "agendado"`,
  porque o dinheiro ainda não saiu.
- O `.xls` traz valor no padrão americano (`-1,402.67`) e texto latin-1 lido
  como utf-8 ("cartÃ£o"). As duas coisas são tratadas na leitura.

### Classificação de despesas
As regras vivem em **`financeiro/data/regras-classificacao.json`**. Ao aprender
uma regra nova da Juliane, **gravar lá** — não só corrigir os lançamentos, senão
a próxima importação repete o erro.

Princípio que ela definiu: **a pessoa da despesa é quem se beneficia dela, não
quem passou o cartão.**

Regras que ela informou diretamente:
- **Savegnago** (e supermercado em geral) → `alimentacao` / **Família**, mesmo
  quando pago no cartão do Hugo.
- **Sesi / Editora Sesi** → `educacao` / **Luca** — é a escola onde o filho estuda.
- **Qualquer posto de combustível** → `transporte` / **Família**. Vale para
  qualquer posto, não só os que têm "auto" no nome — a primeira versão da regra
  exigia "auto posto" e deixava escapar Posto Riviera, Posto Big e outros.
- **Transurc** → `transporte` / **Juliane** — transporte público para o trabalho.
- **Omega / natação** → `esportes` / **Valentina**.
- **Tokio Marine** → `seguro` / **Família** — seguro do carro.
- **Selva Urbana, Petcamp** → `pet` — ração.
- **McDonald's, KFC, rodízio** → `alimentacao_fora` / **Família** — sai com a
  casa toda, é gasto da família mesmo fora de casa. Exceção: **Dona
  Terezinha**, que é almoço de trabalho da Juliane sozinha (ver acima), tem
  regra própria que vale antes desta.
- **Papelaria** → `educacao` (material escolar).
- **Facebook / Meta / Google Ads** → `trafego_pago` / **Benetti UP**.

- **Hostinger, OpenAI, Anthropic, Netlify, TurboScribe** → `ferramentas` /
  **Benetti UP** — hospedagem, IA, deploy e transcrição usados no trabalho.

- **PIX para igreja** → `doacao` / **Família** — oferta semanal. **Não deduz no IR**:
  a lei só permite doação a fundo da criança e do idoso, Rouanet, audiovisual,
  desporto e PRONAS/PRONON.

Confirmados depois: **Mundo Cores** é a escola da Valentina; **papelaria** é
material dos dois filhos, e por isso existe a pessoa **Filhos**.

Regras do guia de classificação compilado em 23/08 (conta corrente e fatura):
- **Dona Terezinha** → `alimentacao_fora` / **Juliane** — almoço de trabalho,
  não compra da casa. Antes caía junto com hortifruti/Família.
- **Marcia de Carla, Sumup Marcia de Car** → `alimentacao` / **Hugo**.
  **Zuleika** → `alimentacao` / **Família**. **Discampchoc** →
  `alimentacao` / **Hugo** — supermercado dele, antes ficava sem categoria.
- **Dramarinaortodonto** → `saude` / **Luca** — ortodontia dele.
- **iFood Club** → `assinatura`, não `alimentacao_fora` — é assinatura
  recorrente, não pedido avulso.
- **Kiwify\*MgdMentori** → `educacao_profissional` / **Benetti UP** — mentoria
  de negócio, não estudo pessoal da Juliane. **Kiwify Afiliados** e
  **Kiwify\*InstaMagic** → `ferramentas` / **Benetti UP** — ferramentas de
  trabalho, não curso.
- **Toda categoria `educacao_profissional` é da Benetti UP** (Juliane, 24/08)
  — não só o MgdMentori, generalizado pra qualquer curso/mentoria/treinamento
  (Kiwify, Hotmart, Udemy, Alura etc.): é investimento no negócio, nunca
  estudo pessoal dela. 48 lançamentos corrigidos de uma vez
  (`node scripts/classificar.js aplicar --aplicar`), 41 que ainda estavam em
  Juliane.
- **Uniaosocorro, EC\*2Produtoss** → roupas parceladas, mantido como estava
  (Juliane/pessoal e Família/compras_diversas) para não inventar pessoa que o
  guia não confirmou.
- **PIX TRANSF APE** (extrato) → `casa` / **Família**, locker de guarda-móveis.
  O Itaú emenda a data direto na descrição ("APE25/01"), sem separador — regra
  tinha `\b` no fim do padrão e isso não é fronteira de palavra entre letra e
  dígito, então só a linha mais recente (sem data emendada) batia.
- **PAG TIT INT 237** (R$600–650) → Condomínio; **PAG TIT INT 001** (R$500–600)
  → Escola do Luca; **PAG TIT INT 199060387000** → Escola da Valentina — o
  código depois de "PAG TIT INT" é o banco de liquidação (237=Bradesco,
  001=Banco do Brasil), não o beneficiário: mais de um boleto pode usar o
  mesmo código, por isso a faixa de valor entra como segundo filtro.
- **PIX MARCOS** → receita `aluguel_recebido` / Juliane. **PIX GUILHER** →
  van escolar do Luca, `transporte`/Luca. **PIX EDILEIA** → aluguel de vaga de
  carro, `moradia`/Família. **PIX Nilza** → faxina, `servicos`/Família.
  **PIX STIMA** → contabilidade, `contabilidade`/Benetti UP.
- **FATURA PAGA ITAU UNICLAS** (sem o "S" final) é o pagamento da fatura do
  0442 (Infinite, Benetti UP) — só essa vai para Benetti UP; as demais
  ("FATURAITAU UNICLASS M" etc.) continuam Família, porque compras já
  lançadas uma a uma não podem ser contadas de novo no pagamento.
- Perguntado e **mantido como já estava** (não confirmar de novo): Selva
  Urbana continua `pet`/Família (não saúde/Hugo), e combustível/seguro/
  manutenção do carro do Hugo (Posto das Amoreiras, Correntão, PostoAndrade,
  PostoRiviera, Tokio Marine, Rocha Auto Peças) continuam `transporte` e
  `seguro` / **Família** — o carro serve à casa toda, não é custo isolado do
  táxi dele.
- Descoberto nessa revisão: `classificar.js` aplicava as regras da fatura em
  cima de **todo** lançamento (extrato e holerite incluídos), e coincidências
  de substring corrompiam dado bom — "posto" casava dentro de "Imposto de
  renda retido", "aluguel" reclassificava aluguel recebido como despesa de
  moradia. Corrigido para só atingir `origem: "cartao_credito_itau"`, que é
  o que as regras deste arquivo foram escritas para ler.

### Regra por valor: Clube Azul (24/08)
A Juliane suspeitou de "Azul Linhas Aéreas" duplicada — parcelado e não
parcelado no mesmo dia — e pediu para rastrear contra o cartão de verdade.
Não era bug: são três cobranças reais distintas no cartão 3794 (Itaú
Infinite), todas com texto de descrição quase idêntico ("Azul Linhas
Aereas...", variando só o sufixo) mas significados diferentes —
- uma viagem parcelada de 2025 terminando a 12ª parcela (R$37,80/mês,
  final de cartão virtual 6642);
- a **assinatura do Clube Azul**, R$37,80/mês recorrente, no cartão
  virtual 8929 — confirmada pela Juliane;
- uma compra nova de passagem parcelada em 12x começando out/26 (R$309,60/
  parcela), no mesmo cartão virtual 8929 que a assinatura.

**Nada nesses lançamentos diferencia assinatura de passagem, exceto o
valor** — mesmo texto de descrição, mesmo cartão virtual em dois dos três
casos. `regras-classificacao.json` só comparava por texto até então, então
uma regra por padrão sempre pegaria as três juntas. Adicionado suporte a um
campo opcional `valor` na regra: quando presente, ela só casa se o valor do
lançamento bater (tolerância de 1 centavo) — implementado em `casar()`
(`classificar.js`) e `aplicarRegra()` (`importar-faturas-itau.js`), os dois
pontos que leem esse arquivo. A regra do Clube Azul usa `"padrao": "azul
linhas a"` (pega qualquer variação do texto) `+ "valor": 37.8` — assim só
a assinatura vira `assinatura`/Família; as duas compras de passagem de
verdade continuam `viagem`. Em `cmdExportar` (planilha de revisão em lote),
que agrupa por texto de descrição, o valor comparado é a média do grupo —
não há problema hoje porque cada texto exato do Itaú só aparece com um
valor na base atual.

### Ferramentas de manutenção (`financeiro/scripts/`)
- `conferir-fatura.js arquivo.xlsx [...]` — só leitura. Diz de que mês a fatura
  é de verdade (pelo vencimento), se já está gravada, se o conteúdo bate e qual
  fatura anterior ela quita. Serve para checar um envio antes de importar.
- `importar-faturas-itau.js` — reconstrói tudo a partir dos XLSX. Aceita
  `DIR_FATURAS` por variável de ambiente.
- `importar-holerites.js <pdf|pasta>` — lê os comprovantes de pagamento da
  Elektro. Confere cada um contra o próprio líquido e para se alguma rubrica não
  tiver regra.
- `importar-extrato-itau.js <arquivo.xls>` — lê o extrato da conta corrente.
  Marca como transferência o que outra fonte já lançou, para não contar duas vezes.
- `contas-a-vencer.js [--dias N] [--hoje AAAA-MM-DD]` — só leitura. O que vence
  na janela, com as mesmas regras da tabela de vencimentos do Painel (fatura
  parada e conta paga pela Benetti UP saem à parte, recorrente que falta entra
  pela mediana marcada como previsão, nada é dado como atrasado onde o extrato
  não alcança). É o que alimenta o alerta no celular. `--hoje` só serve para
  testar outra data.
- `importar-extrato-bradesco-cc.js <pdf> [...]` — lê o extrato da conta corrente
  do Bradesco (ag. 2389, c/c 555440-3). Confere a leitura contra o saldo impresso
  e **descobre o sinal do saldo inicial** em vez de supor; recusa gravar se não
  fechar.
- `comparar-dados.js <da-tela.json> <do-repo.json> [--trazer-decisoes] [--aplicar]`
  — compara dois `financeiro.json` e traz de volta a decisão da tela (plano do
  mês e classificação) sem perder o que foi importado. É o caminho quando o
  `git stash pop` do `atualizar.sh` dá conflito nesse arquivo. Diferença em
  campo que não é decisão nunca é trazida em silêncio: aparece na saída.
- `conciliar.js` — só leitura. Audita as três fontes: o que falta, o que está
  contado duas vezes e o que não bate. Rode depois de cada importação.
- `classificar.js aplicar|exportar|importar` — aplica as regras, gera planilha
  de revisão em lote (um estabelecimento por linha) e reimporta o que foi
  revisado, opcionalmente virando regra nova.
- `testar-dashboard.js` — suíte de testes. Calcula os valores esperados direto
  do JSON e compara com o que o navegador renderiza. **Precisa de Chromium; roda
  no ambiente de desenvolvimento, não no VPS.**

Todo script grava só com `--aplicar`; sem a flag, apenas simula.

## Garimpo de Produtos — regras de curadoria
- **Nunca buscar/inserir suplementos, vitaminas, colágeno, whey** ou qualquer produto
  de suplementação alimentar/nutricional — a Juliane não anuncia esse tipo de produto,
  mesmo que passe nos critérios de comissão/nota/vendas.
- Piso mínimo de comissão pra um produto entrar no garimpo: R$9,00 (CPA máximo/comissão
  em reais). Abaixo disso nem inserir.
- Existe uma rotina diária automática (Routine `Garimpo de Produtos — Curadoria diária`)
  que roda essa curadoria sozinha todo dia às 7h (Brasília). Se precisar ajustar critérios
  de busca no futuro, atualizar o prompt dessa rotina também, não só fazer buscas manuais.
- Essa rotina busca em duas frentes todo dia: categorias gerais (evergreen) e, sempre que
  houver data/temporada comemorativa nos próximos ~90 dias, também busca produtos ligados
  a ela (big_sazonal/microsazonal) — assim o "Top 7 priorizados" não fica só com evergreen.
