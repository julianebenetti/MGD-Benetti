# Auditoria completa da AfiliDash — 23/12/2026

Cinco auditorias em paralelo, cada uma sobre um pedaço da dashboard, todas só
leitura. Base: 2.892 lançamentos, 65 faturas, 7 cartões, 5 contas, 2026 e 2027.

Os números marcados **(conferido)** eu reproduzi pessoalmente, com comando
próprio, antes de escrever. Os demais vêm do relatório de cada auditor e estão
marcados como tal.

---

## Primeiro: o que está certo

Vale começar por aqui, porque é a maior parte, e porque cada item abaixo foi
verificado e não presumido.

- **As 65 faturas reconciliam** com os lançamentos. A identidade de cada uma
  fecha, e a soma dos lançamentos nunca passa do que a fatura cobra.
- **Toda parcela de consignado bate ao centavo** com a rubrica do holerite e
  com o débito em conta, nos 34 lançamentos.
- **Todo líquido de holerite bate ao centavo com o crédito no banco**, nos 9
  meses comparáveis. São fontes independentes; é a prova mais forte da base.
- **O extrato do Itaú não tem buraco nenhum no ano.** Os dois únicos intervalos
  maiores que 4 dias são Carnaval e Finados. As contas recorrentes aparecem nos
  12 de 12 meses.
- **Nenhuma dupla contagem entre as contas.** Os seis cruzamentos de mesmo
  valor e mesma data são todos transferência já tratada.
- **Nenhum saldo desconhecido virou R$ 0,00** — a regra de ouro está sendo
  respeitada em todos os contratos.
- **As exclusões do IRPF seguem de pé:** sem elas, "o que não deduz" inflaria em
  R$ 220 mil de transferência e R$ 34 mil de empréstimo tomado.
- **`ambito` x cadastro de pessoa: 0 divergências** nos 2.892 lançamentos. O
  defeito de 24/08 está fechado.
- **As dez regras centrais da projeção estão idênticas** entre a tela e o alerta
  do celular, conferidas linha a linha.
- **O agrupamento "ler por número, cobrar junto" está correto**, inclusive com
  três números no grupo Bradesco: a aritmética fecha ao centavo em todos os meses.

---

## O que precisa de decisão sua (e do contador)

Isto vale mais que todo o resto somado.

### A aba Imposto de Renda diz que você tem R$ 15.924,86 a pagar

Quatro receitas explicam o número inteiro. Tirando as quatro, a conta vira
**R$ 985,99 a restituir**. Os quatro totais estão **conferidos**:

| O que entra como renda tributável sua | Valor | Imposto a 27,5% |
|---|---|---|
| **Pró-labore** (9 lançamentos) | R$ 38.870,77 | R$ 10.689,46 |
| **Contribuição do Hugo** (20 Pix) | R$ 17.050,00 | R$ 4.688,75 |
| **Auxílio-creche** (rubrica 206N) | R$ 6.517,80 | R$ 1.792,39 |
| **Receita "não classificado"** (20 lançamentos) | R$ 3.150,50 | R$ 866,39 |

Dois deles têm prova de que estão errados:

- **O auxílio-creche a própria Elektro não tributou.** O IR retido de Set/26
  (R$ 283,31) só fecha com uma base que não inclui os R$ 724,20. A fonte
  pagadora tratou como isento; a dashboard trata como tributável.
- **Pelo menos quatro das receitas "não classificado" são devolução de Pix**,
  não renda — e três têm o par de ida com valor idêntico no mesmo dia ou dias
  depois (`DEV PIX MAREE` R$ 14,03, `DEV PIX BEETS` R$ 89,01 contra uma saída de
  R$ 99,00, `DEV PIX PAGAR.ME` R$ 249,63 contra `Pix Pagarme Sa` do cartão).

Os outros dois são decisão sua e do contador:

