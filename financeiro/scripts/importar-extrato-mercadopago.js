#!/usr/bin/env node
/**
 * Extrato da conta Mercado Pago da Juliane (conta de pessoa fisica).
 *
 * Quinta fonte, e a mais estranha das cinco: **a conta nunca guarda dinheiro.**
 * Toda entrada e capturada no mesmo dia por "Debito por divida — Emprestimos
 * Mercado Pago", e o saldo volta a R$ 0,00. Sem excecao nos 13 movimentos de
 * set a dez/26.
 *
 * Isso corrige o que este projeto registrava desde 31/08: os 3 emprestimos do
 * Mercado Pago constam como "nao estao sendo pagos" (decisao dela), e estao
 * sendo pagos — so que nao por ela. O credor confisca na fonte.
 *
 * As duas pontas tem naturezas diferentes de proposito:
 *
 *   entrada  -> `receita` / `receita_afiliados`, ambito EMPRESA
 *   saida    -> `divida_parcelada`, ambito PESSOAL
 *
 * A entrada e receita do negocio de afiliados (Kiwify, Mercado Livre),
 * confirmado por ela em 23/12. Este dashboard e das contas pessoais, e o IRPF
 * so olha `ambito === 'pessoal'` — marcar como empresa e o que impede essa
 * receita de inflar o rendimento tributavel dela. E o mesmo tratamento, e o
 * mesmo motivo, do PIX da CSRA Brasil ja documentado: a Benetti UP e a unica
 * empresa cadastrada aqui, e nao vale criar um terceiro ambito.
 *
 * A saida paga divida PESSOAL dela. Dinheiro do negocio quitando conta pessoal
 * ja e padrao conhecido nesta base (a Benetti UP pagou R$ 16.855 dos mesmos
 * emprestimos) — e aqui acontece sozinho, no mesmo dia.
 *
 * Nada disso sai da conta do Itau, entao `extrato_mercado_pago` entra em
 * ORIGENS_DE_OUTRO_CAIXA: aparece em Lancamentos e em Para Onde Vai, e fica
 * fora do "sai da conta" do Painel.
 *
 * Conferencias, e sem elas nada e gravado:
 *   1. saldo inicial + soma dos movimentos = saldo final
 *   2. soma das entradas e das saidas = os totais impressos no cabecalho
 *
 * Uso: node scripts/importar-extrato-mercadopago.js <pdf> [...] [--aplicar]
 */
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const ARQUIVO = path.join(__dirname, '..', 'data', 'financeiro.json');
const MESES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'];
const ANOS_DA_DASHBOARD = ['2026', '2027'];
const ORIGEM = 'extrato_mercado_pago';

const args = process.argv.slice(2);
const aplicar = args.includes('--aplicar');
const arquivos = args.filter(a => !a.startsWith('--'));
if (!arquivos.length) { console.error('Informe ao menos um PDF.'); process.exit(1); }

const brl = v => 'R$ ' + v.toFixed(2).replace('.', ',');
const num = s => Number(String(s).replace(/\./g, '').replace(',', '.'));
const iso = d => d.split('-').reverse().join('-');   // 02-12-2026 -> 2026-12-02

// O mesmo arquivo mandado duas vezes conta uma vez so — regra ja documentada
// para as faturas, e conferir o hash custa um segundo.
const vistos = new Set();

function ler(caminho) {
  const txt = execFileSync('pdftotext', ['-layout', caminho, '-'], { maxBuffer: 1 << 26 }).toString();
  const per = txt.match(/Periodo:\s*De\s*(\d{2}-\d{2}-\d{4})\s*al\s*(\d{2}-\d{2}-\d{4})/i);
  const ini = txt.match(/Saldo inicial:\s*R\$\s*(-?[\d.,]+)/i);
  const fim = txt.match(/Saldo final:\s*R\$\s*(-?[\d.,]+)/i);
  const ent = txt.match(/Entradas:\s*R\$\s*(-?[\d.,]+)/i);
  const sai = txt.match(/Saidas:\s*R\$\s*(-?[\d.,]+)/i);
  if (!per) throw new Error(`${path.basename(caminho)}: nao achei o periodo que o extrato cobre.`);

  // Cada movimento e um bloco separado por linha em branco; a descricao quebra
  // nas linhas de cima e de baixo da linha que traz a data.
  const itens = [];
  txt.split(/\n\s*\n/).forEach(bloco => {
    const linhas = bloco.split('\n').map(l => l.trimEnd()).filter(l => l.trim());
    const idx = linhas.findIndex(l => /^\s*\d{2}-\d{2}-\d{4}\s/.test(l));
    if (idx < 0) return;
    const m = linhas[idx].match(/^\s*(\d{2}-\d{2}-\d{4})\s+(.*?)\s*(\d{9,})\s+R\$\s*(-?[\d.,]+)\s+R\$\s*(-?[\d.,]+)\s*$/);
    if (!m) return;
    const partes = linhas.map((l, i) => (i === idx ? m[2] : l.trim())).filter(Boolean);
    itens.push({
      data: iso(m[1]), id_operacao: m[3],
      descricao: partes.join(' ').replace(/\s+/g, ' ').trim(),
      valor: num(m[4]), saldo: num(m[5]),
    });
  });

  return {
    arquivo: path.basename(caminho),
    de: iso(per[1]), ate: iso(per[2]),
    saldoInicial: ini ? num(ini[1]) : null,
    saldoFinal: fim ? num(fim[1]) : null,
    entradas: ent ? num(ent[1]) : null,
    saidas: sai ? Math.abs(num(sai[1])) : null,
    itens,
  };
}

