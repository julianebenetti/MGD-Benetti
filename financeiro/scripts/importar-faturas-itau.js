#!/usr/bin/env node
/**
 * Reconstrói financeiro.json a partir das faturas originais do Itaú (XLSX).
 *
 * Por que reimportar em vez de corrigir o que já está gravado:
 *
 * A importação anterior perdeu a informação de qual fatura cada linha veio e
 * passou a deduzir o mês a partir da data da compra. Isso funciona para compra
 * à vista, mas não para parcela: a fatura traz toda parcela com a data da
 * compra original, então parcelas de meses diferentes acabavam empilhadas no
 * mesmo mês. Também não distinguia pagamento de despesa.
 *
 * O arquivo da fatura tem tudo isso de forma explícita:
 *   - o mês da fatura é o próprio arquivo;
 *   - a data de vencimento está no cabeçalho;
 *   - a coluna "Parcelamento" traz "Parcela N de M";
 *   - as linhas de pagamento vêm identificadas.
 *
 * Categoria e pessoa não vêm na fatura — são classificação da usuária. Saem
 * das regras de data/regras-classificacao.json e, onde não houver regra, do
 * que já estava gravado para a mesma descrição.
 *
 * A importação é incremental: substitui apenas as faturas presentes nos
 * arquivos lidos e preserva as demais. Mandar só a fatura nova basta.
 *
 * Uso:
 *   node scripts/importar-faturas-itau.js                     (simulação)
 *   node scripts/importar-faturas-itau.js --aplicar           (grava, mesclando)
 *   node scripts/importar-faturas-itau.js --aplicar --substituir-tudo
 *   DIR_FATURAS=/caminho node scripts/importar-faturas-itau.js --aplicar
 */

const fs = require('fs');
const path = require('path');
const XLSX = require('xlsx');

const DIR_FATURAS = process.env.DIR_FATURAS
  || '/root/.claude/uploads/30a0a797-34c2-5ab7-8b83-56ad8b2a637d';
const ARQUIVO = path.join(__dirname, '..', 'data', 'financeiro.json');
const MESES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'];

const aplicar = process.argv.includes('--aplicar');

// ---------- leitura ----------

// O arquivo mistura dois formatos: as celulas de valor vem no padrao americano
// ("R$ 6,149.17") e o texto do cabecalho no brasileiro ("Voce pagou R$ 6.149,17
// de"). Tratar os dois igual faria 6.149,17 virar 6,15.
const dinheiro = v => {
  let t = String(v).replace(/[R$\s]/g, '');
  if (!t) return 0;

  const negativo = t.startsWith('-');
  t = t.replace(/^-/, '');

  const ultimaVirgula = t.lastIndexOf(',');
  const ultimoPonto = t.lastIndexOf('.');

  if (ultimaVirgula > -1 && ultimoPonto > -1) {
    // Ambos presentes: o que vier por ultimo e o separador decimal
    t = ultimaVirgula > ultimoPonto
      ? t.replace(/\./g, '').replace(',', '.')   // 6.149,17
      : t.replace(/,/g, '');                     // 6,149.17
  } else if (ultimaVirgula > -1) {
    // So virgula: decimal se separar 1 ou 2 casas, senao milhar
    t = t.length - ultimaVirgula - 1 <= 2 ? t.replace(',', '.') : t.replace(/,/g, '');
  } else if (ultimoPonto > -1 && t.length - ultimoPonto - 1 === 3 && !/\.\d{3}$/.test(t.slice(0, ultimoPonto))) {
    // So ponto separando exatamente 3 casas: milhar (1.500), nao decimal
    const semPonto = t.replace(/\./g, '');
    if (!/^\d+$/.test(t.slice(ultimoPonto + 1))) t = semPonto;
    else t = semPonto;
  }

  const n = parseFloat(t);
  return isNaN(n) ? 0 : (negativo ? -1 : 1) * Math.round(Math.abs(n) * 100) / 100;
};

const paraISO = br => {
  const [d, m, a] = String(br).trim().split('/');
  return `${a}-${m}-${d}`;
};

const ehLinhaDeData = v => /^\d{2}\/\d{2}\/\d{4}$/.test(String(v).trim());

// A pasta pode conter outras planilhas (a de classificação, por exemplo).
// Uma fatura se identifica pela aba no formato "Fatura MM-AA".
const ABA_FATURA = /^Fatura\s+(\d{2})-(\d{2})$/i;

function ehFatura(caminho) {
  try {
    return XLSX.readFile(caminho, { bookSheets: true }).SheetNames.some(n => ABA_FATURA.test(n.trim()));
  } catch (err) {
    return false;
  }
}

// Situacao em que a fatura foi exportada. Muda o que os numeros significam:
//   paga          quitada integralmente
//   paga_parcial  parte foi paga; o restante rola para a fatura seguinte com juros
//   fechada       ja fechou e ainda nao venceu
//   aberta        ainda acumulando lancamentos; o valor nao e final
const SITUACOES = [
  // "Fatura Nao Paga" vem antes de proposito: o rotulo traz a palavra "Paga"
  // e, lido fora de ordem, uma fatura em aberto passaria por quitada.
  [/Fatura\s+N[\u00e3a]o\s+Paga/i, 'nao_paga'],
  [/Fatura\s+Paga\s+Parcial/i, 'paga_parcial'],
  [/Fatura\s+Paga/i, 'paga'],
  [/Fatura\s+Fechada/i, 'fechada'],
  [/Fatura\s+Aberta/i, 'aberta'],
];