1. **Os Pix da Benetti UP para você são pró-labore?** O CLAUDE.md afirma que
   você não recebe pró-labore e o dado diz o contrário o ano inteiro. Se for
   distribuição de lucro do Simples, é **isento**. Se for pró-labore de verdade,
   há INSS e retenção envolvidos e o contador precisa saber. Detalhe que
   reforça a pergunta: **só 1 dos 9 tem a contrapartida lançada do lado da
   empresa**.
2. **O dinheiro que o Hugo passa para a casa é renda sua?** Dinheiro entre
   cônjuges para custeio do lar normalmente não é rendimento tributável de quem
   recebe. A classificação é de 23/08 e o efeito no imposto nunca tinha sido
   levantado.

### Duas perguntas com urgência própria

- **`PAG BOLETO TERCEIRO TABELIAO DE PROTEST`, R$ 422,62, em 04/12.** Um boleto
  de cartório de protesto pago. Significa que **alguma dívida foi protestada** —
  e nada na aba Dívidas diz qual. É o único indício de negativação na base.
- **`PIX TRANSF COLEGIO19/10`, R$ 2.627,00.** O maior lançamento não
  identificado da base. Não é a escola da Valentina nem a do Luca de outubro —
  as duas foram pagas por boleto dias antes.

---

## Defeitos confirmados, por impacto em reais

### 1. R$ 5.021,79 — o reembolso da viagem em família abate despesa **(conferido)**

Em 30/08 ficou decidido que os Pix de Fabio, Rogério e Miriam eram o reembolso
da parte de cada família no Airbnb, não renda — e que viravam
`transferencia`/`reembolso_viagem_familia`, ficando fora de receita e de despesa.

**Só 4 lançamentos receberam esse tratamento. Outros 16 ficaram como
`estorno`/`viagem`, com valor negativo.** E `estorno` **é consumo**: esses
R$ 5.021,79 estão **abatendo o gasto** de janeiro a junho em vez de ficarem de
fora. Efeito: o "Gasto do mês" aparece menor do que foi em seis meses seguidos, e
a categoria `viagem` mostra R$ 4.178,39 quando o gasto real de viagem passa de
R$ 8,8 mil.

As regras para os três existem e estão certas — não alcançaram esses 16 porque a
classificação manual gravou o valor negativo, e o importador decide o sentido
pelo sinal.

### 2. R$ 2.770,81 — 69 lançamentos de cartão que a dashboard já sabe o que são

Dos 319 lançamentos sem classificação, **69 não dependem de você**: 39 casam com
uma regra que **já existe** (inclusive Transurc e Tagelatto, duas decisões suas
de 23/08) e 57 têm o mesmo estabelecimento já classificado em outra fonte.

A causa é estrutural: **o importador do Bradesco não lê o arquivo de regras** —
tem 13 regras próprias contra as 59 do arquivo — e `classificar.js` recusa tudo
que não é cartão Itaú. É a décima primeira vez que a mesma regra vive num
importador e falta no outro.

### 3. R$ 2.584,00 — o empréstimo da sua mãe conta 3 parcelas pagas, e são 7 **(conferido)**

O cadastro declara a fórmula: *"R$ 23.252,76 − 3 × R$ 646,00"*. Desde que isso
foi escrito saíram mais quatro Pix: jun, jul, ago, set, out, nov e **dez**.
Saldo certo: R$ 18.730,76. Efeito: o KPI "Dívidas" R$ 2.584,00 alto, "Meses" 33
em vez de 29, e a quitação projetada 4 meses tarde demais.

### 4. R$ 1.632,52 — o parcelamento do 0442 contado duas vezes **(conferido)**

As 4 parcelas de R$ 408,13 **já foram todas cobradas dentro das faturas** (out,
nov, dez e jan), e o contrato continua inteiro em Dívidas. Metade já foi paga e
aparece como saldo devedor; a outra metade está dentro do "em aberto no cartão"
**e** no contrato. É exatamente o que o contrato do Black teve de fazer em
setembro — ser encerrado — e este não teve.

Com o seletor em "Benetti UP" ele é o **único** contrato, então a aba inteira da
empresa mostra uma dívida que não existe.

### 5. R$ 1.251,56 — a reimportação de hoje apagou o registro do parcelamento **(conferido)**