// A leitura so vale se o proprio documento a confirmar. Duas provas
// independentes: o saldo e os totais do cabecalho.
function conferir(e) {
  const falhas = [];
  const soma = e.itens.reduce((s, t) => s + t.valor, 0);
  if (e.saldoInicial != null && e.saldoFinal != null
      && Math.abs(e.saldoInicial + soma - e.saldoFinal) > 0.005)
    falhas.push(`saldo: ${brl(e.saldoInicial)} + ${brl(soma)} deveria dar ${brl(e.saldoFinal)}`);
  const ent = e.itens.filter(t => t.valor > 0).reduce((s, t) => s + t.valor, 0);
  const sai = e.itens.filter(t => t.valor < 0).reduce((s, t) => s - t.valor, 0);
  if (e.entradas != null && Math.abs(ent - e.entradas) > 0.005)
    falhas.push(`entradas: li ${brl(ent)}, o extrato diz ${brl(e.entradas)}`);
  if (e.saidas != null && Math.abs(sai - e.saidas) > 0.005)
    falhas.push(`saidas: li ${brl(sai)}, o extrato diz ${brl(e.saidas)}`);
  return falhas;
}

const DEBITO_DIVIDA = /d[ée]bito por d[íi]vida|empr[ée]stimos mercado pago/i;

function classificar(t) {
  const mes = `${MESES[Number(t.data.slice(5, 7)) - 1]}/${t.data.slice(2, 4)}`;
  const base = {
    // O extrato usa o MESMO "ID da operacao" nas duas pontas do confisco — a
    // entrada e o debito que a leva. O sentido completa a chave, e e estavel:
    // reimportar gera o mesmo id.
    id: `mp_${t.data.replace(/-/g, '')}_${t.id_operacao}_${t.valor < 0 ? 's' : 'e'}`,
    data: t.data, mes_vencimento: mes, origem: ORIGEM,
    id_operacao: t.id_operacao, descricao_original: t.descricao,
    valor: Math.abs(t.valor),
  };
  if (t.valor < 0 && DEBITO_DIVIDA.test(t.descricao)) {
    return { ...base, tipo: 'saida', natureza: 'divida_parcelada',
      categoria: 'emprestimo_mercado_pago', pessoa: 'Juliane', ambito: 'pessoal',
      descricao: 'Débito por dívida — Empréstimos Mercado Pago',
      classificado_por: 'regra_mercadopago' };
  }
  if (t.valor > 0) {
    return { ...base, tipo: 'entrada', natureza: 'receita',
      categoria: 'receita_afiliados', pessoa: 'Benetti UP', ambito: 'empresa',
      descricao: t.descricao.replace(/^Transfer[êe]ncia recebida\s*/i, 'Recebimento — ').trim()
        || 'Recebimento na conta Mercado Pago',
      classificado_por: 'regra_mercadopago' };
  }
  // Saida que nao e o confisco: nao ha regra, e chutar seria inventar.
  return { ...base, tipo: 'saida', natureza: 'despesa',
    categoria: 'nao_classificado', pessoa: 'Juliane', ambito: 'pessoal',
    descricao: t.descricao };
}

