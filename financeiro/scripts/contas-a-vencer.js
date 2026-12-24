#!/usr/bin/env node
//
// O que vence agora — versão de linha de comando do bloco de vencimentos do
// Painel, para a rotina de alerta no celular poder responder sem abrir a tela.
//
// Só leitura: não grava nada, em lugar nenhum.
//
//   node scripts/contas-a-vencer.js [--dias 3] [--hoje 2026-09-15]
//
// As regras são as mesmas da dashboard, e é de propósito que sejam:
//   - fatura de cartão com pagamento parado não entra no que ela tem de pagar,
//     mas nunca some da tela — sai num bloco à parte;
//   - conta cadastrada que a Benetti UP paga aparece para ser lembrada e fica
//     fora do total do caixa dela;
//   - conta recorrente que ainda não virou lançamento entra pela mediana do
//     histórico, sempre marcada como previsão;
//   - nada é dado como atrasado enquanto o extrato daquele mês estiver
//     incompleto ou não alcançar a data — falta de arquivo não é falta de
//     pagamento, e acusar errado é o jeito mais rápido de ela parar de
//     confiar no alerta.

const fs = require('fs');
const path = require('path');

const DIR = path.join(__dirname, '..', 'data');
const dados = JSON.parse(fs.readFileSync(path.join(DIR, 'financeiro.json'), 'utf8'));
const config = JSON.parse(fs.readFileSync(path.join(DIR, 'configuracoes.json'), 'utf8'));

const MES_ORDEM = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'];

const arg = (nome, padrao) => {
  const i = process.argv.indexOf('--' + nome);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : padrao;
};

const JANELA = parseInt(arg('dias', '3'), 10);
const HOJE = arg('hoje', new Date().toISOString().slice(0, 10));
const limite = new Date(HOJE + 'T00:00:00');
limite.setDate(limite.getDate() + JANELA);
const LIMITE = limite.toISOString().slice(0, 10);

const brl = v => 'R$ ' + v.toFixed(2).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '.');
const transacoes = (dados.fluxo_mensal || {}).transacoes || [];
const faturas = dados.faturas_cartao || [];
// **Este script nao tem escopo de ano, e isso e de proposito.**
//
// Ele existe para responder "o que vence nos proximos N dias", e a janela ja
// limita isso sozinha -- uma janela de 30/12 alcanca janeiro, e filtrar por ano
// esconderia dela justamente as contas que estao chegando. O historico das
// recorrentes, pelo mesmo motivo, atravessa o ano: capado ao ano corrente, em
// 1o de janeiro toda conta ficaria com um mes de historico, abaixo do piso de
// 3, e o alerta pararia de projetar tudo sem dizer nada.
//
// (Havia aqui um filtro de ano fixo em 26, herdado de quando a dashboard cobria
// um ano so. Ele nao chegou a esconder nada porque 2027 nunca foi gravado --
// mas dispararia sozinho na virada.)
const veioDoCartao = t => (t.origem || '').startsWith('cartao_credito');
const ehPagamentoDeCartaoNoExtrato = t =>
  t.origem === 'extrato_itau' &&
  (/^Cart[ãa]o\s/i.test(t.descricao || '') ||
   /bradescard/i.test((t.descricao || '') + ' ' + (t.descricao_original || '')));

const pagamentoSuspenso = cartao =>
  (config.cartoes || []).some(c => c.final === cartao && c.pagamento_suspenso);

// **Cartão virtual é cobrado na fatura do cartão que o gerou.** O 3711 é o
// virtual que a Juliane gerou no app do Bradesco para comprar online; ele roda
// junto com o 3987 e o banco cobra os dois no MESMO documento, com um
// vencimento e um débito. Mandar duas linhas para o celular pediria dois
// pagamentos onde existe um. A leitura continua por número — é o subtotal de
// cada bloco que diz de quem é a compra —, o que se junta é a cobrança.
const cartaoDeCobranca = cartao =>
  ((config.cartoes || []).find(c => c.final === cartao) || {}).agrupa_cobranca_com || cartao;