`financiado_em_parcelas` está **null nas 65 faturas** e a situação `parcelada`
não existe em nenhuma. A fatura do 0442 de Set/26 agora diz que você pagou
R$ 1.382,94, quando saíram R$ 131,38.

**Isso fui eu que causei hoje**, na importação das 16 faturas. E o pior: os dois
testes de regressão criados em 09/09 justamente para impedir que esse dinheiro
suma passam **vazios** desde então — o guarda existe e não vigia nada.

O auditor de faturas achou mais quatro faturas no mesmo estado (4846 Jun/26
R$ 5.250,61 e 3794 Ago/26 R$ 1.661,17 entre elas): quitadas por parcelamento,
com selo verde "paga" e `pago` igual ao total.

### 6. ~R$ 4.787 — os 4 consignados estão com saldo de 28/08

Quatro parcelas saíram em cada um desde a foto do resumo do Itaú. A do débito em
conta é prova direta (parcelas 36 a 39 estão no extrato). A parte de principal é
estimativa de modelo, não tabela do banco — por isso o "~".

### 7. R$ 3.337,56 — a fatura que vence amanhã não aparece na aba Cartões

O desconto do "saldo que rolou" **não vale no Bradesco**, onde o saldo anterior é
o total da fatura passada, paga ou não. Resultado: a fatura do Visa que vence
**28/12**, não paga, não entra no "em aberto no cartão" de 2026. O alerta do
celular acerta e mostra; a aba cala.

### 8. R$ 4.690,86 — as parcelas de consignado de folha somem de out, nov e dez

Os três consignados descontados na folha (R$ 1.563,62/mês) existem como
lançamento até Set/26 e desaparecem depois, porque os holerites não vieram. É
pagamento real de dívida invisível no card "Parcelas de dívida".

### 9. R$ 1.887,28 — conta vencida que o extrato não alcança some do alerta

Na tela ela fica com o selo "não dá para conferir" e a nota explicando. No alerta
do celular ela **não cai em bucket nenhum e desaparece**. Hoje não dispara porque
o extrato está em dia; dispara assim que ele atrasar alguns dias.

### 10. R$ 268,90 dentro da declaração de imposto **(conferido)**

- **`RD SAUDE ONLINE` deduz R$ 208,90 como despesa médica.** RD Saúde é a holding
  da Raia Drogasil — é farmácia, e existe exceção no IRPF exatamente para isso,
  só que a string "rd saude" não está na lista. Pior: os mesmos `Rdsaude Online`
  no cartão Itaú estão como `servicos_misc`. **O mesmo comerciante deduz num
  cartão e não deduz no outro, numa declaração de imposto.**
- **`Santana E Amaral Papel` deduz R$ 60,00 como instrução**, pela truncagem: a
  regra e a exceção usam a palavra "papelaria" inteira e o cartão corta em
  "Papel".
- Mais R$ 297,99 de `educacao`/Família deduzindo como instrução sem nada que
  sustente (nenhum é mensalidade, e "Família" não é dependente).

### 11. R$ 1.450,32 — o saldo da escola da Valentina congelou em 24/09

A própria observação diz que o número foi calculado com 45 dias de atraso e que
cada dia soma R$ 0,46. Hoje são 135 dias.

### 12. R$ 1.408,92 de conta avulsa dentro do KPI "Parcelas por mês"

O boleto vencido da escola entra no número que deveria responder "quanto sai todo
mês". O compromisso recorrente real é R$ 3.612,29; o KPI diz R$ 5.021,21. É zona
cinzenta: tratar conta fixa em atraso como dívida foi decisão de 28/08 — mas aí o
rótulo mente sobre um quinto do seu valor.

### 13. R$ 929,55 de parcela futura do Bradesco invisível

Os **315 lançamentos** dos cartões 3987, 3711 e 8960 têm `parcela_numero: null`
sem exceção, mesmo os 39 que trazem o parcelamento escrito na descrição. Então a
afirmação "nenhum buraco na numeração de parcelas" **não cobre o Bradesco** — lá
não existe numeração para ter buraco — e o Fluxo de Caixa não projeta essas
parcelas.