function lerFatura(caminho) {
  const wb = XLSX.readFile(caminho);
  const aba = wb.SheetNames.find(n => ABA_FATURA.test(n.trim()));
  const linhas = XLSX.utils.sheet_to_json(wb.Sheets[aba], { header: 1, raw: false, defval: '' });

  const textoTodo = linhas.slice(0, 12).flat().map(String).join(' ');
  const situacao = (SITUACOES.find(([re]) => re.test(textoTodo)) || [null, 'desconhecida'])[1];

  // Linha do cartao: "Itau Uniclass Black Mastercard - final 4846 | ... | vencimento"
  const linhaCartao = linhas.find(l => l.some(c => /final\s+\d{4}/i.test(String(c)))) || [];
  const celulas = linhaCartao.filter(c => String(c).trim());
  const descricaoCartao = String(celulas[0] || '').trim();
  const finalCartao = (descricaoCartao.match(/final\s+(\d{4})/i) || [])[1] || 'sem-numero';

  const vencimento = paraISO(celulas[celulas.length - 1]);

  // O mes vem do vencimento, nao do nome da aba.
  //
  // O Itau nomeia a aba pelo ciclo, e o ciclo do 0442 e do 3794 fecha num mes e
  // vence no dia 1o do seguinte: a aba diz "Fatura 06-26" e o vencimento diz
  // 01/07/2026. Lendo a aba, cinco faturas caiam um mes antes de sair o dinheiro
  // e o registro se contradizia — mes_vencimento "Jun/26" ao lado de
  // data_vencimento_fatura "2026-07-01". Pior: duas faturas seguidas do mesmo
  // cartao caiam no mesmo mes e uma sobrescrevia a outra na mesclagem.
  //
  // O mes usado na dashboard e regime de caixa: conta quando o dinheiro sai da
  // conta. Isso e a data de vencimento.
  const mesVencimento = /^\d{4}-\d{2}-\d{2}$/.test(vencimento)
    ? `${MESES[parseInt(vencimento.slice(5, 7), 10) - 1]}/${vencimento.slice(2, 4)}`
    : (() => {
        const [, mm, aa] = aba.trim().match(ABA_FATURA);
        console.warn(`  ${path.basename(caminho)}: vencimento ilegível, usando o mês da aba (${aba})`);
        return `${MESES[parseInt(mm, 10) - 1]}/${aa}`;
      })();

  // Valores monetarios da linha do cartao, na ordem em que aparecem.
  // Fatura paga:          "Voce pagou R$ X de" | R$ X        -> pago e total sao o mesmo
  // Fatura paga parcial:  "Voce pagou R$ P de" | R$ T        -> P pago de T
  // Fechada ou aberta:    R$ T                               -> so o total, nada pago
  const valores = celulas.flatMap(c => (String(c).match(/R\$\s*[\d.,]+/g) || []).map(dinheiro));
  const totalFatura = valores.length ? valores[valores.length - 1] : 0;
  //
  // **So o rotulo "Fatura Paga", sozinho na linha, quer dizer quitada.** Onde
  // aparece "Voce pagou R$ P de R$ T" existem dois valores e o primeiro e o que
  // foi pago. Qualquer outro rotulo sem essa frase nao afirma pagamento nenhum,
  // e supor que houve esconde divida — que e o erro caro. Era o que acontecia
  // com "Fatura Nao Paga": caia em 'desconhecida' e, sem a frase, o importador
  // marcava a fatura inteira como paga.
  const pago = valores.length > 1 ? valores[0] : (situacao === 'paga' ? totalFatura : 0);

  // "Fatura Nao Paga" com pagamento parcial registrado e paga_parcial; sem
  // nenhum, e fatura fechada esperando pagamento. As duas a tela sabe mostrar —
  // 'nao_paga' apareceria crua, como 'desconhecida' aparecia.
  const situacaoFinal = situacao !== 'nao_paga' ? situacao
    : (pago > 0.05 ? 'paga_parcial' : 'fechada');

  const itens = linhas
    .filter(l => ehLinhaDeData(l[1]))
    .map(l => ({
      data: paraISO(l[1]),
      descricao: String(l[2]).trim(),
      parcelamento: String(l[3]).trim(),
      valor: dinheiro(l[4]),
      titularidade: String(l[6]).trim(),
      portador: String(l[7]).trim(),
      tipoCartao: String(l[8]).trim(),
      finalCartao: String(l[9]).trim().replace(/\*/g, ''),
    }));

  return { arquivo: path.basename(caminho), aba, mesVencimento, vencimento, situacao: situacaoFinal, descricaoCartao, finalCartao, totalFatura, pago, itens };
}

// ---------- a mesma fatura lida duas vezes ----------
//
// A mesclagem no fim protege contra reimportar uma fatura ja gravada, mas nao
// contra ler a mesma fatura duas vezes na mesma rodada: as duas leituras
// empilhavam seus lancamentos e o gasto do mes aparecia em dobro. Foi o que
// aconteceu com julho, agosto e setembro do 4846 — a pasta tinha duas copias do
// mesmo arquivo e cada linha entrou duas vezes.
//
// Copia repetida do mesmo arquivo se resolve sozinha: usa uma e ignora as
// outras. Versoes que divergem no conteudo, nao — qual delas vale e decisao de
// quem exportou, entao o script para e mostra a diferenca em vez de escolher.

function impressaoDigital(f) {
  return JSON.stringify([f.situacao, f.totalFatura, f.pago,
    f.itens.map(i => [i.data, i.descricao, i.valor])]);
}

function resolverRepetidas(lidas) {
  const porChave = {};
  lidas.forEach(f => {
    const chave = `${f.finalCartao}|${f.mesVencimento}`;
    (porChave[chave] = porChave[chave] || []).push(f);
  });

  const escolhidas = [], conflitos = [];
  let copiasIgnoradas = 0;

  Object.entries(porChave).forEach(([chave, versoes]) => {
    const distintas = [...new Map(versoes.map(f => [impressaoDigital(f), f])).values()];
    if (distintas.length === 1) {
      escolhidas.push(distintas[0]);
      copiasIgnoradas += versoes.length - 1;
    } else {
      conflitos.push({ chave, versoes: distintas });
    }
  });

  return { escolhidas, conflitos, copiasIgnoradas };
}

// ---------- classificação ----------
//
// Duas fontes, nesta ordem: as regras de data/regras-classificacao.json, que
// são a memória do que já foi decidido, e o que já estava gravado para a mesma
// descrição. A regra vem primeiro porque decide também a pessoa — e a pessoa
// da despesa é quem se beneficia dela, não quem passou o cartão.

const normalizar = d => d.toLowerCase().replace(/\s+/g, ' ').trim();

const ARQ_REGRAS = path.join(__dirname, '..', 'data', 'regras-classificacao.json');

function carregarRegras() {
  if (!fs.existsSync(ARQ_REGRAS)) return [];
  return (JSON.parse(fs.readFileSync(ARQ_REGRAS, 'utf8')).regras || [])
    .map(r => ({ ...r, re: new RegExp(r.padrao, 'i') }));
}

function aplicarRegra(descricao, valor, regras) {
  const alvo = normalizar(descricao);
  return regras.find(r => r.re.test(alvo)
    && (r.valor === undefined || Math.abs(valor - r.valor) < 0.01)) || null;
}

// "Iof Internacional - Hostinger.comlarnakacyp" traz no proprio nome a compra
// que o gerou. O IOF e despesa financeira — isso vem da regra —, mas a pessoa e
// a de quem comprou: e a assinatura da Benetti UP que foi paga em dolar, e
// mandar o IOF para Familia jogaria para a casa uma despesa da empresa.
//
// A regra do IOF nao define pessoa justamente para deixar este ponto decidir.
const IOF_DE_COMPRA = /^iof\s+(?:internacional|compra internacional)\s*[-–]\s*(.+)$/i;

