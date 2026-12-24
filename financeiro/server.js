const express = require('express');
const bodyParser = require('body-parser');
const cors = require('cors');
const fs = require('fs');
const path = require('path');

const app = express();
const PORT = process.env.PORT || 3001;

// financeiro.json sozinho já passa de 2MB, bem acima do limite padrão do
// body-parser (100kb) — todo POST de /api/dados vinha voltando 413 e a
// edição feita na tela nunca era gravada, silenciosamente (Juliane, 24/08).
app.use(bodyParser.json({ limit: '20mb' }));
app.use(cors());
app.use(express.static('public'));

const FINANCEIRO_PATH = path.join(__dirname, 'data', 'financeiro.json');
const APONTAMENTOS_PATH = path.join(__dirname, 'data', 'apontamentos.json');
const CLASSIFICACOES_PATH = path.join(__dirname, 'data', 'classificacoes.json');
const CONFIGURACOES_PATH = path.join(__dirname, 'data', 'configuracoes.json');
const CARGAS_PATH = path.join(__dirname, 'data', 'cargas.json');

function readFinanceiro() {
  try {
    if (!fs.existsSync(FINANCEIRO_PATH)) {
      return null;
    }
    return JSON.parse(fs.readFileSync(FINANCEIRO_PATH, 'utf8'));
  } catch (err) {
    console.error('Erro lendo financeiro.json:', err);
    return null;
  }
}

// Gravacao atomica: escreve num arquivo ao lado e renomeia. O rename e atomico
// no mesmo sistema de arquivos, entao um processo morto no meio da escrita
// deixa o arquivo antigo inteiro em vez de um JSON truncado.
function writeFinanceiro(data) {
  try {
    const tmp = FINANCEIRO_PATH + '.tmp';
    fs.writeFileSync(tmp, JSON.stringify(data, null, 2), 'utf8');
    fs.renameSync(tmp, FINANCEIRO_PATH);
    return true;
  } catch (err) {
    console.error('Erro escrevendo financeiro.json:', err);
    return false;
  }
}

// --- Uma gravacao da tela nao pode esvaziar o que ja existe no arquivo ---
//
// A tela guarda tudo em `dadosGlobais` e grava o objeto INTEIRO de volta. Se a
// carga falhar — a aba estava aberta quando o PM2 reiniciou num deploy —
// `dadosGlobais` fica vazio, e o salvamento seguinte escrevia esse vazio por
// cima do arquivo bom. Foi o que apagou os 2610 lancamentos em 23/12: o
// servidor respondeu 200, a tela disse "✓ Salvo", e o dado tinha acabado.
//
// A regra nao e "nada pode vir vazio": `pessoas`, `investimentos`, `receitas` e
// `despesas` estao legitimamente vazias no arquivo. E "o que esta cheio no
// disco nao pode chegar vazio" — a forma exata do estrago, sem limiar inventado.
//
// Vale para as rotas que sao substituicao TOTAL vinda do navegador: o
// POST /api/dados e o POST /api/configuracoes. As outras duas rotas que gravam
// montam o payload a partir do arquivo que o proprio servidor acabou de ler,
// entao nao tem como carregar o vazio de uma aba velha.
//
// 23/12, depois da auditoria: o `configuracoes.json` nao tinha nem o guarda nem
// a gravacao atomica, e deixou de ser inofensivo faz tempo — hoje ele guarda os
// 7 cartoes (com o `pagamento_suspenso` do Black e do Azul), as 4
// `recorrentes_encerradas`, os `compromissos_inadiaveis` e as contas
// cadastradas. Esvaziado pelo mesmo acidente, o Painel passaria a cobrar ~R$ 56
// mil como "sai da conta" e as quatro contas encerradas voltariam a ser
// projetadas. Mesmo estrago, outro arquivo.
//
// Recusar pode, em tese, barrar uma acao legitima (apagar a ultima divida pela
// tela). Aceita-se: uma recusa custa um aviso, e o erro que ela impede custa o
// arquivo inteiro.
const COLECOES_PROTEGIDAS = [
  ['lançamentos', d => (d.fluxo_mensal || {}).transacoes],
  ['faturas', d => d.faturas_cartao],
  ['dívidas', d => d.dividas],
  ['plano do mês', d => d.plano_do_mes],
  ['investimentos', d => d.investimentos],
  ['pessoas', d => d.pessoas],
  ['receitas', d => d.receitas],
  ['despesas', d => d.despesas],
];