### 14. R$ 30,38 contado duas vezes, e R$ 17,81 de juros desatualizados

Pequenos, mas são a forma genérica de erros maiores: o saldo do 3711 rola para
dentro do bloco do 3987 e aparece nos dois anos.

---

## Armadilhas armadas (ainda não dispararam)

### O alerta do celular vai te acusar de não pagar o Bradesco, a partir de 29/12 **(conferido)**

Rodei o alerta com a data de 29/12 e a janela de 3 dias, que é como a rotina das
7h roda:

```
JÁ VENCEU e não apareceu no extrato — 6 conta(s), R$ 6.100,88
  28/12/2026   R$ 3.367,94  Fatura Bradesco Visa Platinum (com o virtual 3711)
```

A frase é falsa duas vezes: essa fatura sai por **débito automático**, decisão
sua de 23/09, e o pagamento dela **nunca** aparece no extrato do Itaú. A tela
nunca faz essa acusação — ela só julga contra o extrato o que é projetado. O
alerta joga toda fatura vencida no mesmo balde.

Dispara em **29, 30 e 31/12**.

### O arquivo de configurações pode ser apagado pela tela **(conferido)**

`POST /api/configuracoes` **não tem o guarda** criado hoje para o
`financeiro.json`, e a gravação **não é atômica**. E esse arquivo deixou de ser
inofensivo: guarda os 7 cartões (com o `pagamento_suspenso` do Black e do Azul),
as 4 contas que você mandou encerrar, os compromissos que você não adia e a conta
da STIMA.

Se for esvaziado pelo mesmo acidente de hoje de manhã — aba aberta durante o
reinício do deploy, mais um clique em Configurações — o Painel passa a cobrar
**~R$ 56 mil** como "sai da conta" e as quatro contas encerradas voltam a ser
previstas. A única rede hoje é o backup do `atualizar.sh`.

### O próximo extrato da conta PJ apagaria setembro inteiro **(conferido)**

`importar-extrato-nubank-pj.js` mescla **por mês**, não por janela — o defeito
corrigido no Itaú e no Bradesco e nunca levado para esse. Como o extrato atual
termina em 21/09, o próximo arquivo apagaria **Set/26** dessa conta: a receita da
Maree de R$ 11.576,46, o DAS, a Stima e o aporte.

**Não suba esse arquivo antes da correção.**

### Reimportar os dois arquivos do Bradesco juntos duplicaria R$ 278,00

Hoje a base está certa, porque eles entraram em rodadas separadas.

### Estorno vira receita em três dos cinco importadores

A regra que grava estorno como negativo existe só no Itaú e no holerite. Um
estorno na conta Bradesco (que cobra IOF e encargo de limite todo mês) entraria
como **receita**, inflando o rendimento tributável.

### No dia em que chegar a primeira fatura de 2028

A tela mostraria o botão "2028" sozinho — os anos vêm do dado — e **três
importadores recusariam o lançamento**, porque neles a lista de anos está fixa no
código. É o erro de hoje ao contrário.

---

## Lacunas de arquivo (não é defeito, é dado que falta)

| # | O que falta | Por quê importa |
|---|---|---|
| 1 | **Extrato do Nubank PJ, 22/09 a 23/12** | 3 meses sem nenhum movimento da empresa. A maior lacuna em valor. **Corrigir o importador antes.** |
| 2 | **Extrato do Bradesco CC, 23/09 a 23/12** | é por ela que sai o débito automático dos Visa; sem ele não se sabe se a conta voltou ao limite |
| 3 | **Holerites de out, nov e dez** | R$ 12.468,53 contando como receita sem os descontos, mais as 9 parcelas de consignado do item 8 |
| 4 | **Os 4 PDFs do Mercado Pago**, só para versionar | a fonte existe na base e não existe em arquivo: se a base cair, some |
| 5 | **35 das 65 faturas não têm arquivo-fonte no repositório** | tudo que entrou hoje veio de upload de sessão e não foi versionado |
| 6 | **Extratos do Itaú de jan a jun** | único período do ano que não reconstrói a partir do repositório (314 lançamentos) |
| 7 | **Extrato do Nubank PJ de jan a jul** | é o que daria à Benetti UP a receita de jan–jul, que hoje é zero |