function pessoaDaCompraQueGerou(descricao, regras) {
  const casou = String(descricao).trim().match(IOF_DE_COMPRA);
  if (!casou) return null;
  const daCompra = aplicarRegra(casou[1], undefined, regras);
  return (daCompra && daCompra.pessoa) || null;
}

// Uma pessoa cadastrada com tipo "empresa" marca o lancamento como despesa da
// empresa. As contas da Juliane ainda nao estao separadas na pratica, entao o
// mesmo extrato traz gasto da casa e da Benetti UP; sem essa marca os dois se
// somariam num total que nao significa nada.
const ARQ_CONFIG = path.join(__dirname, '..', 'data', 'configuracoes.json');

function pessoasDeEmpresa() {
  if (!fs.existsSync(ARQ_CONFIG)) return new Set();
  const cfg = JSON.parse(fs.readFileSync(ARQ_CONFIG, 'utf8'));
  return new Set((cfg.pessoas || []).filter(p => p.tipo === 'empresa').map(p => p.nome));
}

function carregarClassificacaoAtual() {
  if (!fs.existsSync(ARQUIVO)) return {};
  const atual = JSON.parse(fs.readFileSync(ARQUIVO, 'utf8'));
  const mapa = {};
  ((atual.fluxo_mensal || {}).transacoes || []).forEach(t => {
    const chave = normalizar(t.descricao);
    if (!mapa[chave]) mapa[chave] = { categoria: t.categoria, pessoa: t.pessoa };
  });
  return mapa;
}

// ---------- natureza do lançamento ----------
//
// Fatura renegociada: a Juliane parcelou o pagamento do total, e as parcelas vem
// cobradas nos meses seguintes. Elas sao dinheiro saindo da conta, mas nao sao
// consumo novo — as compras que geraram a divida ja foram contadas uma a uma na
// fatura em que aconteceram. Contar a parcela como despesa cobraria as mesmas
// compras duas vezes, e em agosto, setembro e outubro isso pesava de R$ 4 mil a
// R$ 6 mil por mes.
//
// Ficam com natureza propria: somem dos totais de gasto e do "Para Onde Vai",
// e aparecem como divida a pagar. Ja os juros, o IOF e os encargos do
// parcelamento sao custo novo de verdade, e seguem como despesa.
// O Itau abrevia o mesmo evento de varias formas — "Parc Fatura Seg" e
// "Cred Parc Fat Seguro" sao as duas pontas do mesmo parcelamento. Exigir o nome
// por extenso deixou R$ 11.417,46 de credito entrarem como estorno comum, e
// agosto fechou com consumo negativo.
// "Parc Automatico" / "Credito Parc Automatico" é o parcelamento automático da
// fatura — mesmo mecanismo dos outros, nome diferente. Sem entrar aqui, as 12
// parcelas viravam `despesa` e inflavam o mês em R$ 20.810,28 de consumo que
// não existe: as compras que geraram a dívida já foram contadas uma a uma.
// O CANCELAMENTO do parcelamento e da mesma natureza que ele, nao e estorno de
// consumo: em 21/09 o proprio Itau desfez o parcelamento automatico do Black, e
// as 12 linhas `Canc Parc De Ref Cp` (-R$ 20.810,28) e a `Canc Credito Parc Cp`
// (+R$ 9.700,82) sao as pontas dessa reversao. Caindo em `estorno`, as 12 ABATEM
// R$ 20.810,28 do gasto do mes — dinheiro que nunca foi consumo, porque as
// compras que geraram a divida ja foram contadas uma a uma. A regra existia so
// no leitor do PDF; e a sexta vez que uma regra vive num importador e falta no
// outro.
//
// `canc parcela ...` (cancelamento de parcela de COMPRA) nao casa aqui de
// proposito: "canc parc de r" exige o " de r" depois, e esse e estorno mesmo.
const DIVIDA_PARCELADA = /^(parc\s+fat|parc\s+automatic|cred\s+parc\s+fat|parcela\s+de\s+refinanciamento|credito\s+(por|de|parc)\s*\w*\s*parcelament|credito\s+parc\s+automatic|canc\s+credito\s+parc|canc\s+parc\s+de\s+r)/i;

// `Ajuste Debito` e a DEVOLUCAO de um pagamento, nao compra nenhuma. Na fatura
// do 4846 de 26/10/2026 ele vem com R$ 4.559,34 — exatamente o pagamento de
// 07/10 — e o extrato da conta prova os dois lados: o pagamento saindo em 07/10
// e voltando em 13/10. Como `despesa` ele inflaria outubro em R$ 4.559,34 de
// gasto que nao existe. `ajuste` e o que a base usa para a linha que lanca o
// outro lado de um mesmo fato, e — diferente de `pagamento` — ela CONTINUA no
// `cobrado`, que e o que mantem a tela batendo com o valor que a fatura cobra.
//
// A regra nasceu no leitor do PDF (25/10) e faltava aqui: foi o teste escrito
// naquele dia que apontou a falta, na reimportacao da mesma fatura em XLSX.
const AJUSTE_DE_FATURA = /^ajuste (d[\u00e9e]bito|cr[\u00e9e]dito)/i;

function classificarNatureza(item) {
  if (/^pagamento/i.test(item.descricao)) return 'pagamento';
  if (DIVIDA_PARCELADA.test(item.descricao)) return 'divida_parcelada';
  if (AJUSTE_DE_FATURA.test(item.descricao)) return 'ajuste';
  if (/^(canc|cancelamento|estorno)/i.test(item.descricao) || item.valor < 0) return 'estorno';
  return 'despesa';
}

// A coluna Parcelamento e a fonte primaria: "Parcela 3 de 12".
//
// Alguns lancamentos recorrentes nao usam essa coluna e trazem a parcela
// embutida na descricao — o seguro do carro aparece como
// "Tokio Marine*auto05d12sao Paulobra", que e a parcela 5 de 12. Sem ler isso,
// as 12 parcelas ficam como despesas avulsas e o compromisso que falta vencer
// nao aparece em lugar nenhum.
const PARCELA_NA_DESCRICAO = /(\d{2})d(\d{2})/i;

function lerParcelamento(texto, descricao) {
  const naColuna = texto.match(/Parcela\s+(\d+)\s+de\s+(\d+)/i);
  if (naColuna) {
    return { numero: parseInt(naColuna[1], 10), total: parseInt(naColuna[2], 10), fonte: 'coluna' };
  }

  const naDescricao = String(descricao || '').match(PARCELA_NA_DESCRICAO);
  if (naDescricao) {
    const numero = parseInt(naDescricao[1], 10);
    const total = parseInt(naDescricao[2], 10);
    // Guarda contra falso positivo: so aceita se formar um parcelamento plausivel
    if (numero >= 1 && total >= 2 && numero <= total && total <= 48) {
      return { numero, total, fonte: 'descricao' };
    }
  }
  return null;
}