// **O saldo que rola nao pode ser cobrado duas vezes, e aqui ele estava sendo.**
//
// Fatura nao quitada nao desaparece: o que sobra vira o `saldo_anterior` da
// seguinte e e cobrado de novo, dentro do total dela. A tela desconta isso desde
// 22/09 (`emAbertoQueNaoRolou`); este script nunca aprendeu, e somava o
// `em_aberto` cru de toda fatura da janela.
//
// So aparecia quando a janela cruza um mes, que e rotina: em 28/11 com 5 dias o
// alerta dizia "pagamento parado R$ 74.957,39" listando o Azul de Nov/26
// (R$ 23.430,98) E o de Dez/26 (R$ 28.838,99) -- e o saldo anterior deste e
// exatamente aquele. O numero honesto e R$ 51.526,41. E o alerta e o pior lugar
// possivel para esse erro: chega no telefone dela antes de decidir o que pagar.
//
// E o minimo entre os dois, nao o valor cheio: se a seguinte trouxe MENOS, a
// diferenca ainda e divida e continua aparecendo em vez de sumir.
//
// **Quem carrega o saldo e o DOCUMENTO, nao o numero do cartao.** O Bradesco
// cobra 3987, 3711 e 8960 na mesma fatura e imprime o saldo anterior do grupo
// dentro do bloco de um deles. Olhando so pelo numero, o 3711 de Dez/26
// (R$ 30,38) nao era descontado e aparecia nos dois anos. Mesma licao de 23/09.
// O desconto e proporcional a parte desta fatura no aberto do grupo naquele mes.
const emAbertoQueNaoRolou = f => {
  const aberto = Math.max(0, f.em_aberto || 0);
  if (aberto <= 0.05) return 0;
  const grupo = cartaoDeCobranca(f.cartao);
  const adiante = faturas
    .filter(o => cartaoDeCobranca(o.cartao) === grupo && String(o.vencimento) > String(f.vencimento));
  if (!adiante.length) return aberto;
  const proximo = adiante.map(o => String(o.vencimento)).sort()[0];
  const carregado = adiante.filter(o => String(o.vencimento) === proximo)
    .reduce((s, o) => s + Math.max(0, o.saldo_anterior || 0), 0);
  const abertoDoGrupo = faturas
    .filter(o => cartaoDeCobranca(o.cartao) === grupo && String(o.vencimento) === String(f.vencimento))
    .reduce((s, o) => s + Math.max(0, o.em_aberto || 0), 0);
  const minhaParte = abertoDoGrupo > 0 ? aberto / abertoDoGrupo : 1;
  const resto = Math.round((aberto - Math.min(aberto, carregado * minhaParte)) * 100) / 100;
  return resto > 0.05 ? resto : 0;
};

// A fatura cujo saldo ja rolou inteiro para a seguinte nao e uma conta a parte:
// a divida esta la, maior, dentro da proxima. Fica de fora da lista -- e nao
// some da tela, porque e a seguinte que a mostra.
const jaRolouInteira = f => (f.em_aberto || 0) > 0.05 && emAbertoQueNaoRolou(f) <= 0.05;

const faturasDeCobranca = lista => {
  const grupos = new Map();
  lista.forEach(f => {
    const cart = cartaoDeCobranca(f.cartao);
    const chave = `${cart}|${f.mes}`;
    let g = grupos.get(chave);
    if (!g) {
      g = { ...f, cartao: cart, cartoes: [],
            total_fatura: 0, pago: 0, em_aberto: 0 };
      grupos.set(chave, g);
    }
    g.cartoes.push(f.cartao);
    g.total_fatura += f.total_fatura || 0;
    g.pago         += f.pago || 0;
    g.em_aberto    += Math.max(0, f.em_aberto || 0);
    if (f.vencimento && (!g.vencimento || f.vencimento < g.vencimento)) g.vencimento = f.vencimento;
  });
  return [...grupos.values()].map(g => {
    if (g.cartoes.length > 1) {
      const virtuais = g.cartoes.filter(c => c !== g.cartao);
      const desc = ((config.cartoes || []).find(c => c.final === g.cartao) || {}).descricao || ('cartão ' + g.cartao);
      g.cartao_descricao = `${desc} (com o virtual ${virtuais.join(', ')})`;
    }
    return g;
  });
};

// A marca do mês foi gravada por NÚMERO antes de as duas virarem uma cobrança
// só. Reescrever a chave apagaria decisão dela, então a marca antiga de
// qualquer número cobrado nesta fatura continua valendo.
const decisaoDaFatura = f => {
  const itens = planoDoMes(f.mes).itens || {};
  const chaves = [`fatura|${f.cartao}|${f.mes}`,
                  ...(f.cartoes || []).map(c => `fatura|${c}|${f.mes}`)];
  const marcada = chaves.find(k => itens[k]);
  if (marcada) return itens[marcada];
  return pagamentoSuspenso(f.cartao) ? 'adiar' : 'pagar';
};

// O plano do mês é o que a Juliane decidiu para ESTE mês: destas contas, quais
// cabem no dinheiro que ela tem. Vale mais que o flag permanente do cartão —
// é assim que ela retoma um cartão num mês sem desfazer a decisão geral.
//
// Sem ler isto, o alerta cobrava no celular conta que ela já tinha decidido
// adiar (a escola, o condomínio, o IPTU de Set/26) como se fosse esquecimento,
// e ao mesmo tempo dava como "pagamento parado" as três faturas que ela tinha
// marcado para pagar.
// Conta que se repetiu por meses e que a Juliane parou de pagar de vez. O
// histórico não sabe que algo acabou, então sem isto a mediana continuaria
// prometendo a oferta da igreja e a manicure para sempre. Não é o mesmo que
// fatura parada: ali a obrigação continua e o saldo cresce; aqui não há mais
// obrigação nenhuma, e por isso o valor não aparece em bloco separado.
const encerradaAntesDe = (chave, data) => {
  const r = (config.recorrentes_encerradas || []).find(x => x.chave === chave);
  return !!r && (!r.encerrada_em || data >= r.encerrada_em);
};