Sobre o item 7: a empresa aparece na base com **R$ 19.271,06 de receita contra
R$ 170.357,04 de despesa** em 2026, e a receita só existe em ago e set. A
análise de 30/08 (R$ 144 mil de receita jan–ago, lida direto do PDF) **nunca
virou dado**.

---

## A dívida hoje

| Credor | Cadastrado | Corrigido pelos achados |
|---|---:|---:|
| Consignado Itaú (4 contratos) | 76.079,23 | ~71.292 |
| Mercado Pago (3 contratos) | 43.319,59 | 43.319,59 |
| Cenira (mãe) | 21.314,76 | **18.730,76** |
| Escola Valentina ago/26 | 1.408,92 | **1.450,32** |
| IPTU + lixo · CRC-SP | 725,44 | 725,44 |
| Parcelamento 0442 | 1.632,52 | **0,00** |
| **Contratos** | **144.480,46** | **≈ 135.518** |
| **Cartão em aberto** | 72.132,15 | 72.101,77 |
| **Total** | **R$ 216.612,61** | **≈ R$ 207.620** |

**Nota importante sobre o "em aberto no cartão":** o CLAUDE.md declara
R$ 72.132,15 e isso é o número **sem corte de ano**. Desde que o seletor de ano
entrou, a tela mostra **R$ 27.133,43** com 2026 selecionado e **R$ 44.998,72**
com 2027 — cada saldo rolado aparece uma vez, no ano da fatura que hoje o
carrega. Os dois blocos do próprio CLAUDE.md se contradizem nisso.

**Juros e taxas de cartão em 2026: R$ 16.879,91**, sendo R$ 6.504,17 em novembro
e R$ 8.104,19 em dezembro. É o número que mais cresce na base.

---

## O que só você pode responder

Além das quatro perguntas de imposto e das duas urgentes lá de cima: restam
**141 grupos, 225 lançamentos, R$ 12.390,64** sem identificação. Os que valem
perguntar primeiro:

| R$ | vezes | O que é |
|---|---|---|
| 2.627,00 | 1 | `PIX TRANSF COLEGIO19/10` |
| 508,57 | 7 | lançamentos do Bradesco cuja descrição é só "BRL xx,xx" — **só o PDF resolve** |
| 428,91 | 2 | `DEV PIX PAGAR.ME` |
| 422,62 | 1 | o boleto do cartório de protesto |
| 404,10 | 1 | `PIX TRANSF Luca Pi02/12` entrando |
| 389,72 | 4 | `PAG TIT INT 299` — parou em 05/05 e **segue sendo projetado** |
| 379,96 | 7 | `Di Gaspi` |
| 269,27 | 3 | `TED AMAZON` — hoje são **receita tributável** |
| 268,00 | 2 | `PAG TIT INT 364` |
| 253,61 | 1 | `CRED CONSIGNAD` que sai em 28/09 e volta em 29/09 |
| 219,97 | 4 | `CEA CAS/CAP ECPC` — C&A? A regra existe e não casa essa grafia |
| 188,28 | 5 | `PIX TRANSF Isabela` |
| 85,00 | 1 | `SISPAG ELEKTRO REDES` — **a sua empregadora pagando fora da folha** |

---

## Nota de método

Cinco auditorias independentes, nenhuma delas autorizada a gravar. Onde dois
auditores olharam o mesmo número, eles concordaram — as 65 faturas, os 4,3% sem
classificação, o em aberto por cartão, a divergência do pró-labore. Onde um
afirmou sozinho algo que muda dinheiro na tela, eu reproduzi antes de escrever
aqui.

Nada neste relatório foi corrigido. Nenhum arquivo do repositório foi alterado
durante a auditoria.