// Numa cobranca recorrente a descricao muda a cada parcela. Normalizar permite
// reconhecer que sao a mesma compra.
function chaveDaCompra(t) {
  const desc = normalizar(t.descricao).replace(PARCELA_NA_DESCRICAO, 'NNdMM');
  return t.parcela_fonte === 'descricao'
    ? `recorrente|${desc}|${t.parcela_total}`          // a data varia todo mes
    : `${t.data}|${desc}|${t.parcela_total}`;          // parcelas com data unica
}

// ---------- execução ----------

const candidatos = fs.readdirSync(DIR_FATURAS)
  .filter(f => /\.xlsx$/i.test(f) && !f.startsWith('~$'))
  .map(f => path.join(DIR_FATURAS, f));

const arquivos = candidatos.filter(ehFatura);
const ignorados = candidatos.length - arquivos.length;

if (!arquivos.length) {
  console.error(`Nenhuma fatura encontrada em ${DIR_FATURAS}`);
  console.error(`(${candidatos.length} .xlsx examinados; uma fatura tem aba no formato "Fatura MM-AA")`);
  process.exit(1);
}
if (ignorados) console.log(`\n${ignorados} arquivo(s) .xlsx ignorado(s) por não serem fatura`);

const classificacao = carregarClassificacaoAtual();
const regras = carregarRegras();
const empresas = pessoasDeEmpresa();
const { escolhidas, conflitos, copiasIgnoradas } = resolverRepetidas(arquivos.map(lerFatura));

if (copiasIgnoradas) {
  console.log(`\n${copiasIgnoradas} arquivo(s) ignorado(s) por serem cópia de uma fatura já lida`);
}

if (conflitos.length) {
  console.error('\n=== FATURAS COM VERSÕES DIFERENTES NA MESMA PASTA ===\n');
  conflitos.forEach(({ chave, versoes }) => {
    console.error(`${chave} veio em ${versoes.length} versões que não batem:`);
    versoes.forEach(v => {
      const soma = v.itens.reduce((s, i) => s + i.valor, 0);
      console.error(`   ${v.situacao.padEnd(13)} ${String(v.itens.length).padStart(3)} lançamentos  ` +
        `soma R$ ${soma.toFixed(2).padStart(10)}  total R$ ${v.totalFatura.toFixed(2).padStart(10)}   ${v.arquivo}`);
    });
    console.error('');
  });
  console.error('Importar as duas somaria a mesma fatura duas vezes. Deixe na pasta');
  console.error('apenas a versão que vale e rode de novo.\n');
  process.exit(1);
}

const faturas = escolhidas
  .sort((a, b) => a.mesVencimento.slice(-2).localeCompare(b.mesVencimento.slice(-2))
                || MESES.indexOf(a.mesVencimento.split('/')[0]) - MESES.indexOf(b.mesVencimento.split('/')[0]));

let transacoes = [];
let resumo = [];
let seq = 0;

faturas.forEach(f => {
  let compras = 0, pagamentos = 0, estornos = 0, divida = 0, nParceladas = 0;
  const linhasDePagamento = [];

  f.itens.forEach(item => {
    const natureza = classificarNatureza(item);
    const parcela = lerParcelamento(item.parcelamento, item.descricao);
    const herdado = classificacao[normalizar(item.descricao)] || {};
    const regra = aplicarRegra(item.descricao, item.valor, regras);

    if (natureza === 'pagamento') { pagamentos += item.valor; linhasDePagamento.push(item.descricao); }
    else if (natureza === 'estorno') estornos += item.valor;
    else if (natureza === 'divida_parcelada') divida += item.valor;
    else compras += item.valor;
    if (parcela) nParceladas++;

    transacoes.push({
      id: `txn_${f.mesVencimento.replace('/', '')}_${String(++seq).padStart(4, '0')}`,
      data: item.data,
      tipo: item.valor >= 0 ? 'saida' : 'entrada',
      natureza,
      descricao: item.descricao,
      valor: item.valor,
      pessoa: (regra && regra.pessoa)
        || pessoaDaCompraQueGerou(item.descricao, regras)
        || herdado.pessoa
        || (/hugo/i.test(item.portador) ? 'Hugo' : 'Juliane'),

      categoria: natureza === 'divida_parcelada'
        ? 'divida_parcelada'
        : natureza === 'ajuste'
        ? 'ajuste_fatura'
        : natureza === 'pagamento'
        ? 'pagamento_fatura'
        : (regra && regra.categoria) || herdado.categoria || 'nao_classificado',
      classificado_por: regra ? 'regra' : (herdado.categoria ? 'herdado' : null),
      conta_origem: f.descricaoCartao || 'Cartão de Crédito Itaú',
      cartao_final: f.finalCartao,
      conta_destino: natureza === 'pagamento' ? 'Itaú' : 'Comerciante',
      status: 'confirmado',
      origem: 'cartao_credito_itau',
      // O mês e o vencimento vêm da própria fatura, não são deduzidos
      mes_vencimento: f.mesVencimento,
      data_vencimento_fatura: f.vencimento,
      mes_referencia: f.mesVencimento,
      fatura_origem: `${f.finalCartao}|${f.mesVencimento}`,
      fatura_situacao: f.situacao,
      eh_parcelada: !!parcela,
      parcela_numero: parcela ? parcela.numero : null,
      parcela_total: parcela ? parcela.total : null,
      descricao_parcela: parcela ? `${parcela.numero}/${parcela.total}` : null,
      parcela_fonte: parcela ? parcela.fonte : null,
      valor_total_compra: parcela ? Math.round(item.valor * parcela.total * 100) / 100 : null,
      titularidade: item.titularidade,
      portador: item.portador,
      tipo_cartao: item.tipoCartao,
      final_cartao: item.finalCartao,
      carga_id: 'faturas_itau_2026',
    });
  });

  // A parcela da fatura renegociada entra no cobrado: a fatura cobra ela de
  // fato, e sem ela o total nao fecharia e a diferenca viraria saldo anterior
  // fantasma. O que ela nao e e consumo — disso cuida a natureza.
  const doPeriodo = Math.round((compras + estornos + divida) * 100) / 100;
  // A fatura pode cobrar mais do que os lancamentos do periodo: quando a
  // anterior nao foi quitada, o saldo rola com juros e entra no total sem
  // aparecer linha a linha.
  const saldoAnterior = Math.round((f.totalFatura - doPeriodo) * 100) / 100;

  resumo.push({
    cartao: f.finalCartao,
    cartao_descricao: f.descricaoCartao,
    mes: f.mesVencimento,
    vencimento: f.vencimento,
    situacao: f.situacao,
    lancamentos: f.itens.length,
    compras: Math.round(compras * 100) / 100,
    estornos: Math.round(estornos * 100) / 100,
    pagamentos: Math.round(pagamentos * 100) / 100,
    // As linhas de pagamento desta fatura quitam a ANTERIOR — e o Itaú as nomeia.
    // É por elas que se sabe quanto entrou e a que título.
    linhas_de_pagamento: linhasDePagamento,
    // Parcela da fatura renegociada: cobrada nesta fatura, mas nao e consumo
    divida_parcelada: Math.round(divida * 100) / 100,
    // Lancamentos do proprio periodo
    cobrado: doPeriodo,
    // Total que a fatura cobra, incluindo saldo que rolou
    total_fatura: f.totalFatura,
    saldo_anterior: Math.abs(saldoAnterior) > 0.05 ? saldoAnterior : 0,
    pago: f.pago,
    em_aberto: Math.round((f.totalFatura - f.pago) * 100) / 100,
    parceladas: nParceladas,
  });
});