const planoDoMes = mes => (dados.plano_do_mes || {})[mes] || { orcamento: null, itens: {} };
const decisaoDoItem = (mes, chave, suspensoPorPadrao) =>
  planoDoMes(mes).itens[chave] || (suspensoPorPadrao ? 'adiar' : 'pagar');
const mesDaData = d => `${MES_ORDEM[+d.slice(5, 7) - 1]}/${d.slice(2, 4)}`;

// Descarta a data que o Itaú cola no fim da descrição ("PIX TRANSF
// ASSOCIA25/01"), mas preserva os outros dígitos: sem isso, "PAG TIT INT 299",
// "PAG TIT INT 364" e "PAG TIT INT 001" viravam um perfil só.
const CHAVE_RECORRENTE = d => String(d || '')
  .toLowerCase().replace(/\d{2}\/\d{2}\s*$/, ' ').replace(/[^a-zà-ú0-9 ]/gi, ' ')
  .replace(/\s+/g, ' ').trim();

const mediana = v => {
  if (!v.length) return 0;
  const o = [...v].sort((a, b) => a - b), m = Math.floor(o.length / 2);
  return o.length % 2 ? o[m] : (o[m - 1] + o[m]) / 2;
};

// A conta PJ da Benetti UP é outro caixa: as saídas dela não saem da conta da
// Juliane. Mesmo princípio da fatura que a empresa quita.
const ORIGENS_DE_OUTRO_CAIXA = ['extrato_nubank_pj', 'extrato_mercado_pago'];
const saiDoCaixaDela = t => !ORIGENS_DE_OUTRO_CAIXA.includes(t.origem);

const saidasForaDoCartaoDoMes = mes => transacoes
  .filter(t => t.mes_vencimento === mes
            && t.origem !== 'holerite_elektro' && !veioDoCartao(t)
            && !ehPagamentoDeCartaoNoExtrato(t) && saiDoCaixaDela(t) && t.valor > 0
            && (t.natureza === 'despesa' || t.natureza === 'divida_parcelada'));

// **Conta paga por outro caixa continua sendo prova de que foi paga.** O mesmo
// filtro acima, sem o `saiDoCaixaDela`: a conta PJ da Benetti UP fica fora dos
// totais porque o dinheiro não saiu do salário dela, mas quem quita a conta
// quita de qualquer jeito. Sem isso o alerta do celular mandava pagar a
// Contabilidade STIMA de Set/26 quatro dias depois de a empresa já ter pago.
const jaLancadaNoMes = mes => {
  const idx = indiceDeChavesRecorrentes();
  return new Set(transacoes
    .filter(t => t.mes_vencimento === mes
              && t.origem !== 'holerite_elektro' && !veioDoCartao(t)
              && !ehPagamentoDeCartaoNoExtrato(t) && t.valor > 0
              && (t.natureza === 'despesa' || t.natureza === 'divida_parcelada'))
    .map(t => idx.get(t) || CHAVE_RECORRENTE(t.descricao)));
};

// Só entra na previsão o que a Juliane informou ou o que é reconhecidamente
// gasto de rotina (decisão dela, 17/09). Lançamento em `nao_classificado` é
// justamente o que a dashboard não sabe o que é — projetar isso é palpite com
// cara de conta a pagar.
const PROJETAVEL = t => t.categoria && t.categoria !== 'nao_classificado';

// **Uma chave pode esconder duas contas diferentes.**
//
// A regra de classificação reescreve a descrição: `DA CLARO BL/IT 12778020`
// (internet, dia 5, ~R$ 144,80) e `DA CLARO CELULAR 21175` (celular, dia 20,
// R$ 74,90) viram as duas "Claro — telefone e internet". Como a chave da
// recorrente sai da descrição JÁ reescrita, as duas caíam no mesmo perfil e a
// projeção mostrava **uma** conta de R$ 74,90 onde existem duas, R$ 219,70.
// A Juliane viu e cobrou: "tem contas que você não tá considerando".
//
// É o mesmo erro do `PAG TIT INT` por outro caminho — lá a chave apagava os
// dígitos, aqui a regra apaga a distinção antes de a chave ver.
//
// A chave em si NÃO muda: `recorrentes_encerradas` e `plano_do_mes` guardam
// chaves derivadas do texto reescrito, e mexer nelas ressuscitaria conta que
// ela mandou encerrar. O que muda é que uma família com mais de uma linha de
// banco vira mais de um perfil, com sufixo estável.
//
// Duas fusões, nessa ordem, para não inventar conta nova:
//
// 1. **Prefixo.** O PDF corta a descrição na largura da coluna
//    (`DA CLARO CELULAR 21175` vira `DA CLARO CELULAR 2`). Uma sendo começo
//    da outra, é a mesma conta.
// 2. **Meses disjuntos.** `DA CLARO BL/IT` aparece de jan a jul e
//    `DA CLARO S.A.` só em set — nunca no mesmo mês. Conta que nunca coexiste
//    com a outra é a mesma, renomeada pelo banco. Duas contas de verdade
//    aparecem juntas (a internet e o celular convivem todo mês).
function agruparPorLinhaDeBanco(itens) {
    const norm = t => String(t.descricao_original || t.descricao || '')
      .toLowerCase().replace(/\d{2}\/\d{2}\s*$/, ' ')
      .replace(/[^a-zà-ú0-9 ]/gi, ' ').replace(/\s+/g, ' ').trim();

    const subs = [];
    itens.forEach(t => {
      const n = norm(t);
      let alvo = subs.find(s => s.nome.startsWith(n) || n.startsWith(s.nome));
      if (!alvo) subs.push(alvo = { nome: n, itens: [], meses: new Set() });
      if (n.length < alvo.nome.length) alvo.nome = n;   // fica com o mais curto
      alvo.itens.push(t);
      alvo.meses.add(t.mes_vencimento);
    });

    for (let i = 0; i < subs.length; i++) {
      for (let j = i + 1; j < subs.length; j++) {
        const juntos = [...subs[i].meses].some(m => subs[j].meses.has(m));
        if (juntos) continue;
        subs[i].itens.push(...subs[j].itens);
        subs[j].meses.forEach(m => subs[i].meses.add(m));
        subs.splice(j--, 1);
      }
    }
    return subs;
}