// As do `configuracoes.json`. Cada uma guarda decisao dela que nenhum importador
// sabe refazer: quais cartoes existem e quais estao com pagamento parado, quais
// contas ela mandou encerrar, qual compromisso ela nunca adia.
const COLECOES_DA_CONFIGURACAO = [
  ['cartões', c => c.cartoes],
  ['pessoas', c => c.pessoas],
  ['contas de origem', c => c.contas_origem],
  ['tipos de despesa', c => c.tipos_despesa],
  ['abas', c => c.abas],
  ['contas recorrentes cadastradas', c => c.contas_recorrentes],
  ['contas que você encerrou', c => c.recorrentes_encerradas],
  ['compromissos que você não adia', c => c.compromissos_inadiaveis],
  ['parcelamentos de fatura', c => c.parcelamentos_fatura],
  ['contas adiadas', c => c.recorrentes_adiadas],
];

function tamanhoDaColecao(v) {
  if (Array.isArray(v)) return v.length;
  if (v && typeof v === 'object') return Object.keys(v).length;
  return 0;
}

// Devolve as colecoes que esta gravacao esvaziaria. Lista vazia = pode gravar.
function perdasDaGravacao(novo, atual, colecoes = COLECOES_PROTEGIDAS) {
  if (!atual) return [];   // sem arquivo ainda: nao ha o que perder
  const corpoInvalido = !novo || typeof novo !== 'object';
  return colecoes
    .map(([nome, ler]) => ({
      nome,
      antes: tamanhoDaColecao(ler(atual)),
      depois: corpoInvalido ? 0 : tamanhoDaColecao(ler(novo)),
    }))
    .filter(c => c.antes > 0 && c.depois === 0);
}

function readApontamentos() {
  try {
    if (!fs.existsSync(APONTAMENTOS_PATH)) {
      return [];
    }
    return JSON.parse(fs.readFileSync(APONTAMENTOS_PATH, 'utf8'));
  } catch (err) {
    console.error('Erro lendo apontamentos.json:', err);
    return [];
  }
}

function writeApontamentos(data) {
  try {
    fs.writeFileSync(APONTAMENTOS_PATH, JSON.stringify(data, null, 2), 'utf8');
    return true;
  } catch (err) {
    console.error('Erro escrevendo apontamentos.json:', err);
    return false;
  }
}

function readClassificacoes() {
  try {
    if (!fs.existsSync(CLASSIFICACOES_PATH)) {
      return null;
    }
    return JSON.parse(fs.readFileSync(CLASSIFICACOES_PATH, 'utf8'));
  } catch (err) {
    console.error('Erro lendo classificacoes.json:', err);
    return null;
  }
}

function writeClassificacoes(data) {
  try {
    fs.writeFileSync(CLASSIFICACOES_PATH, JSON.stringify(data, null, 2), 'utf8');
    return true;
  } catch (err) {
    console.error('Erro escrevendo classificacoes.json:', err);
    return false;
  }
}

function readConfiguracoes() {
  try {
    if (!fs.existsSync(CONFIGURACOES_PATH)) {
      return null;
    }
    return JSON.parse(fs.readFileSync(CONFIGURACOES_PATH, 'utf8'));
  } catch (err) {
    console.error('Erro lendo configuracoes.json:', err);
    return null;
  }
}

// Atomica pelo mesmo motivo de `writeFinanceiro`: processo morto no meio da
// escrita deixa o arquivo antigo inteiro em vez de um JSON truncado.
function writeConfiguracoes(data) {
  try {
    const tmp = CONFIGURACOES_PATH + '.tmp';
    fs.writeFileSync(tmp, JSON.stringify(data, null, 2), 'utf8');
    fs.renameSync(tmp, CONFIGURACOES_PATH);
    return true;
  } catch (err) {
    console.error('Erro escrevendo configuracoes.json:', err);
    return false;
  }
}

function readCargas() {
  try {
    if (!fs.existsSync(CARGAS_PATH)) {
      return { cargas: [] };
    }
    return JSON.parse(fs.readFileSync(CARGAS_PATH, 'utf8'));
  } catch (err) {
    console.error('Erro lendo cargas.json:', err);
    return { cargas: [] };
  }
}

function writeCargas(data) {
  try {
    fs.writeFileSync(CARGAS_PATH, JSON.stringify(data, null, 2), 'utf8');
    return true;
  } catch (err) {
    console.error('Erro escrevendo cargas.json:', err);
    return false;
  }
}