// **A situacao tem de seguir o pagamento corrigido, nos DOIS sentidos.**
//
// A correcao abaixo so sabia subir de 'paga' para 'paga_parcial'. Faltava o
// outro lado: quando a fatura seguinte prova que NADA foi pago, o rotulo
// "paga_parcial" fica mentindo igual — uma fatura marcada "parcialmente paga"
// com R$ 0,00 pago. E o mesmo erro que o rotulo "Fatura Paga" ja cometia, so
// que um degrau abaixo, e ele subestima o alarme em vez de aumenta-lo.
//
// Quem decide e o `pago`. 'aberta' e 'parcelada' ficam intactas de proposito:
// ciclo em aberto nao e fatura fechada esperando pagamento, e fatura quitada
// por parcelamento tem o resto cobrado em parcelas do outro lado.
function situacaoPeloPago(r) {
  if (r.situacao === 'aberta' || r.situacao === 'parcelada') return r.situacao;
  if (r.pago > r.total_fatura - 0.05) return 'paga';
  if (r.pago > 0.05) return 'paga_parcial';
  return 'fechada';
}

// ---------- quanto foi REALMENTE pago em cada fatura ----------
//
// O XLSX escreve só um rótulo: "Fatura Paga - Agosto/2026". Sem valor. O
// importador traduzia isso como "paga integralmente" — e está errado, como as
// faturas do Black provaram: agosto está rotulada "Paga" e recebeu **R$
// 1.066,72** de R$ 10.667,16; os outros R$ 9.600,44 rolaram para setembro.
// Julho, também rotulada "Paga", recebeu R$ 2.252,37 de R$ 6.917,01. O rótulo
// quer dizer "esta fatura já não é a atual", não "foi quitada".
//
// Quem sabe quanto foi pago é a fatura SEGUINTE: o que ela traz como saldo
// anterior é exatamente o que não foi pago. A identidade
//
//     pago desta = total desta − saldo anterior da seguinte
//
// é conferível, e é ela que manda aqui. Onde não existe a fatura seguinte
// (a mais recente de cada cartão), o rótulo continua valendo — não há outra
// fonte — e o resumo diz que esse número veio do rótulo.
//
// **Roda sobre o conjunto DEPOIS da mesclagem, nunca só sobre o lote recém-lido.**
// Rodando antes, ela só alcançava fatura cujo arquivo veio nesta importação — e
// a pasta não tem todos os meses. Quatro faturas gravadas declaravam pago maior
// do que a seguinte prova (3794 Jul/26, 4846 Mar, Abr e Jun/26, R$ 10.602,47 no
// total) e nenhuma importação futura as alcançaria. É a mesma lição do
// `--reclassificar` no extrato: regra nova precisa chegar ao que já está
// gravado, senão ela vale só para o que ainda vai chegar.
//
// **Só vale para o Itaú.** No Bradesco o `saldo_anterior` é o total da fatura
// anterior, paga ou não — o pagamento vem como linha negativa dentro da
// seguinte (documentado em 23/12 e 24/12). A identidade
// `pago = total − saldo anterior da seguinte` não significa nada lá, e aplicá-la
// daria 17 "divergências" falsas e, no dia em que uma delas passasse pela
// conferência, corromperia o pagamento de uma fatura correta.
//
// Quais cartões são do Itaú sai do próprio dado — a origem dos lançamentos —
// e não de "Itau" aparecer no nome do cartão: cartão novo com outro rótulo
// ficaria de fora em silêncio.
function conferirPagamentos(resumo, cartoesDoItau) {
  const porCartao = {};
  resumo.filter(r => cartoesDoItau.has(r.cartao))
    .forEach(r => (porCartao[r.cartao] = porCartao[r.cartao] || []).push(r));
  const corrigidas = [], aConferir = [], quitadasPorParcelamento = [], semAcordo = [];

  Object.values(porCartao).forEach(fs => {
    fs.sort((a, b) => String(a.vencimento).localeCompare(String(b.vencimento)));
    fs.forEach((r, i) => {
      const seguinte = fs[i + 1];
      if (!seguinte) { r.pago_fonte = 'rótulo da fatura (não há fatura seguinte para conferir)'; return; }
      const pagoReal = Math.round((r.total_fatura - (seguinte.saldo_anterior || 0)) * 100) / 100;
      if (pagoReal < -0.05) return;                    // saldo negativo: crédito, não pagamento
      if (Math.abs(pagoReal - r.pago) <= 0.05) {
        r.pago_fonte = 'saldo anterior da fatura seguinte';
        return;
      }

      // **Fatura quitada por parcelamento não ficou em aberto.** O saldo que
      // rola para a seguinte é, nesse caso, a dívida refinanciada — ela virou
      // parcela e as parcelas são cobradas uma a uma nas faturas seguintes.
      // Baixar o `pago` aqui abriria, no cartão, um buraco do tamanho da dívida
      // que já está sendo cobrada do outro lado: dupla contagem.
      //
      // O Itaú nomeia a linha: quem quita por parcelamento aparece como
      // "Pagamento Parcelamento Fatura", não como "Pagamento Debito Minimo".
      // É documento, não aritmética — e a aritmética aqui não distingue os dois
      // casos, porque os dois deixam saldo na fatura seguinte.
      const porParcelamento = (seguinte.linhas_de_pagamento || [])
        .some(d => /parcelamento/i.test(d));
      if (porParcelamento) {
        // Não ficar em aberto é diferente de ter sido pago. A versão anterior
        // se abstinha por inteiro e deixava `pago = total` — o que protege
        // contra a dupla contagem, mas afirma que saiu da conta um dinheiro que
        // não saiu: no 0442 de Set/26, R$ 1.382,94 onde saíram R$ 131,38 de
        // entrada. Isso inflava o KPI "Pago em <ano>".
        //
        // A dívida refinanciada tem campo próprio desde 09/09
        // (`financiado_em_parcelas`), criado exatamente para isto, e a
        // identidade da fatura é `em_aberto = total − pago − financiado`. Com o
        // rateio registrado, `em_aberto` continua zero — a dupla contagem
        // segue impedida — e os dois números passam a dizer a verdade: quanto
        // saiu da conta e quanto mudou de lugar.
        //
        // A própria mensagem desta lista já afirmava isso ("o saldo que rolou
        // virou parcela"); o que faltava era gravar.
        quitadasPorParcelamento.push({ cartao: r.cartao, mes: r.mes, rotulo: r.pago, seguinte: pagoReal });
        r.financiado_em_parcelas = Math.round((r.total_fatura - pagoReal) * 100) / 100;
        r.pago = pagoReal;
        r.pago_fonte = 'entrada do parcelamento (total − saldo anterior da seguinte)';
        r.em_aberto = 0;
        r.situacao = 'parcelada';
        return;
      }

      // **A fatura seguinte tem de concordar consigo mesma.** O saldo anterior
      // dela é uma dedução (total − lançamentos do período); as linhas de
      // pagamento são o que o banco imprimiu. Onde as duas leituras divergem,
      // uma delas está errada e não dá para saber qual — então nada é corrigido
      // e a divergência aparece.
      const pagoImpresso = Math.round(Math.abs(seguinte.pagamentos || 0) * 100) / 100;
      if (Math.abs(pagoImpresso - pagoReal) > 0.05) {
        semAcordo.push({ cartao: r.cartao, mes: r.mes, porSaldo: pagoReal, porLinha: pagoImpresso });
        return;
      }

      // **Só corrige para BAIXO.** Rótulo dizendo "paga" onde a seguinte prova
      // que sobrou saldo é erro certo, e esconde dívida — essa é a correção que
      // importa. Já o caminho contrário (a seguinte trazer MENOS saldo do que o
      // rótulo sugeria) não prova pagamento: crédito, estorno e cancelamento de
      // parcelamento também reduzem o saldo que rola, e numa fatura que sequer
      // venceu isso é quase sempre o caso. Marcar como "pago" o que pode ser
      // crédito inventaria um pagamento — então fica anotado para conferir.
      if (pagoReal < r.pago) {
        corrigidas.push({ cartao: r.cartao, mes: r.mes, de: r.pago, para: pagoReal, situacao: r.situacao });
        r.pago = pagoReal;
        r.pago_fonte = 'saldo anterior da fatura seguinte';
        r.em_aberto = Math.round((r.total_fatura - pagoReal) * 100) / 100;
        r.situacao = situacaoPeloPago(r);
      } else {
        // O número que fica é o do rótulo, então é isso que `pago_fonte` tem de
        // dizer — anotar "saldo anterior da fatura seguinte" aqui daria ao valor
        // uma procedência que ele não tem.
        r.pago_fonte = 'rótulo da fatura (a seguinte sugere mais, ver aviso)';
        aConferir.push({ cartao: r.cartao, mes: r.mes, rotulo: r.pago, seguinte: pagoReal });
      }
    });
  });

  if (quitadasPorParcelamento.length) {
    console.log(`\n${quitadasPorParcelamento.length} fatura(s) quitada(s) por parcelamento — entrada e dívida refinanciada separadas:`);
    quitadasPorParcelamento.forEach(c => console.log(
      `   ${c.cartao} ${c.mes}: entrada R$ ${c.seguinte.toFixed(2)} · `
      + `R$ ${(c.rotulo - c.seguinte).toFixed(2)} viraram parcela, não ficaram em aberto`));
  }

  if (semAcordo.length) {
    console.log(`\n${semAcordo.length} fatura(s) em que as duas leituras do pagamento divergem — nada corrigido:`);
    semAcordo.forEach(c => console.log(
      `   ${c.cartao} ${c.mes}: pelo saldo da seguinte R$ ${c.porSaldo.toFixed(2)}, pela linha de pagamento dela R$ ${c.porLinha.toFixed(2)}`));
  }

  if (aConferir.length) {
    console.log(`\n${aConferir.length} fatura(s) em que a seguinte traz MENOS saldo do que o rótulo sugere —`);
    console.log('   não corrigido, porque crédito e cancelamento também reduzem saldo:');
    aConferir.forEach(c => console.log(
      `   ${c.cartao} ${c.mes}: rótulo indica R$ ${c.rotulo.toFixed(2)} pago, a seguinte sugeriria R$ ${c.seguinte.toFixed(2)}`));
  }

  if (corrigidas.length) {
    console.log(`\nPagamento corrigido pela fatura seguinte em ${corrigidas.length} fatura(s):`);
    corrigidas.forEach(c => console.log(
      `   ${c.cartao} ${c.mes}: rótulo dizia R$ ${c.de.toFixed(2)} pago, a fatura seguinte prova R$ ${c.para.toFixed(2)}` +
      (c.situacao === 'paga' ? '  (estava marcada "paga")' : '')));
  }
}

