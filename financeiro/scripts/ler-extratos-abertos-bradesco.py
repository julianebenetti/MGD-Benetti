#!/usr/bin/env python3
"""Le os extratos "EM ABERTO" do app Bradesco Cartoes.

Formato diferente da fatura mensal fechada: um PDF pode trazer mais de um
cartao, cada um com seu bloco e seu subtotal, e a coluna de valor vem por
ultimo (depois da moeda de origem e da cotacao). A linha "SALDO ANTERIOR" e
marcador de saldo, nao lancamento — entra so para conferir o subtotal.
"""
import re, sys, json, os, subprocess

MES = ['Jan','Fev','Mar','Abr','Mai','Jun','Jul','Ago','Set','Out','Nov','Dez']
CAB   = re.compile(r'XXXX\.XXXX\.XXXX\.(\d{4})')
# No extrato do app a descricao as vezes nao cabe na linha da data e se quebra
# nas linhas de cima e de baixo, deixando so o codigo "000" no meio. Por isso a
# descricao e remontada a partir das linhas vizinhas quando a da data vem vazia.
LINHA = re.compile(r'^\s*(\d{2}/\d{2})\s+(.*?)\s{2,}[\d.,]+\s+[\d.,]+\s+R\$\s*[\d.,]+\s+(-?[\d.]+,\d{2})\s*$')
LINHA_SIMPLES = re.compile(r'^\s*(\d{2}/\d{2})\s+(\S.*?)\s{2,}[\d.,]+\s+R\$\s*[\d.,]+\s+(-?[\d.]+,\d{2})\s*$')
SO_DATA = re.compile(r'^\s*\d{2}/\d{2}\s')
LIXO = re.compile(r'^[\s.\d,R$]*$')
SUB   = re.compile(r'Total para .*?R\$\s*([\d.]+,\d{2})')
# Total do documento inteiro. Num extrato de um cartao so ele tem de ser igual
# ao "Total para <nome>"; num de varios, a soma dos subtotais.
TOTDOC = re.compile(r'Total da Fatura em Real.*?R\$\s*([\d.]+,\d{2})')
DATA_EXTRATO = re.compile(r'Data:\s*(\d{2})/(\d{2})/(\d{4})')
brl   = lambda s: float(s.replace('.','').replace(',','.'))

def ciclo_em_aberto(txt, dia_venc=15):
    """De que fatura este extrato em aberto e a previa.

    O ciclo aberto e o que vence no proximo dia `dia_venc` DEPOIS da data em que
    o extrato foi tirado: puxado em 22/09, a fatura de 15/09 ja fechou e o que
    esta enchendo vence em 15/10. Antes isso vinha fixo no codigo ('Set/26'), o
    que estava certo para os arquivos de 30/08 e passou a mentir em silencio no
    primeiro extrato tirado depois de um vencimento — gravando uma foto de ciclo
    aberto por cima da fatura fechada do mes anterior.
    """
    m = DATA_EXTRATO.search(txt)
    if not m:
        return None, None
    d, mm, aa = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if d >= dia_venc:
        mm += 1
        if mm > 12:
            mm, aa = 1, aa + 1
    return f'{MES[mm-1]}/{str(aa)[2:]}', f'{aa}-{mm:02d}-{dia_venc:02d}'