app.get('/', (req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

app.get('/api/dados', (req, res) => {
  const dados = readFinanceiro();
  if (dados) {
    res.json(dados);
  } else {
    res.status(404).json({ error: 'Dados não encontrados' });
  }
});

app.post('/api/dados', (req, res) => {
  const dados = req.body;
  const perdas = perdasDaGravacao(dados, readFinanceiro());
  if (perdas.length) {
    const lista = perdas.map(p => `${p.nome} (${p.antes} \u2192 0)`).join(', ');
    console.error('[recusado] a gravacao esvaziaria:', lista);
    return res.status(409).json({
      error: 'Gravação recusada: esvaziaria ' + lista +
        '. Esta aba está sem os dados — recarregue a página (Ctrl+Shift+R) antes de editar.',
    });
  }
  if (writeFinanceiro(dados)) {
    res.json({ success: true, message: 'Dados salvos com sucesso' });
  } else {
    res.status(500).json({ error: 'Erro ao salvar dados' });
  }
});

app.get('/api/apontamentos', (req, res) => {
  const apontamentos = readApontamentos();
  res.json(apontamentos);
});

app.post('/api/apontamentos', (req, res) => {
  const apontamentos = readApontamentos();
  const novo = {
    id: Date.now().toString(),
    texto: req.body.texto,
    data: new Date().toISOString(),
    confirmada: false
  };
  apontamentos.push(novo);
  if (writeApontamentos(apontamentos)) {
    res.json(novo);
  } else {
    res.status(500).json({ error: 'Erro ao criar apontamento' });
  }
});

app.post('/api/apontamentos/:id/confirmar', (req, res) => {
  const apontamentos = readApontamentos();
  const ap = apontamentos.find(a => a.id === req.params.id);
  if (ap) {
    ap.confirmada = true;
    if (writeApontamentos(apontamentos)) {
      res.json(ap);
    } else {
      res.status(500).json({ error: 'Erro ao confirmar apontamento' });
    }
  } else {
    res.status(404).json({ error: 'Apontamento não encontrado' });
  }
});

app.delete('/api/apontamentos/:id', (req, res) => {
  const apontamentos = readApontamentos();
  const filtered = apontamentos.filter(a => a.id !== req.params.id);
  if (writeApontamentos(filtered)) {
    res.json({ success: true });
  } else {
    res.status(500).json({ error: 'Erro ao deletar apontamento' });
  }
});

app.get('/api/classificacoes', (req, res) => {
  const classificacoes = readClassificacoes();
  if (classificacoes) {
    res.json(classificacoes);
  } else {
    res.status(404).json({ error: 'Classificações não encontradas' });
  }
});

app.post('/api/classificacoes', (req, res) => {
  const classificacoes = req.body;
  if (writeClassificacoes(classificacoes)) {
    res.json({ success: true, message: 'Classificações salvas com sucesso' });
  } else {
    res.status(500).json({ error: 'Erro ao salvar classificações' });
  }
});

app.get('/api/configuracoes', (req, res) => {
  const configuracoes = readConfiguracoes();
  if (configuracoes) {
    res.json(configuracoes);
  } else {
    res.status(404).json({ error: 'Configurações não encontradas' });
  }
});

app.post('/api/configuracoes', (req, res) => {
  const configuracoes = req.body;
  const perdas = perdasDaGravacao(configuracoes, readConfiguracoes(), COLECOES_DA_CONFIGURACAO);
  if (perdas.length) {
    const lista = perdas.map(p => `${p.nome} (${p.antes} \u2192 0)`).join(', ');
    console.error('[recusado] a gravacao de configuracoes esvaziaria:', lista);
    return res.status(409).json({
      error: 'Gravação recusada: esvaziaria ' + lista +
        '. Esta aba está sem a configuração — recarregue a página (Ctrl+Shift+R) antes de editar.',
    });
  }
  if (writeConfiguracoes(configuracoes)) {
    res.json({ success: true, message: 'Configurações salvas com sucesso' });
  } else {
    res.status(500).json({ error: 'Erro ao salvar configurações' });
  }
});

app.post('/api/importar-dados', (req, res) => {
  try {
    const { fluxo_mensal } = req.body;

    if (!fluxo_mensal || !fluxo_mensal.transacoes || !Array.isArray(fluxo_mensal.transacoes)) {
      return res.status(400).json({ error: 'Formato de importação inválido' });
    }

    const financeiro = readFinanceiro();
    if (!financeiro.fluxo_mensal) {
      financeiro.fluxo_mensal = { transacoes: [] };
    }
    if (!financeiro.fluxo_mensal.transacoes) {
      financeiro.fluxo_mensal.transacoes = [];
    }

    const novasTransacoes = fluxo_mensal.transacoes;
    const transacoesAntes = financeiro.fluxo_mensal.transacoes.length;

    financeiro.fluxo_mensal.transacoes.push(...novasTransacoes);

    if (writeFinanceiro(financeiro)) {
      res.json({
        success: true,
        message: `${novasTransacoes.length} transações importadas com sucesso`,
        imported: novasTransacoes.length,
        total_transacoes: financeiro.fluxo_mensal.transacoes.length
      });
    } else {
      res.status(500).json({ error: 'Erro ao salvar transações importadas' });
    }
  } catch (err) {
    console.error('Erro na importação:', err);
    res.status(500).json({ error: 'Erro ao processar importação: ' + err.message });
  }
});

app.get('/api/cargas', (req, res) => {
  const cargas = readCargas();
  res.json(cargas);
});

app.post('/api/cargas', (req, res) => {
  const { tipoArquivo, quantidadeRegistros, transacaoIds } = req.body;

  if (!tipoArquivo || !quantidadeRegistros || !Array.isArray(transacaoIds)) {
    return res.status(400).json({ error: 'Dados de carga inválidos' });
  }

  const cargas = readCargas();
  const cargaId = `carga_${Date.now()}`;

  const novaCarga = {
    id: cargaId,
    data_importacao: new Date().toISOString(),
    tipo_arquivo: tipoArquivo,
    quantidade_registros: quantidadeRegistros,
    status: 'ativa',
    transacoes_ids: transacaoIds
  };

  cargas.cargas.push(novaCarga);

  if (writeCargas(cargas)) {
    res.json({ success: true, carga: novaCarga });
  } else {
    res.status(500).json({ error: 'Erro ao registrar carga' });
  }
});

app.delete('/api/cargas/:cargaId', (req, res) => {
  const cargaId = req.params.cargaId;
  const cargas = readCargas();
  const financeiro = readFinanceiro();

  const carga = cargas.cargas.find(c => c.id === cargaId);
  if (!carga) {
    return res.status(404).json({ error: 'Carga não encontrada' });
  }

  if (!financeiro.fluxo_mensal || !financeiro.fluxo_mensal.transacoes) {
    return res.status(400).json({ error: 'Nenhuma transação para remover' });
  }

  // Remover transações dessa carga
  const transacoesAntes = financeiro.fluxo_mensal.transacoes.length;
  financeiro.fluxo_mensal.transacoes = financeiro.fluxo_mensal.transacoes.filter(
    txn => txn.carga_id !== cargaId
  );
  const removidas = transacoesAntes - financeiro.fluxo_mensal.transacoes.length;

  // Marcar carga como deletada
  carga.status = 'deletada';

  if (writeCargas(cargas) && writeFinanceiro(financeiro)) {
    res.json({
      success: true,
      message: `${removidas} transações removidas`,
      removidas
    });
  } else {
    res.status(500).json({ error: 'Erro ao deletar carga' });
  }
});

// A aba Reconciliação buscava /data/totais_esperados.json, caminho que nunca
// foi servido (só 'public' é estático), então a aba nunca funcionou.
app.get('/api/totais-esperados', (req, res) => {
  const caminho = path.join(__dirname, 'data', 'totais_esperados.json');
  try {
    if (!fs.existsSync(caminho)) {
      return res.json({ faturas: {} });
    }
    res.json(JSON.parse(fs.readFileSync(caminho, 'utf8')));
  } catch (err) {
    console.error('Erro lendo totais_esperados.json:', err);
    res.status(500).json({ error: 'Erro ao ler totais esperados' });
  }
});

app.get('/api/regras-irpf', (req, res) => {
  const caminho = path.join(__dirname, 'data', 'regras-irpf.json');
  try {
    if (!fs.existsSync(caminho)) {
      return res.status(404).json({ error: 'Regras do IRPF não cadastradas' });
    }
    res.json(JSON.parse(fs.readFileSync(caminho, 'utf8')));
  } catch (err) {
    console.error('Erro lendo regras-irpf.json:', err);
    res.status(500).json({ error: 'Erro ao ler as regras do IRPF' });
  }
});

app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

const server = app.listen(PORT, '0.0.0.0', () => {
  console.log(`Dashboard Financeiro rodando em porta ${PORT}`);
});