// ---------- ambito: pessoal ou empresa ----------

transacoes.forEach(t => { t.ambito = empresas.has(t.pessoa) ? 'empresa' : 'pessoal'; });

// ---------- vincular parcelas da mesma compra ----------
//
// A mesma compra parcelada aparece em varias faturas, sempre com a data e o
// valor de parcela originais. Isso identifica a compra atraves das faturas.
//
// Roda sobre o conjunto inteiro depois da mesclagem, nunca so sobre o lote
// recem-lido: importando fatura por fatura, cada parcela formaria sozinha uma
// "compra" de uma parcela so, sem enxergar as irmas ja gravadas.

// O mesmo estabelecimento vem ora com a cidade, ora sem: "Magic Kids" numa
// fatura e "Magic Kids        Jundiai       Br" na seguinte. Pela descricao as
// duas viram compras diferentes, e o parcelamento aparece partido ao meio.
//
// Fundir so quando tudo mais coincide — mesma data de compra, mesmo numero de
// parcelas, mesmo valor — e uma descricao e prefixo da outra. Duas compras
// distintas que casem nos tres numeros ainda ficam separadas se o nome divergir
// no meio.
function fundirVariacoesDeNome(grupos) {
  const porNumeros = {};
  Object.entries(grupos).forEach(([chave, ps]) => {
    if (ps[0].parcela_fonte === 'descricao') return;   // recorrente: a data varia
    const k = `${ps[0].data}|${ps[0].parcela_total}|${ps[0].valor.toFixed(2)}`;
    (porNumeros[k] = porNumeros[k] || []).push(chave);
  });

  let fundidos = 0;
  Object.values(porNumeros).filter(cs => cs.length > 1).forEach(chaves => {
    const nome = c => normalizar(grupos[c][0].descricao);
    const base = chaves.reduce((a, b) => (nome(a).length <= nome(b).length ? a : b));
    const juntar = chaves.filter(c => c === base || nome(c).startsWith(nome(base)));
    if (juntar.length < 2) return;

    const destino = juntar.reduce((a, b) => (grupos[a].length >= grupos[b].length ? a : b));
    juntar.filter(c => c !== destino).forEach(c => {
      grupos[destino].push(...grupos[c]);
      delete grupos[c];
      fundidos++;
    });
  });
  return fundidos;
}