// A chave de cada lançamento, já com o subgrupo resolvido. O índice é montado
// sobre TODOS os lançamentos de caixa, não só os projetáveis: quem responde
// "esta linha e aquela são a mesma conta?" é a identidade da linha no banco,
// que não depende de a conta ser projetável ou de que caixa ela saiu.
//
// Sem isso a correção ficaria pela metade: o perfil passaria a ter a chave
// `claro...#da claro celular`, a deduplicação continuaria procurando
// `claro telefone e internet`, as duas não casariam e o alerta cobraria uma
// conta que está no extrato.
function indiceDeChavesRecorrentes() {
  const porChave = {};
  transacoes
    .filter(t => t.origem !== 'holerite_elektro' && !veioDoCartao(t) && t.valor > 0
              && (t.natureza === 'despesa' || t.natureza === 'divida_parcelada'))
    .forEach(t => {
      const k = CHAVE_RECORRENTE(t.descricao);
      if (k) (porChave[k] = porChave[k] || []).push(t);
    });
  const mapa = new Map();
  Object.entries(porChave).forEach(([k, itens]) => {
    const subs = agruparPorLinhaDeBanco(itens);
    subs.forEach(sub => {
      const chave = subs.length === 1 ? k : `${k}#${sub.nome}`;
      sub.itens.forEach(t => mapa.set(t, chave));
    });
  });
  return mapa;
}

function perfilDasRecorrentes() {
  const perfis = {};
  const idx = indiceDeChavesRecorrentes();
  transacoes
    .filter(t => t.origem !== 'holerite_elektro'
              && !veioDoCartao(t) && saiDoCaixaDela(t) && t.valor > 0 && PROJETAVEL(t)
              && (t.natureza === 'despesa' || t.natureza === 'divida_parcelada'))
    .forEach(t => {
      // Uma família com uma linha de banco só mantém a chave exatamente como
      // era — é o caso de quase todas, e é o que preserva `plano_do_mes` e
      // `recorrentes_encerradas`. Só a família com mais de uma ganha sufixo.
      const chave = idx.get(t) || CHAVE_RECORRENTE(t.descricao);
      if (!chave) return;
      const v = perfis[chave] = perfis[chave]
        || { exemplo: t, meses: {}, valores: [], dias: [] };
      v.meses[t.mes_vencimento] = true;
      v.valores.push(t.valor);
      if (t.data) v.dias.push(parseInt(t.data.split('-')[2], 10));
    });

  return Object.entries(perfis)
    .map(([k, v]) => ({
      chave: k, descricao: v.exemplo.descricao, categoria: v.exemplo.categoria,
      nMeses: Object.keys(v.meses).length,
      valor: Math.round(mediana(v.valores) * 100) / 100,
      minimo: Math.min(...v.valores), maximo: Math.max(...v.valores),
      dia: Math.round(mediana(v.dias)) || 15
    }))
    .filter(r => r.nMeses >= 3 && r.valor > 0);
}