def ler(pdf, mes_alvo=None, venc_iso=None, dia_venc=15):
    txt = subprocess.run(['pdftotext','-layout',pdf,'-'],capture_output=True,text=True).stdout
    if mes_alvo is None or venc_iso is None:
        mes_alvo, venc_iso = ciclo_em_aberto(txt, dia_venc)
        if mes_alvo is None:
            print(f'  ! {pdf}: sem a data do extrato, nao da para dizer de que ciclo e')
            return []
        print(f"  {pdf.split('/')[-1]}: extrato em aberto do ciclo que vence "
              f"{venc_iso[8:]}/{venc_iso[5:7]}/{venc_iso[:4]} -> {mes_alvo}")
    total_documento = None
    td = TOTDOC.search(txt)
    if td:
        total_documento = brl(td.group(1))
    blocos, atual = [], None
    linhas = txt.split('\n')
    for i, linha in enumerate(linhas):
        c = CAB.search(linha)
        if c:
            atual = {'cartao': c.group(1), 'itens': [], 'subtotal': None,
                     'mes': mes_alvo, 'vencimento': venc_iso}
            blocos.append(atual); continue
        if atual is None: continue
        s = SUB.search(linha)
        if s and atual['subtotal'] is None:
            atual['subtotal'] = brl(s.group(1)); continue
        m = LINHA.match(linha) or LINHA_SIMPLES.match(linha)
        if not m: continue
        dia, desc, val = m.group(1), re.sub(r'\s{2,}',' ',m.group(2)).strip(), brl(m.group(3))
        if LIXO.match(desc):
            antes = linhas[i-1].strip() if i > 0 else ''
            depois = linhas[i+1].strip() if i + 1 < len(linhas) else ''
            partes = [x for x in (antes, depois)
                      if x and not SO_DATA.match(x) and not LIXO.match(x) and 'Total' not in x]
            desc = re.sub(r'\s{2,}', ' ', ' '.join(partes)).strip()
        if 'SALDO ANTERIOR' in desc.upper():
            atual['saldo_anterior'] = val; continue
        d, mm = map(int, dia.split('/'))
        # Sobra da coluna "moeda de origem" que o layout cola no fim da descricao.
        desc = re.sub(r'\s*\b000\b[\s\d.,]*$', '', desc).strip()
        pn = pt = None
        mp = re.search(r'(\d{1,2})\s*/\s*(\d{1,2})\s*$', desc)
        if mp:
            pn, pt = int(mp.group(1)), int(mp.group(2))
            desc = desc[:mp.start()].strip()
        atual['itens'].append({'data': f'2026-{mm:02d}-{d:02d}', 'descricao': desc,
                               'valor': val, 'parcela_numero': pn, 'parcela_total': pt})
    # **O total do documento manda quando ele e de um cartao so.**
    #
    # No extrato de 22/09 o "Total para JULIANE BENETTI" diz R$ 261,48 e o
    # "Total da Fatura em Real" diz R$ 193,08 — e sao os R$ 193,08 que a
    # itemizacao reproduz ao centavo (261,48 = 2x compras - pagamento, que nao e
    # conta de nada; parece defeito do proprio app). Nos extratos de 30/08 os
    # dois batiam, entao a divergencia e do documento, nao da leitura.
    #
    # Escolher o numero que fecha nao pode ser silencioso: a troca e anunciada,
    # e so acontece com UM bloco no documento — com varios, o subtotal por
    # cartao e a unica forma de saber quanto e de quem.
    if total_documento is not None and len(blocos) == 1:
        b = blocos[0]
        if b['subtotal'] is not None and abs(b['subtotal'] - total_documento) > 0.02:
            print(f"  ! {b['cartao']}: 'Total para <nome>' diz {b['subtotal']:.2f} e "
                  f"'Total da Fatura em Real' diz {total_documento:.2f}; fico com o "
                  f"total do documento, que e o que a itemizacao reproduz")
            b['subtotal'] = total_documento
            b['subtotal_trocado_pelo_total_do_documento'] = True
    # Quando NENHUM bloco imprime subtotal nao ha divergencia a denunciar: ha
    # campo faltando, e o bloco seguinte tenta derivar. Avisar aqui diria que o
    # documento esta errado quando quem nao leu foi o leitor.
    if total_documento is not None and len(blocos) > 1 and any(b['subtotal'] is not None for b in blocos):
        soma_sub = round(sum(b['subtotal'] or 0 for b in blocos), 2)
        if abs(soma_sub - total_documento) > 0.02:
            print(f"  ! a soma dos subtotais ({soma_sub:.2f}) nao da o total do "
                  f"documento ({total_documento:.2f}) — algum bloco ficou de fora")

    # Nem todo bloco imprime a linha "SALDO ANTERIOR". Quando falta, o saldo e
    # deduzido do total da ultima fatura fechada do mesmo cartao, e so e aceito
    # se com ele o subtotal do bloco fechar — se nao fechar, o bloco continua
    # marcado como divergente em vez de entrar com numero inventado.
    try:
        fechadas = json.load(open('/tmp/bradesco.json', encoding='utf-8'))
    except Exception:
        fechadas = []
    # O /tmp so tem o que a ultima leitura de fatura produziu. A lista completa
    # do que ja esta gravado esta no proprio financeiro.json — sem ela, um
    # extrato em aberto de um cartao cuja fatura nao foi relida agora fica sem
    # saldo anterior e e marcado como divergente sem motivo.
    try:
        import os
        base = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                           '..', 'data', 'financeiro.json'), encoding='utf-8'))
        for f in base.get('faturas_cartao', []):
            if f.get('total_fatura') is None or not f.get('vencimento'):
                continue
            v = f['vencimento']  # ja vem em AAAA-MM-DD
            fechadas.append({'cartao': f['cartao'], 'total_declarado': f['total_fatura'],
                             'vencimento': f"{v[8:10]}/{v[5:7]}/{v[:4]}"})
    except Exception:
        pass
    # A fatura que carrega o saldo anterior e a ultima que venceu ANTES deste
    # ciclo — nao a mais recente que existir na base. Com o financeiro.json
    # inteiro em maos, a fatura do proprio ciclo (ou uma posterior) ja pode estar
    # gravada, e usa-la faria o bloco nunca fechar.
    def chave(venc_br):
        return venc_br[6:] + venc_br[3:5] + venc_br[:2]

    def ultima_antes(cartao, venc_iso_bloco):
        limite = venc_iso_bloco[:4] + venc_iso_bloco[5:7] + venc_iso_bloco[8:10]
        melhor = None
        for f in fechadas:
            if f['cartao'] != cartao or f.get('total_declarado') is None: continue
            k = chave(f['vencimento'])
            if k >= limite: continue
            if melhor is None or k > chave(melhor['vencimento']):
                melhor = f
        return melhor

    for b in blocos:
        if 'saldo_anterior' not in b and b['subtotal'] is not None:
            soma = round(sum(i['valor'] for i in b['itens']), 2)
            deduzido = (ultima_antes(b['cartao'], b['vencimento']) or {}).get('total_declarado')
            if deduzido and abs(deduzido + soma - b['subtotal']) < 0.02:
                b['saldo_anterior'] = deduzido
                b['saldo_anterior_deduzido'] = True
                print(f"  ! {b['cartao']}: saldo anterior nao vem no extrato, deduzido da "
                      f"ultima fatura fechada ({deduzido:.2f}) — com ele o bloco fecha")
    # **Quando NENHUM bloco imprime subtotal, o documento ainda pode se provar.**
    #
    # Se `soma dos saldos anteriores + soma de todos os itens` da o total
    # declarado, cada bloco fecha por construcao e o subtotal de cada um e
    # `saldo anterior + soma dele`. O que se deriva e conferido contra um numero
    # que o documento IMPRIME — e a mesma disciplina do saldo anterior deduzido
    # logo acima: derivar so vale se com o valor derivado o documento fechar.
    #
    # Isto nasceu do extrato de 23/12, em que recusar o documento inteiro por
    # nao achar um campo deixava de fora o ciclo que ela vai pagar:
    # 3.367,94 + 957,32 + 30,38 + 296,88 = 4.652,52, ao centavo.
    if total_documento is not None and blocos and all(b['subtotal'] is None for b in blocos):
        soma_geral = round(sum(b.get('saldo_anterior', 0.0) for b in blocos)
                           + sum(i['valor'] for b in blocos for i in b['itens']), 2)
        if abs(soma_geral - total_documento) < 0.02:
            print(f"  ! nenhum bloco imprime subtotal; a soma dos blocos da o total "
                  f"declarado ({total_documento:.2f}) ao centavo, entao o subtotal de "
                  f"cada um e derivado — conferido contra o que o documento imprime")
            for b in blocos:
                b['subtotal'] = round(b.get('saldo_anterior', 0.0)
                                      + sum(i['valor'] for i in b['itens']), 2)
                b['subtotal_derivado_do_documento'] = True
        elif len(blocos) == 1 and 'saldo_anterior' not in blocos[0]:
            # Um cartao so no documento e o saldo anterior nao impresso: ele e
            # o que falta para a soma dar o total declarado. Isso sozinho seria
            # numero inventado, entao so vale se bater com a ULTIMA FATURA
            # FECHADA deste cartao — duas fontes independentes dizendo o mesmo.
            b0 = blocos[0]
            soma_itens = round(sum(i['valor'] for i in b0['itens']), 2)
            falta = round(total_documento - soma_itens, 2)
            anterior = (ultima_antes(b0['cartao'], b0['vencimento']) or {}).get('total_declarado')
            if anterior is not None and abs(anterior - falta) < 0.02:
                print(f"  ! {b0['cartao']}: saldo anterior nao vem impresso; o total do "
                      f"documento pede {falta:.2f} e a ultima fatura fechada deste cartao "
                      f"e {anterior:.2f} — batem, entao e esse")
                b0['saldo_anterior'] = falta
                b0['saldo_anterior_deduzido'] = True
                b0['subtotal'] = total_documento
                b0['subtotal_derivado_do_documento'] = True
            else:
                print(f"  ! nenhum bloco imprime subtotal e a soma deles ({soma_geral:.2f}) "
                      f"nao da o total declarado ({total_documento:.2f}); o saldo anterior que "
                      f"faltaria ({falta:.2f}) nao bate com a ultima fatura fechada "
                      f"({anterior}) — nao da para derivar")
        else:
            print(f"  ! nenhum bloco imprime subtotal e a soma deles ({soma_geral:.2f}) "
                  f"nao da o total declarado ({total_documento:.2f}) — nao da para derivar")

    for b in blocos:
        b.setdefault('saldo_anterior', 0.0)
        soma = round(sum(i['valor'] for i in b['itens']), 2)
        b['soma_itens'] = soma
        b['total_declarado'] = b['subtotal']
        esperado = round(b['saldo_anterior'] + soma, 2)
        b['confere'] = b['subtotal'] is not None and abs(esperado - b['subtotal']) < 0.02
        b['soma_compras'] = round(sum(i['valor'] for i in b['itens'] if i['valor'] > 0), 2)
    return blocos