function vincularParcelas(todas) {
  const porCompra = {};
  todas.filter(t => t.eh_parcelada).forEach(t => {
    (porCompra[chaveDaCompra(t)] = porCompra[chaveDaCompra(t)] || []).push(t);
  });

  fundirVariacoesDeNome(porCompra);

  Object.values(porCompra).forEach(parcelas => {
    parcelas.sort((a, b) => a.parcela_numero - b.parcela_numero);
    const idCompra = `compra_${parcelas[0].id}`;
    const completa = parcelas.length === parcelas[0].parcela_total;
    // Com o parcelamento inteiro a vista, o total e a soma real das parcelas —
    // a ultima costuma trazer alguns centavos de ajuste. Sem ele, o total e uma
    // estimativa a partir do valor da parcela.
    const valorTotal = completa
      ? Math.round(parcelas.reduce((acc, p) => acc + p.valor, 0) * 100) / 100
      : Math.round(parcelas[0].valor * parcelas[0].parcela_total * 100) / 100;
    parcelas.forEach(p => {
      p.id_compra = idCompra;
      p.data_compra_original = p.data;
      p.valor_total_compra = valorTotal;
      p.valor_total_exato = completa;
      // Parcelas que caem fora das faturas importadas: as anteriores a primeira
      // e as posteriores a ultima.
      p.parcelas_no_periodo = parcelas.length;
    });
  });

  return Object.keys(porCompra).length;
}

const porCompra = {};
transacoes.filter(t => t.eh_parcelada).forEach(t => {
  (porCompra[chaveDaCompra(t)] = porCompra[chaveDaCompra(t)] || []).push(t);
});

const comprasParceladas = Object.keys(porCompra).length;

// ---------- relatório ----------

console.log(`\n=== IMPORTAÇÃO DAS FATURAS ${aplicar ? '(APLICADA)' : '(SIMULAÇÃO)'} ===\n`);
console.log('Cartão  Fatura   Vencimento   Situação       Lanç.   Do período   Saldo ant.   Total fatura         Pago    Em aberto');
console.log('-'.repeat(122));
resumo.forEach(r => {
  console.log(
    `${r.cartao.padEnd(7)} ${r.mes.padEnd(8)} ${r.vencimento.split('-').reverse().join('/')}   ` +
    `${r.situacao.padEnd(13)} ${String(r.lancamentos).padStart(5)}  ` +
    `${r.cobrado.toFixed(2).padStart(11)}  ${(r.saldo_anterior || 0).toFixed(2).padStart(11)}  ` +
    `${r.total_fatura.toFixed(2).padStart(12)} ${r.pago.toFixed(2).padStart(12)} ${r.em_aberto.toFixed(2).padStart(12)}`
  );
});
console.log('-'.repeat(122));

const totalCobrado = resumo.reduce((s, r) => s + r.cobrado, 0);
const comSaldo = resumo.filter(r => r.saldo_anterior > 0.05);
const emAberto = resumo.filter(r => r.em_aberto > 0.05);
const totalPagamentos = resumo.reduce((s, r) => s + r.pagamentos, 0);
console.log(`Total de lançamentos: ${transacoes.length}`);
console.log(`Compras parceladas distintas: ${comprasParceladas}`);
console.log(`Classificados por regra: ${transacoes.filter(t => t.classificado_por === 'regra').length} (${regras.length} regras ativas)`);
const porDescricao = transacoes.filter(t => t.parcela_fonte === 'descricao');
if (porDescricao.length) {
  console.log(`Parcelas lidas da descrição (sem coluna Parcelamento): ${porDescricao.length}`);
  [...new Set(porDescricao.map(t => t.descricao.replace(PARCELA_NA_DESCRICAO, 'NNdMM')))]
    .forEach(d => console.log(`   ${d}`));
}
console.log(`Total cobrado ${resumo.length === 1 ? 'nesta fatura' : `nas ${resumo.length} faturas`}: R$ ${totalCobrado.toFixed(2)}`);
console.log(`Pagamentos registrados: R$ ${totalPagamentos.toFixed(2)} (não são despesa)`);
if (comSaldo.length) {
  console.log(`\nFaturas com saldo rolado da anterior (rotativo):`);
  comSaldo.forEach(r => console.log(`   ${r.mes}: R$ ${r.saldo_anterior.toFixed(2)} veio da fatura anterior`));
}
if (emAberto.length) {
  console.log(`\nEm aberto:`);
  emAberto.forEach(r => console.log(`   ${r.mes} (${r.situacao}): R$ ${r.em_aberto.toFixed(2)} de R$ ${r.total_fatura.toFixed(2)}`));
}

const semCategoria = transacoes.filter(t => t.categoria === 'nao_classificado' && t.natureza === 'despesa').length;
if (semCategoria) console.log(`\nSem categoria herdada: ${semCategoria} lançamentos`);