// **Conta adiada não é conta encerrada.** Lá a obrigação deixa de existir e o
// valor não pode aparecer; aqui ela continua e acumula, e tem data marcada para
// acertar. Sai do que é cobrado nos meses adiados e volta somada no mês do
// acerto. (Juliane, 23/09: "a escola do Luca vou acertar em dezembro".)
const ordemDoMesNome = m => {
  if (!m) return -1;
  const [nome, ano] = String(m).split('/');
  return (2000 + parseInt(ano, 10)) * 12 + MES_ORDEM.indexOf(nome);
};
const recorrentesAdiadas = () => (config.recorrentes_adiadas || []).filter(r => r.chave);
const adiamentoDe = (chave, mes, data) => {
  const r = recorrentesAdiadas().find(x => x.chave === chave);
  if (!r) return null;
  if (r.adiada_desde && data && data < r.adiada_desde) return null;
  if (r.acertar_em && ordemDoMesNome(mes) >= ordemDoMesNome(r.acertar_em)) return null;
  return r;
};
const mesesNoAcerto = r => {
  if (!r || !r.adiada_desde || !r.acertar_em) return 1;
  const ini = new Date(r.adiada_desde + 'T00:00:00');
  return Math.max(1, ordemDoMesNome(r.acertar_em) - (ini.getFullYear() * 12 + ini.getMonth()) + 1);
};
// Compromisso que ela declarou que nunca adia. Não muda soma nenhuma — existe
// para a decisão ficar onde é lida.
const inadiavel = chave => (config.compromissos_inadiaveis || []).some(x => x.chave === chave);

function recorrentesFaltandoEm(mes) {
  const jaTem = jaLancadaNoMes(mes);
  const ano = 2000 + parseInt(mes.split('/')[1], 10);
  const iMes = MES_ORDEM.indexOf(mes.split('/')[0]) + 1;
  const data = dia => `${ano}-${String(iMes).padStart(2, '0')}-${String(Math.min(Math.max(dia || 15, 1), 28)).padStart(2, '0')}`;

  const doHistorico = perfilDasRecorrentes()
    .filter(r => !jaTem.has(r.chave))
    .map(r => ({ ...r, previsto: true, data: data(r.dia) }))
    .filter(r => !encerradaAntesDe(r.chave, r.data));

  const jaProjetado = new Set(doHistorico.map(r => r.chave));
  const cadastradas = (config.contas_recorrentes || [])
    .filter(c => c.ativa !== false && Number(c.valor) > 0)
    .map(c => ({
      chave: CHAVE_RECORRENTE(c.descricao) || ('cad ' + c.id),
      descricao: c.descricao, categoria: c.categoria, valor: Number(c.valor),
      dia: c.dia || 15, nMeses: null, cadastrada: true, forma: c.forma || null,
      fora_da_conta: (c.paga_por || 'juliane') !== 'juliane',
      previsto: true, data: data(c.dia)
    }))
    .filter(c => !jaTem.has(c.chave) && !jaProjetado.has(c.chave));

  return [...doHistorico, ...cadastradas].map(r => {
    const acerto = recorrentesAdiadas().find(x => x.chave === r.chave
                                               && ordemDoMesNome(x.acertar_em) === ordemDoMesNome(mes));
    if (acerto) {
      const n = mesesNoAcerto(acerto);
      return { ...r, acerto: true, meses_acumulados: n, acertar_em: acerto.acertar_em,
               valor: Math.round(r.valor * n * 100) / 100, inadiavel: inadiavel(r.chave) };
    }
    const adiada = adiamentoDe(r.chave, mes, r.data);
    return { ...r, adiada: !!adiada, acertar_em: adiada ? adiada.acertar_em : null,
             inadiavel: inadiavel(r.chave) };
  });
}

// Até onde o extrato importado enxerga, e em que meses ele está furado. Sem
// essas duas guardas o alerta acusa de atraso conta que ela pagou e a
// dashboard só não viu — foi o erro que o fechamento do plano já cometeu uma vez.
// Só a linha que já movimentou a conta diz até onde o arquivo enxerga: um PIX
// agendado prova que o extrato é anterior àquela data, nunca que cobre até lá.
const extratoCobreAte = () => {
  const datas = transacoes
    .filter(t => t.origem === 'extrato_itau' && t.data && t.data <= HOJE
              && t.status !== 'agendado')
    .map(t => t.data).sort();
  return datas.length ? datas[datas.length - 1] : null;
};
// A contradicao "tem holerite e nao tem o credito do salario" nao basta
// sozinha: ela se apaga no instante em que o credito e recuperado de um extrato
// antigo, com o resto do mes ainda faltando (agosto/26). O segundo sinal e o
// periodo que os arquivos declararam cobrir, gravado pelo importador. Mes
// inteiramente fora da cobertura e desconhecido, nao incompleto.
const buracoNaCoberturaDoMes = mes => {
  const janelas = ((dados.cobertura || {}).extrato_itau) || [];
  if (!janelas.length || !mes) return null;
  const [m, a] = String(mes).split('/');
  const i = MES_ORDEM.indexOf(m);
  if (i < 0 || !a) return null;
  const ano = 2000 + Number(a);
  const dd = n => String(n).padStart(2, '0');
  const ini = `${ano}-${dd(i + 1)}-01`;
  const fim = `${ano}-${dd(i + 1)}-${dd(new Date(ano, i + 1, 0).getDate())}`;
  if (fim >= HOJE) return null;
  if (janelas.some(([x, y]) => x <= ini && y >= fim)) return null;
  const tocam = janelas.filter(([x, y]) => y >= ini && x <= fim);
  if (!tocam.length) return null;
  const comeco = tocam.map(([x]) => (x < ini ? ini : x)).sort()[0];
  const termino = tocam.map(([, y]) => (y > fim ? fim : y)).sort().pop();
  return (comeco > ini || termino < fim) ? `${comeco} a ${termino}` : null;
};
const extratoIncompletoNoMes = mes => {
  const doMes = transacoes.filter(t => t.mes_vencimento === mes);
  const temHolerite = doMes.some(t => t.origem === 'holerite_elektro' && t.natureza === 'receita');
  if (temHolerite && !doMes.some(t => t.origem === 'extrato_itau' && /Crédito do salário/i.test(t.descricao || '')))
    return true;
  return !!buracoNaCoberturaDoMes(mes);
};