const extratos = [];
console.log(`\n=== EXTRATO MERCADO PAGO${aplicar ? '' : ' (SIMULAÇÃO)'} ===\n`);
for (const a of arquivos) {
  const hash = require('crypto').createHash('md5').update(fs.readFileSync(a)).digest('hex');
  if (vistos.has(hash)) { console.log(`${path.basename(a)}: cópia repetida do mesmo arquivo, ignorada.`); continue; }
  vistos.add(hash);
  const e = ler(a);
  const falhas = conferir(e);
  console.log(`${e.arquivo}`);
  console.log(`   ${e.de} a ${e.ate} · ${e.itens.length} movimentos · saldo ${brl(e.saldoInicial)} → ${brl(e.saldoFinal)}`);
  if (falhas.length) {
    console.error(`   ✗ a leitura não bate com o próprio extrato:`);
    falhas.forEach(f => console.error(`      ${f}`));
    console.error('\nNada foi gravado: leitura que não fecha não entra em silêncio.\n');
    process.exit(1);
  }
  console.log(`   ✓ fecha no saldo e nos dois totais do cabeçalho`);
  extratos.push(e);
}

const todos = extratos.flatMap(e => e.itens.map(classificar));
const fora = todos.filter(t => !ANOS_DA_DASHBOARD.includes(t.data.slice(0, 4)));
const transacoes = todos.filter(t => ANOS_DA_DASHBOARD.includes(t.data.slice(0, 4)));
if (fora.length) {
  console.log(`\n⚠️  ${fora.length} lançamento(s) fora de ${ANOS_DA_DASHBOARD.join('/')} ficaram de fora —`);
  console.log('   gravados, criariam um mês que nenhuma tela mostra e somariam por fora.');
}

const confiscado = transacoes.filter(t => t.natureza === 'divida_parcelada').reduce((s, t) => s + t.valor, 0);
const recebido = transacoes.filter(t => t.natureza === 'receita').reduce((s, t) => s + t.valor, 0);
console.log(`\nO que esta conta mostra:`);
console.log(`   recebido ...............  ${brl(recebido)}  (${transacoes.filter(t => t.natureza === 'receita').length})  receita de afiliados, âmbito Benetti UP`);
console.log(`   confiscado pela dívida .  ${brl(confiscado)}  (${transacoes.filter(t => t.natureza === 'divida_parcelada').length})  abate os empréstimos pessoais`);
const semRegra = transacoes.filter(t => t.categoria === 'nao_classificado');
if (semRegra.length) {
  console.log(`\n${semRegra.length} sem regra:`);
  semRegra.forEach(t => console.log(`   ${t.data}  ${brl(t.valor).padStart(11)}  ${t.descricao_original}`));
}

// ---------- mesclagem ----------
// Pela janela que o arquivo declara, nunca pelo mes inteiro: substituir o mes
// apaga o que esta fora do que o arquivo cobre. Foi o que custou 25 dias de
// agosto no extrato do Itau (23/12).
const base = fs.existsSync(ARQUIVO) ? JSON.parse(fs.readFileSync(ARQUIVO, 'utf8')) : {};
const anteriores = (base.fluxo_mensal || {}).transacoes || [];
const janelas = extratos.map(e => [e.de, e.ate]);
const dentro = d => janelas.some(([a, b]) => d >= a && d <= b);
const preservadas = anteriores.filter(t => t.origem !== ORIGEM || !dentro(t.data));
const finais = [...preservadas, ...transacoes].sort((a, b) => {
  const i = x => MESES.indexOf(x.mes_vencimento.split('/')[0]) + 12 * +x.mes_vencimento.split('/')[1];
  return i(a) - i(b) || a.data.localeCompare(b.data);
});
console.log(`\nMesclagem: ${anteriores.length - preservadas.length} substituídos, ${preservadas.length} preservados · total ${finais.length}`);
console.log(`   janela: ${janelas.map(([a, b]) => `${a} a ${b}`).join(' · ')}`);

if (aplicar) {
  const cobertura = { ...(base.cobertura || {}) };
  const antes = cobertura[ORIGEM] || [];
  cobertura[ORIGEM] = [...antes, ...janelas]
    .sort((x, y) => x[0].localeCompare(y[0]))
    .reduce((out, [a, b]) => {
      const u = out[out.length - 1];
      const prox = u ? new Date(new Date(u[1] + 'T00:00:00').getTime() + 864e5).toISOString().slice(0, 10) : null;
      if (u && a <= prox) { if (b > u[1]) u[1] = b; } else out.push([a, b]);
      return out;
    }, []);
  base.cobertura = cobertura;
  base.fluxo_mensal = { ...(base.fluxo_mensal || {}), transacoes: finais };
  fs.writeFileSync(ARQUIVO, JSON.stringify(base, null, 2), 'utf8');
  console.log(`   cobertura: ${cobertura[ORIGEM].map(([a, b]) => `${a} a ${b}`).join(' · ')}`);
  console.log(`\n✅ Gravado em ${ARQUIVO}\n`);
} else {
  console.log('\nRode com --aplicar para gravar.\n');
}