// ---------- fatura fora do ano da dashboard ----------
//
// A dashboard so enxerga os anos abaixo (seletor de ano em public/index.html). Fatura de
// Jan/27 gravada aqui criaria um mes que nenhuma tela mostra: invisivel, e
// somando por fora — foi exatamente o que os R$ 157,80 da Claro agendada para
// 05/01/2027 fizeram com o seletor de ambito. Numa fatura de cartao o estrago
// seria de outra ordem de grandeza.
//
// **Mas ela e lida e usada assim mesmo**, e isso e de proposito: a fatura
// seguinte e quem prova quanto foi pago na anterior (o bloco acima), entao a de
// Jan/27 e evidencia sobre Dez/26 mesmo sem poder ser mostrada. O corte e so na
// hora de gravar, depois de a conferencia ja ter aproveitado o que ela diz.
// Lista, e nao um ano so, desde que a dashboard ganhou seletor de ano (23/12).
// O filtro fica de pe: alem do escopo, ele e a guarda contra vencimento absurdo.
const ANOS_DA_DASHBOARD = ['26', '27'];
const foraDoAno = resumo.filter(r => !ANOS_DA_DASHBOARD.includes(r.mes.split('/')[1]));
if (foraDoAno.length) {
  const chaves = new Set(foraDoAno.map(r => `${r.cartao}|${r.mes}`));
  const lancDeFora = transacoes.filter(t => chaves.has(`${t.cartao_final}|${t.mes_vencimento}`));
  resumo = resumo.filter(r => !chaves.has(`${r.cartao}|${r.mes}`));
  transacoes = transacoes.filter(t => !chaves.has(`${t.cartao_final}|${t.mes_vencimento}`));

  console.log(`\n${foraDoAno.length} fatura(s) fora de ${ANOS_DA_DASHBOARD.map(a => '20' + a).join('/')} ficaram de fora — a dashboard não enxerga esse ano:`);
  foraDoAno.forEach(r => console.log(
    `   ${r.cartao} ${r.mes}  vence ${String(r.vencimento).split('-').reverse().join('/')}  ` +
    `R$ ${r.total_fatura.toFixed(2).padStart(10)}  (${r.lancamentos} lançamentos, ${r.situacao})`));
  console.log(`   ${lancDeFora.length} lançamento(s) não foram gravados.`);
  console.log('   O que elas dizem sobre Dez/26 já foi aproveitado na conferência do pagamento.');
  console.log('   Reimporte estes arquivos quando a dashboard abrir o ano seguinte.');
}

// ---------- mesclagem ----------
//
// A importacao e incremental: substitui apenas as faturas presentes nos
// arquivos lidos e preserva as demais. Assim da para mandar uma fatura nova
// sem precisar reenviar as anteriores. Com --substituir-tudo, descarta o que
// havia antes e fica so com o que foi lido agora.

const substituirTudo = process.argv.includes('--substituir-tudo');
const base = fs.existsSync(ARQUIVO) ? JSON.parse(fs.readFileSync(ARQUIVO, 'utf8')) : {};
const anteriores = (base.fluxo_mensal || {}).transacoes || [];
// A chave e cartao + mes: dois cartoes tem fatura do mesmo mes, e uma nao
// pode sobrescrever a outra.
const faturasImportadas = new Set(faturas.map(f => `${f.finalCartao}|${f.mesVencimento}`));
const chaveDe = t => `${t.cartao_final || '4846'}|${t.mes_vencimento}`;

// Este script so manda no que veio de fatura. Holerite e qualquer outra origem
// ficam de pe ate com --substituir-tudo: sem isso, um lancamento de folha de
// marco herdaria a chave "4846|Mar/26" pelo padrao do cartao e sumiria ao
// reimportar a fatura daquele mes.
const daFatura = t => (t.origem || '').startsWith('cartao_credito');
const deOutraOrigem = anteriores.filter(t => !daFatura(t));

const preservadas = substituirTudo
  ? deOutraOrigem
  : anteriores.filter(t => !daFatura(t) || !faturasImportadas.has(chaveDe(t)));

const substituidas = anteriores.length - preservadas.length;
const finais = [...preservadas, ...transacoes].sort((a, b) => {
  const ia = MESES.indexOf(a.mes_vencimento.split('/')[0]) + 12 * +a.mes_vencimento.split('/')[1];
  const ib = MESES.indexOf(b.mes_vencimento.split('/')[0]) + 12 * +b.mes_vencimento.split('/')[1];
  return ia - ib || a.data.localeCompare(b.data);
});

// So agora da para ligar as parcelas: e aqui que as recem-lidas encontram as
// irmas que ja estavam gravadas.
// **Só as parcelas das faturas do Itaú.** `vincularParcelas` reescreve
// `id_compra`, e rodá-la sobre `finais` inteiro fazia este importador decidir o
// agrupamento de compra parcelada do Bradesco (65 lançamentos) e do extrato
// (12) — fontes que têm importador próprio e regra própria. Numa reimportação
// isso partiu em duas a compra de 4x do cartão Amazon de Jan/27: a parcela 3/4
// vem com a descrição cortada ("AMAZON BR *Amazon BR Sa") e caiu num id_compra
// diferente do das parcelas 1/4 e 2/4. O teste de 21/09, escrito exatamente
// para esse defeito, acusou.
//
// É a mesma lição que este projeto repete: regra que vive no importador errado.
const comprasLigadas = vincularParcelas(finais.filter(t => t.origem === 'cartao_credito_itau'));
if (preservadas.length) {
  console.log(`\nParcelamentos religados com o que já estava gravado: ${comprasLigadas} compras`);
}

// Cabecalhos: os das faturas lidas agora substituem os antigos de mesmo mes.
// Com --substituir-tudo os antigos vao junto com os lancamentos — mante-los
// deixaria na aba Cartao & Faturas fatura sem nenhum lancamento por tras.
const resumoAnterior = substituirTudo
  ? []
  : (base.faturas_cartao || []).filter(f => !faturasImportadas.has(`${f.cartao || '4846'}|${f.mes}`));
const resumoFinal = [...resumoAnterior, ...resumo].sort((a, b) => {
  const ia = MESES.indexOf(a.mes.split('/')[0]) + 12 * +a.mes.split('/')[1];
  const ib = MESES.indexOf(b.mes.split('/')[0]) + 12 * +b.mes.split('/')[1];
  return (a.cartao || '').localeCompare(b.cartao || '') || ia - ib;
});

if (preservadas.length || substituidas) {
  const cartoesDoItau = new Set(finais
    .filter(t => t.origem === 'cartao_credito_itau' && t.fatura_origem)
    .map(t => String(t.fatura_origem).split('|')[0]));
  conferirPagamentos(resumoFinal, cartoesDoItau);

  console.log(`\nMesclagem: ${substituidas} lançamentos substituídos, ${preservadas.length} preservados de outras faturas`);
  console.log(`Total após a mesclagem: ${finais.length} lançamentos em ${resumoFinal.length} faturas`);
}

if (aplicar) {
  base.fluxo_mensal = { ...(base.fluxo_mensal || {}), transacoes: finais };
  base.faturas_cartao = resumoFinal;
  fs.writeFileSync(ARQUIVO, JSON.stringify(base, null, 2), 'utf8');
  console.log(`\n✅ Gravado em ${ARQUIVO}\n`);
} else {
  console.log('\nRode com --aplicar para gravar.\n');
}