// Os meses que a janela toca — ela pode atravessar a virada do mês.
const mesesDaJanela = () => {
  const vistos = [];
  for (let d = new Date(HOJE + 'T00:00:00'); d <= limite; d.setDate(d.getDate() + 1)) {
    const m = `${MES_ORDEM[d.getMonth()]}/${String(d.getFullYear()).slice(2)}`;
    if (!vistos.includes(m)) vistos.push(m);
  }
  return vistos;
};

const ateOndeSabe = extratoCobreAte();
const compromissos = [];

mesesDaJanela().forEach(mes => {
  // **"Quanto se deve" e "o que vence" sao perguntas diferentes.**
  //
  // O desconto do saldo que rolou existe para o TOTAL nao contar a mesma divida
  // duas vezes, e e isso que o bloco de "pagamento parado" faz, fora da janela.
  // Aqui a pergunta e outra: que contas vencem nestes dias. A fatura do
  // Bradesco vence 28/12 e esta em aberto — ela vence, e ela aparece, mesmo que
  // o ciclo seguinte ja carregue o saldo dela.
  //
  // No Bradesco isso nem seria prova de nada: o `saldo_anterior` da fatura
  // seguinte e o TOTAL da anterior, paga ou nao (Nov/26 foi quitada e aparece
  // inteira no saldo de Dez). Descartar por ele sumia com uma cobranca real de
  // R$ 3.367,94 a cinco dias do vencimento.
  faturasDeCobranca(faturas.filter(f => f.mes === mes)).forEach(f => compromissos.push({
    quando: f.vencimento,
    // Mesmo rótulo da tabela de vencimentos, para o alerta e a tela nomearem
    // a mesma fatura do mesmo jeito.
    titulo: `Fatura ${f.cartao_descricao || 'cartão ' + f.cartao}`,
    valor: f.em_aberto > 0 ? f.em_aberto : f.total_fatura,
    quitado: !(f.em_aberto > 0),
    suspenso: f.em_aberto > 0 && decisaoDaFatura(f) !== 'pagar',
    detalhe: f.pago > 0 ? `pago ${brl(f.pago)} de ${brl(f.total_fatura)}` : `total ${brl(f.total_fatura)}`,
    julgavel: true          // a fatura diz sozinha se foi paga: não depende do extrato
  }));

  saidasForaDoCartaoDoMes(mes).forEach(t => compromissos.push({
    quando: t.data,
    titulo: t.descricao,
    valor: t.valor,
    // 'agendado' é verdade no dia da importação, não para sempre: se a data
    // passou e o extrato lista a linha, o dinheiro saiu.
    quitado: t.data <= HOJE,
    detalhe: t.categoria,
    adiado: decisaoDoItem(mes, `lanc|${t.id}`, false) === 'adiar',
    julgavel: true
  }));

  recorrentesFaltandoEm(mes).forEach(r => compromissos.push({
    quando: r.data,
    titulo: r.descricao,
    valor: r.valor,
    quitado: false,
    previsto: true,
    adiado: decisaoDoItem(mes, `prev|${r.chave}`, false) === 'adiar',
    fora_da_conta: !!r.fora_da_conta,
    adiada: !!r.adiada,
    acertar_em: r.acertar_em || null,
    acerto: !!r.acerto,
    inadiavel: !!r.inadiavel,
    detalhe: r.adiada
      ? `adiada — você vai acertar em ${r.acertar_em}`
      : r.acerto
        ? `acerto de ${r.meses_acumulados} meses acumulados`
        : r.inadiavel
          ? `compromisso fixo, você não adia`
          : r.cadastrada
            ? `conta cadastrada, todo dia ${r.dia}${r.forma ? ' por ' + r.forma : ''}`
            : r.minimo === r.maximo
              ? `valor fixo nos últimos ${r.nMeses} meses`
              : `mediana de ${r.nMeses} meses, variou de ${brl(r.minimo)} a ${brl(r.maximo)}`,
    // Previsão de conta paga por outro caixa, ou de mês com extrato furado ou
    // ainda não alcançado, não pode ser chamada de atraso.
    julgavel: !r.fora_da_conta && !r.adiada && !extratoIncompletoNoMes(mes)
              && !!ateOndeSabe && r.data <= ateOndeSabe
  }));
});