# O dia do vencimento NAO e constante: o Bradesco mudou do dia 15 para o dia 28
# entre out e nov/26, e o leitor continuou deduzindo o ciclo pelo "proximo dia
# 15" — apontou 15/01/2027 para um ciclo que vence 28/01. Quem sabe o dia e a
# ultima fatura fechada que ja foi lida.
def dia_de_vencimento_atual(padrao=15):
    try:
        fechadas = json.load(open('/tmp/bradesco.json', encoding='utf-8'))
    except Exception:
        return padrao
    # O vencimento vem como DD/MM/AAAA, que NAO ordena como texto: '28/12/2026'
    # viria antes de '15/09/2026' por comecar com 1. Ordena pelo ISO.
    def iso(v):
        p = str(v).split('/')
        return f'{p[2]}-{p[1]}-{p[0]}' if len(p) == 3 else ''
    venc = sorted((f.get('vencimento') or '') for f in fechadas if f.get('vencimento'))
    venc = sorted(venc, key=iso)
    if not venc:
        return padrao
    try:
        return int(str(venc[-1]).split('/')[0])
    except Exception:
        return padrao


# **Qual ciclo este extrato e a previa nao se deduz do calendario.**
#
# A regra antiga era "o que vence no proximo dia N depois da data do extrato", e
# ela supoe que a fatura fecha no dia do vencimento. O Bradesco fecha antes: o
# extrato de 23/12 convive com a fatura de 28/12 JA FECHADA, entao o que esta
# enchendo e o ciclo seguinte, nao aquele.
#
# Quem responde e a fatura fechada mais recente que ja foi lida: o ciclo em
# aberto e o DEPOIS dela. E o documento confirma por conta propria — o saldo
# anterior do extrato de 23/12 e 3.367,94, exatamente o total do documento de
# dezembro.
# **Por CARTAO, nao global.** Nem todo documento vence no mesmo dia: o 0013
# continua no dia 15 e o 3987 passou para o 28 em nov/26. Uma unica resposta
# para todos carimbaria o ciclo do Amazon com o vencimento do Visa.
def ciclo_depois_da_ultima_fechada(cartao=None):
    try:
        fechadas = json.load(open('/tmp/bradesco.json', encoding='utf-8'))
    except Exception:
        return None, None
    def iso(v):
        p = str(v).split('/')
        return f'{p[2]}-{p[1]}-{p[0]}' if len(p) == 3 else ''
    alvo = [f for f in fechadas
            if f.get('vencimento') and (cartao is None or str(f.get('cartao')) == str(cartao))]
    # Cartao que nunca teve fatura fechada propria — o 8960 so apareceu em ciclo
    # aberto — segue o ciclo do cartao com que e COBRADO: e o mesmo documento,
    # com o mesmo vencimento.
    if not alvo and cartao is not None:
        try:
            cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                              '..', 'data', 'configuracoes.json'), encoding='utf-8'))
            junto = next((c.get('agrupa_cobranca_com') for c in cfg.get('cartoes', [])
                          if str(c.get('final')) == str(cartao)), None)
        except Exception:
            junto = None
        if junto:
            return ciclo_depois_da_ultima_fechada(junto)
    if not alvo:
        return None, None
    ultimo = sorted(alvo, key=lambda f: iso(f['vencimento']))[-1]
    d, mm, aa = (int(x) for x in str(ultimo['vencimento']).split('/'))
    mm += 1
    if mm > 12:
        mm, aa = 1, aa + 1
    return f'{MES[mm-1]}/{str(aa)[2:]}', f'{aa}-{mm:02d}-{d:02d}'


if __name__ == '__main__':
    todos = []
    dia = dia_de_vencimento_atual()
    for pdf in [a for a in sys.argv[1:] if a.endswith('.pdf')]:
        for b in ler(pdf, dia_venc=dia):
            # O ciclo e corrigido por CARTAO depois da leitura: so aqui se sabe
            # de qual numero o bloco e, e cada documento tem seu vencimento.
            m_c, v_c = ciclo_depois_da_ultima_fechada(b['cartao'])
            if m_c and (b['mes'] != m_c or b['vencimento'] != v_c):
                print(f"  {b['cartao']}: ciclo corrigido para {m_c}, vence {v_c} "
                      f"(o seguinte a ultima fatura fechada deste cartao)")
                b['mes'], b['vencimento'] = m_c, v_c
            todos.append(b)
            print(f"{b['cartao']} {b['mes']} n={len(b['itens']):3d} saldo_ant={b['saldo_anterior']:8.2f} "
                  f"soma={b['soma_itens']:9.2f} subtotal={b['subtotal']} "
                  f"{'CONFERE' if b['confere'] else '<<< NAO FECHA'}")
    json.dump(todos, open('/tmp/bradesco-abertos.json','w'), ensure_ascii=False, indent=1)