const naJanela = compromissos
  .filter(c => c.valor > 0 && c.quando && c.quando <= LIMITE)
  .sort((a, b) => a.quando.localeCompare(b.quando));

const dataBr = d => d.split('-').reverse().join('/');
// Conta que ela marcou "deixo para depois" não é cobrança nem esquecimento: é
// decisão tomada. Sai das três listas e vai para um bloco próprio, que existe
// só para o valor não sumir da tela.
const cobravel = c => !c.quitado && !c.suspenso && !c.fora_da_conta && !c.adiado && !c.adiada;
const comAcertoMarcado = naJanela.filter(c => !c.quitado && c.adiada);
// **"Venceu" e "venceu e não apareceu no extrato" são afirmações diferentes, e
// o alerta dizia as duas com a mesma frase.**
//
// A tela só julga contra o extrato o que é PREVISTO (`julgavelPeloExtrato` em
// index.html): fatura e lançamento real ganham o selo neutro "venceu há N
// dias", sem nenhuma alegação sobre o extrato. O alerta jogava tudo o que
// vencia no bloco intitulado "JÁ VENCEU e não apareceu no extrato" — e assim
// acusava a fatura do Visa Bradesco, que sai por DÉBITO AUTOMÁTICO e cujo
// pagamento **nunca** aparece no extrato do Itaú, por definição. Em 29/12, com
// a janela de 3 dias da rotina diária, era R$ 3.367,94 de acusação falsa
// chegando no celular dela. Achado pela auditoria de 23/12.
const vencidas = naJanela.filter(c => cobravel(c) && c.quando < HOJE);
// Fato: a data passou. Nada é dito sobre o extrato.
const atrasadas = vencidas.filter(c => !c.previsto);
// Previsão cuja data o extrato alcança e que ele não traz paga.
const previstasSemPagamento = vencidas.filter(c => c.previsto && c.julgavel);
// **A terceira, que o alerta simplesmente perdia.** Previsão vencida que o
// extrato não alcança (ou de mês com extrato furado) não caía em bucket nenhum
// e sumia — enquanto a tela a mostra com o selo "não dá para conferir" e uma
// nota dizendo até onde o extrato enxerga. Sumir em silêncio é pior que a
// acusação: ela some junto com a cobrança.
const semProvaNoExtrato = vencidas.filter(c => c.previsto && !c.julgavel);
const hoje     = naJanela.filter(c => cobravel(c) && c.quando === HOJE);
const proximas = naJanela.filter(c => cobravel(c) && c.quando > HOJE);
const adiadas  = naJanela.filter(c => !c.quitado && !c.suspenso && !c.fora_da_conta && c.adiado);
// **O que esta parado nao depende da janela, e antes dependia.**
//
// Este bloco nao e uma lista de vencimento: ele existe para o valor parado nao
// sumir da tela ("segue sendo cobrado, o saldo cresce"). Saindo de `naJanela`,
// ele dizia coisas diferentes conforme o dia -- em 28/11 nada, em 30/12 tudo --
// e a divida nao muda de tamanho porque a janela andou.
//
// Agora e onde a divida ESTA hoje: por cartao, a fatura mais recente cujo saldo
// ainda nao rolou para outra. E a mesma conta do KPI "em aberto no cartao" da
// tela, que e o numero com que este tem de concordar.
const paradas = (() => {
  const porCartao = new Map();
  faturas.forEach(f => {
    if (emAbertoQueNaoRolou(f) <= 0.05) return;
    if (decisaoDaFatura(f) === 'pagar') return;
    const cart = cartaoDeCobranca(f.cartao);
    const chave = `${cart}|${f.mes}`;
    const g = porCartao.get(chave) || { quando: f.vencimento, cartao: cart,
      titulo: `Fatura ${f.cartao_descricao || 'cartão ' + f.cartao}`, valor: 0 };
    g.valor += emAbertoQueNaoRolou(f);
    porCartao.set(chave, g);
  });
  return [...porCartao.values()].sort((a, b) => String(a.quando).localeCompare(String(b.quando)));
})();
const daEmpresa = naJanela.filter(c => !c.quitado && c.fora_da_conta);
const soma = l => l.reduce((s, c) => s + c.valor, 0);
const linha = c => `  ${dataBr(c.quando)}  ${brl(c.valor).padStart(12)}  ${c.titulo}${c.previsto ? '  [previsto: ' + c.detalhe + ']' : ''}`;

const precisaAvisar = atrasadas.length || previstasSemPagamento.length
                   || semProvaNoExtrato.length || hoje.length || proximas.length;
const out = [];
out.push(`Contas a vencer — hoje ${dataBr(HOJE)}, janela de ${JANELA} dia(s) (até ${dataBr(LIMITE)})`);
out.push(`AVISAR: ${precisaAvisar ? 'SIM' : 'NAO'}`);
out.push('');

if (atrasadas.length) {
  // Fatura e lançamento real: a data passou, e é só isso que se afirma. O
  // pagamento de uma fatura pode nem passar pelo extrato do Itaú — o Visa do
  // Bradesco sai por débito automático de outra conta.
  out.push(`JÁ VENCEU — ${atrasadas.length} conta(s), ${brl(soma(atrasadas))}`);
  atrasadas.forEach(c => out.push(linha(c)));
  out.push('');
}
if (previstasSemPagamento.length) {
  // "Venceu e não apareceu no extrato" é o que a dashboard de fato sabe.
  // "Você não pagou" é conclusão que ela não tem como sustentar — e uma
  // acusação errada num alerta de celular queima o alerta inteiro.
  out.push(`JÁ VENCEU e não apareceu no extrato — ${previstasSemPagamento.length} conta(s), ${brl(soma(previstasSemPagamento))}`);
  previstasSemPagamento.forEach(c => out.push(linha(c)));
  out.push('');
}
if (semProvaNoExtrato.length) {
  out.push(`JÁ VENCEU e não dá para conferir — ${semProvaNoExtrato.length} conta(s), ${brl(soma(semProvaNoExtrato))}`
    + (ateOndeSabe ? ` (o extrato só enxerga até ${dataBr(ateOndeSabe)})` : ''));
  semProvaNoExtrato.forEach(c => out.push(linha(c)));
  out.push('   Se você já pagou, elas só saem daqui quando o extrato novo for importado.');
  out.push('');
}
if (hoje.length) {
  out.push(`VENCE HOJE — ${hoje.length} conta(s), ${brl(soma(hoje))}`);
  hoje.forEach(c => out.push(linha(c)));
  out.push('');
}
if (proximas.length) {
  out.push(`PRÓXIMOS ${JANELA} DIAS — ${proximas.length} conta(s), ${brl(soma(proximas))}`);
  proximas.forEach(c => out.push(linha(c)));
  out.push('');
}
if (!precisaAvisar) out.push('Nada a pagar nesta janela.\n');

if (daEmpresa.length) {
  out.push(`Fora do seu caixa — paga pela Benetti UP, ${brl(soma(daEmpresa))}:`);
  daEmpresa.forEach(c => out.push(linha(c)));
  out.push('');
}
// Conta adiada com data marcada para acertar sai da cobrança, mas o valor não
// pode sumir: a obrigação continua e acumula até o mês do acerto.
if (comAcertoMarcado.length) {
  out.push(`Adiado com data para acertar, ${brl(soma(comAcertoMarcado))} — a cobrança continua e o total volta somado:`);
  comAcertoMarcado.forEach(c => out.push(linha(c)));
  out.push('');
}

if (adiadas.length) {
  out.push(`Você decidiu deixar para depois, ${brl(soma(adiadas))} — não é cobrança, é o plano do mês:`);
  adiadas.forEach(c => out.push(linha(c)));
  out.push('');
}
if (paradas.length) {
  out.push(`Com pagamento parado por decisão dela, ${brl(soma(paradas))} (segue sendo cobrado, o saldo cresce):`);
  paradas.forEach(c => out.push(linha(c)));
  out.push('');
}

const encerradas = (config.recorrentes_encerradas || []);
if (encerradas.length) {
  out.push('Não entram mais na previsão, porque você parou de pagar: '
    + encerradas.map(r => r.descricao).join(' · ') + '.');
  out.push('');
}

// O que se repete mas ninguém identificou fica de fora da previsão, e por isso
// mesmo é dito pelo nome: é a lista do que vale a pena identificar.
{
  const porChave = {};
  transacoes
    .filter(t => t.origem !== 'holerite_elektro'
              && !veioDoCartao(t) && saiDoCaixaDela(t) && t.valor > 0 && !PROJETAVEL(t)
              && (t.natureza === 'despesa' || t.natureza === 'divida_parcelada'))
    .forEach(t => {
      const k = CHAVE_RECORRENTE(t.descricao);
      if (!k) return;
      (porChave[k] = porChave[k] || { descricao: t.descricao, meses: new Set() });
      porChave[k].meses.add(t.mes_vencimento);
    });
  // Conta que ela já disse que acabou sai daqui: ela tem bloco próprio logo
  // acima, e aparecer nos dois lugares é ruído sobre a mesma linha.
  const fim = new Set((config.recorrentes_encerradas || []).map(r => r.chave));
  const sem = Object.entries(porChave)
    .filter(([k, v]) => v.meses.size >= 3 && !fim.has(k)).map(([, v]) => v);
  if (sem.length) {
    out.push('Não entram na previsão, porque não sabemos o que são: '
      + sem.map(v => `${v.descricao} (${v.meses.size} meses)`).join(' · ') + '.');
    out.push('');
  }
}

// A idade do dado importa mais que o número: alerta apoiado em extrato velho
// promete um mês mais barato do que ele é.
out.push(`Extrato importado vai até ${ateOndeSabe ? dataBr(ateOndeSabe) : 'nenhuma data'}.`);
const furados = mesesDaJanela().filter(extratoIncompletoNoMes);
if (furados.length) out.push(`Extrato incompleto em ${furados.join(', ')} — nada desses meses foi dado como atrasado.`);

console.log(out.join('\n'));
