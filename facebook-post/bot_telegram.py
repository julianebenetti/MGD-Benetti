#!/usr/bin/env python3
"""
Bot do Telegram para o robô do Facebook: uma ABA (tópico) por Página.

Você manda uma FOTO com o nome do produto e o link na legenda numa aba; o robô enfileira, posta na Página certa
(foto + link na legenda + link no 1º comentário), respeitando limite por dia, intervalo e horário, e avisa na aba.

Segurança: por padrão o robô NÃO posta de verdade (modo teste). Só posta com BOT_ENVIAR=sim no .env.
Comandos (em qualquer aba): /aqui bbc · /fila · /pausar · /retomar · /limpar sim · /status · /ajuda
"""
import json, os, random, re, sys, time, urllib.error, urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import facebook_post as fp
import shopee_link

AQUI = fp.AQUI
BR = ZoneInfo("America/Sao_Paulo")
URL_RE = re.compile(r"https?://\S+")
ERRO_DE_LIMITE = re.compile(r"too many actions|spam|restrict|request limit|rate limit|2207042|2207051|\(#4\)|\(#17\)|\(#32\)|\(#368\)", re.I)


# Modelos de legenda e de 1º comentário: o robô sorteia um por post (sem repetir o último da mesma Página).
# {produto} = o texto que você escreveu na legenda (ou o nome oficial); {link} = seu link de afiliado.
# Para trocar, use "legendas" e "comentarios" por Página no config-bot.json.
LEGENDAS_PADRAO = [
    "Achei na Shopee: {produto} 😍{prova}\n\n👉 Link aqui 👇\n{link}\n\n{hashtags}\n\n⚠️ Link de afiliado. Preço e estoque podem mudar.",
    "{produto} ✨{prova}\n\n🛒 Confira aqui 👇\n{link}\n\n{hashtags}\n\n⚠️ Contém link de afiliado.",
    "Olha que achado! 😍\n{produto}{prova}\n\n👉 Link aqui 👇\n{link}\n\n{hashtags}\n\n⚠️ Link de afiliado; o preço pode mudar.",
    "{produto}\n\n🛒 Compre aqui: {link}\n\n⚠️ Link de afiliado. Preço e estoque podem mudar.",
    "Olha que achado! 😍\n{produto}\n\n👉 Veja no link: {link}\n\n⚠️ Contém link de afiliado. Valores sujeitos a alteração.",
    "{produto}\n\n✨ Separei esse pra você. Confira: {link}\n\n⚠️ Link de afiliado; o preço pode mudar.",
    "Achadinho do dia 🛍️\n\n{produto}\n\n🔗 {link}\n\n⚠️ Link de afiliado. Confira o preço atual na loja.",
    "{produto}\n\nGostou? É só tocar no link 👇\n{link}\n\n⚠️ Este post tem link de afiliado.",
    "Quem aí estava procurando isso? 👀\n{produto}\n\n🛒 {link}\n\n⚠️ Link de afiliado. Preço e estoque sujeitos a mudança.",
    "{produto}\n\n💡 Vale dar uma olhada: {link}\n\n⚠️ Link de afiliado, o preço pode variar.",
]
COMENTARIOS_PADRAO = [
    "Compre aqui 👇\n{link}",
    "👉 Link do produto 👇\n{link}",
    "🛒 Compre aqui: {link}",
    "👉 O link do produto: {link}",
    "🔗 Veja o preço atual: {link}",
    "Link pra você conferir: {link}",
    "🛍️ Aqui está o link: {link}",
]


# Classificação por nicho (palavras do nome oficial do produto). A Página marcada como "resto" fica com tudo que não casar.
# Para ajustar, use "palavras" por Página no config-bot.json (substitui a lista padrão daquela Página).
NICHOS_PADRAO = {
    "bbc": ["casa", "decor", "cozinha", "organiz", "utensil", "panela", "frigideira", "fritadeira", "banheiro", "quarto", "sala", "cama", "mesa", "banho",
            "toalha", "lencol", "edredom", "colcha", "travesseiro", "tapete", "cortina", "luminaria", "abajur", "prateleira", "armario", "movel", "aparador",
            "estante", "rack", "sapateira", "cabideiro", "jardim", "vaso", "limpeza", "vassoura", "rodo", "balde", "espelho", "quadro", "gaveta", "pote",
            "marmita", "garrafa", "copo", "caneca", "talher", "prato", "tigela", "assadeira", "forma", "escorredor", "lixeira", "varal", "cesto", "nicho"],
    "vea": ["vestido", "blusa", "blusinha", "calca", "saia", "short", "conjunto", "macaquinho", "macacao", "bolsa", "mochila", "sapato", "tenis", "sandalia",
            "chinelo", "rasteira", "biquini", "maio", "lingerie", "calcinha", "sutia", "pijama", "moda", "maquiagem", "batom", "base", "po compacto", "rimel",
            "cilios", "sobrancelha", "cabelo", "shampoo", "condicionador", "escova", "chapinha", "secador", "skincare", "creme", "hidratante", "serum", "perfume",
            "esmalte", "unha", "brinco", "colar", "pulseira", "anel", "relogio", "camisa", "camiseta", "jaqueta", "casaco", "cardigan", "regata", "cropped", "legging"],
}


GUIA = [
"""🤖 ROBÔ DO FACEBOOK — GUIA (1/2)

📥 COMO MANDAR UM PRODUTO
Mande uma FOTO ou um VÍDEO (até 20 MB) com a legenda: o nome/descrição do produto + o link da Shopee.
• Na aba da Página: vai para aquela Página.
• Na aba ENTRADA: eu escolho a Página pelo tipo de produto.
• Na aba Envios da Shopee Vídeo (se ligada): eu copio sozinho para a Entrada.
O link sai com o seu sub-ID (facebook-sigla-produto). Reação na sua mensagem: 👀 na fila · 👍 postado · 👎 falhou.

⚙️ LIGAR AS ABAS (uma vez, dentro de cada aba)
/aqui bbc — esta aba é da Benetti Best Choice
/aqui vea — esta aba é da Vem Economizar Achadinhos
/aqui vip — esta aba é da Vemeconomizarvip
/aqui entrada — esta aba é a ENTRADA (eu escolho a Página)
/aqui postados — esta aba guarda o que já foi postado

👀 CONSULTAR
/fila — o que está esperando nesta aba (na Entrada: o resumo de todas as Páginas)
/postados — últimos postados desta Página (no Geral: de todas). Ex.: /postados 20
/desempenho — alcance, reações, comentários e compartilhamentos dos últimos posts. Ex.: /desempenho 10
/status — resumo de todas as Páginas (ativa/pausada, fila, quantos postou hoje)""",
"""🤖 ROBÔ DO FACEBOOK — GUIA (2/2)

🎛️ CONTROLAR
/pausar — para os posts desta Página até /retomar
/retomar — volta a postar (também tira a pausa automática)
/limpar sim — cancela TUDO que está na fila desta Página (sem a palavra "sim" ele só pergunta)
/mudar vea — RESPONDENDO a um vídeo/foto da fila, troca a Página dele (use bbc, vea ou vip)

📡 LER A ABA ENVIOS DA SHOPEE VÍDEO
/fonte — mande DENTRO da aba Envios do grupo da Shopee Vídeo (o bot precisa estar nesse grupo): liga a leitura. /fonte desligar para parar.

📁 ARQUIVAR O QUE JÁ FOI POSTADO
/arquivar — leva para a aba Postados (e tira da aba da Página) o que o robô já postou antes da aba existir. Faz 15 por vez: mande de novo até terminar.

📚 AJUDA
/comandos ou /ajuda — mostra este guia aqui
/fixar — posta este guia na aba Geral e fixa lá

🛡️ O QUE O ROBÔ FAZ SOZINHO
• Limite de posts por Página por dia, com intervalo entre eles e só dentro do horário configurado.
• Legenda e comentário variam a cada post; o link tem o seu sub-ID.
• Se a Meta pedir calma, ele pausa a Página; 3 pausas seguidas param tudo até você usar /retomar.
• Link repetido na mesma Página não é postado de novo.
• Depois de postar, o vídeo/foto vai para a aba Postados e some da aba da Página.

💡 DICAS
• Escreva na legenda 1 ou 2 frases suas sobre o produto: deixa cada post diferente.
• Se errar a Página, responda ao item e mande /mudar.
• Para ver as vendas: relatório da Shopee, filtrando o sub-ID por "facebook".""",
]

MENU = [("comandos", "Mostra o guia de comandos"), ("fila", "O que está esperando nesta aba"), ("postados", "Últimos postados"),
        ("desempenho", "Alcance e reações dos últimos posts"), ("status", "Resumo de todas as Páginas"), ("pausar", "Pausa esta Página"),
        ("retomar", "Volta a postar"), ("limpar", "Esvazia a fila desta Página (use: /limpar sim)"), ("mudar", "Troca a Página de um item (responda a ele)"), ("arquivar", "Leva o que já foi postado para a aba Postados"),
        ("aqui", "Liga esta aba: bbc, vea, vip, entrada ou postados"), ("fixar", "Posta o guia no Geral e fixa")]


def _norm(t):
    import unicodedata
    return re.sub(r"[^a-z0-9 ]+", " ", unicodedata.normalize("NFKD", (t or "").lower()).encode("ascii", "ignore").decode())


def pontuar(nome, palavras):
    """Quantas palavras da lista aparecem no nome (início de palavra), devolvendo também a primeira que casou."""
    n = " " + _norm(nome)
    achadas = [w for w in palavras if (" " + _norm(w)) in n]
    return len(achadas), (achadas[0] if achadas else "")


def prova_social(nota, vendas):
    """'\nNota 4.7 ⭐ e mais de 50 mil vendidos' só com dados reais da Shopee (nota >= 4 e vendas >= 100); senão, vazio."""
    try:
        n, v = float(nota), int(float(vendas))
    except (TypeError, ValueError):
        return ""
    if n < 4.0 or v < 100:
        return ""
    qtd = f"{v // 1000} mil" if v >= 1000 else f"{v // 100 * 100}"
    return f"\nNota {n:.1f}".replace(".", ",") + f" ⭐ e mais de {qtd} vendidos"


def hashtags_do_produto(nome, extras):
    import unicodedata
    t = unicodedata.normalize("NFKD", nome or "").encode("ascii", "ignore").decode().lower()
    palavras = []
    for w in re.findall(r"[a-z0-9]+", t):
        if len(w) >= 4 and not w.isdigit() and w not in palavras and w not in ("para", "com", "cada", "kit", "unidades"):
            palavras.append(w)
    tags = ["#achadinhosshopee"] + [f"#{w}" for w in palavras[:3]] + [h if h.startswith("#") else f"#{h}" for h in (extras or [])]
    vistos = []
    for h in tags:
        if h.lower() not in [x.lower() for x in vistos]:
            vistos.append(h)
    return " ".join(vistos[:7])


def sortear(opcoes, ultimo):
    """Escolhe um modelo diferente do último usado (se houver mais de um)."""
    import random
    candidatos = [o for o in opcoes if o != ultimo] or list(opcoes)
    return random.choice(candidatos)


def agora():
    return datetime.now(BR)


def carregar_config():
    fp.carregar_env()
    e = os.environ.get

    def ni(chave, padrao):
        """Número inteiro do .env; se estiver escrito errado (ex.: texto no lugar do número) avisa e usa o padrão em vez de derrubar o robô."""
        bruto = (e(chave, "") or "").strip()
        try:
            return int(bruto) if bruto else int(padrao)
        except ValueError:
            print(f"⚠️ {chave}={bruto!r} não é um número; usando {padrao}.", file=sys.stderr, flush=True)
            return int(padrao)

    ini_t, _, fim_t = (e("BOT_JANELA", "8-22") or "8-22").partition("-")
    try:
        janela = (int(ini_t), int(fim_t))
    except ValueError:
        print(f"⚠️ BOT_JANELA={e('BOT_JANELA')!r} inválida (use assim: 6-23); usando 8-22.", file=sys.stderr, flush=True)
        janela = (8, 22)
    try:
        pausa = float(e("BOT_PAUSA_HORAS", "6"))
    except ValueError:
        print("⚠️ BOT_PAUSA_HORAS inválido; usando 6.", file=sys.stderr, flush=True)
        pausa = 6.0
    return {
        "tg_token": e("TG_BOT_TOKEN", ""),
        "tg_chat": ni("TG_CHAT_ID", 0),
        "tg_base": e("TG_BASE", "https://api.telegram.org"),
        "usuarios": {int(x) for x in e("TG_USUARIOS", "").split(",") if x.strip().lstrip("-").isdigit()},
        "enviar": e("BOT_ENVIAR", "nao").strip().lower() in ("sim", "1", "true", "yes"),
        "janela": janela,
        "limite_dia": ni("BOT_LIMITE_DIA", 3),
        "limite_max": ni("BOT_LIMITE_MAX", ni("BOT_LIMITE_DIA", 3)),
        "aumento_dia": ni("BOT_AUMENTO_DIA", 0),
        "converter": e("BOT_CONVERTER_SHOPEE", "sim").strip().lower() in ("sim", "1", "true", "yes"),
        "intervalo_min": ni("BOT_INTERVALO_MIN", 120),
        "variacao_min": ni("BOT_VARIACAO_MIN", 10),
        "mover": e("BOT_MOVER_POSTADOS", "mover").strip().lower(),  # mover | copiar | nao
        "entrada_mover": e("BOT_ENTRADA_MOVER", "sim").strip().lower() in ("sim", "1", "true", "yes"),
        "fonte_chat": ni("TG_FONTE_CHAT_ID", 0),   # grupo da Shopee Vídeo (só leitura)
        "fonte_topico": ni("TG_FONTE_TOPICO", 0),  # aba "Envios" desse grupo (0 = qualquer aba)
        "max_fila": ni("BOT_MAX_FILA", 30),
        "max_por_produto": ni("BOT_MAX_POR_PRODUTO", 5),
        "max_tentativas": ni("BOT_MAX_TENTATIVAS", 3),
        "pausa_horas": pausa,
        "dados": Path(e("BOT_DADOS", str(AQUI / "dados.json"))),
        "paginas": Path(e("BOT_PAGINAS", str(AQUI / "paginas.json"))),
        "config": Path(e("BOT_CONFIG", str(AQUI / "config-bot.json"))),
    }


class Bot:
    def __init__(self, cfg):
        self.c = cfg
        self.paginas = fp.ler_json(cfg["paginas"], {})      # chave -> {page_id, nome, token}
        self.extra = fp.ler_json(cfg["config"], {})         # chave -> {nicho, limite_dia, intervalo_min, legenda, comentario}
        self.d = fp.ler_json(cfg["dados"], {"offset": 0, "paginas": {}, "fila": [], "postados": []})
        if cfg["dados"].exists():
            self.exportar()

    # ---------- infraestrutura ----------
    def salvar(self):
        tmp = Path(str(self.c["dados"]) + ".tmp")
        tmp.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.c["dados"])
        self.exportar()

    def exportar(self):
        """Grava publico/postados.json (sem tokens nem caminhos) para a aba "Postados" da agenda ler."""
        try:
            pasta = AQUI / "publico"
            pasta.mkdir(exist_ok=True)
            por_id = {p["id"]: p for p in self.d["postados"]}
            itens = []
            for i in self.d["fila"]:
                if i["status"] == "cancelado":
                    continue
                p = por_id.get(i["id"], {})
                itens.append({
                    "id": i["id"], "pagina": i["pagina"], "tipo": i.get("tipo", "foto"),
                    "produto": (i.get("produto") or "").strip().splitlines()[0][:120] if (i.get("produto") or "").strip() else "",
                    "subid": i.get("subid", ""), "link": i.get("link", ""),
                    "url_post": p.get("url") or (f"https://www.facebook.com/{p['post_id']}" if p.get("post_id") else ""),
                    "quando": p.get("quando") or i.get("criado"), "status": i["status"],
                    "comentario_ok": p.get("comentario_ok", True), "simulado": bool(p.get("simulado")),
                    "desempenho": {k: v for k, v in (p.get("desempenho") or {}).items() if k in ("alcance", "reacoes", "comentarios", "compartilhamentos", "medido")}})
            itens.sort(key=lambda x: x["quando"] or "", reverse=True)
            # ritmo e fila de cada Página (a fila é contada na lista inteira, não nos 300 itens exportados) para a agenda calcular o estoque de vídeos
            ini, fim = self.c["janela"]
            ritmo = {}
            for k in self.paginas:
                reg = self.d["paginas"].get(k) or {}
                folga = (self.intervalo(k) + self.c["variacao_min"] / 2) or 1
                reais = [p for p in self.d["postados"] if p["pagina"] == k and not p.get("simulado")]
                hoje_d = agora().date()

                def dia_de(p):
                    try:
                        return datetime.fromisoformat(p["quando"]).astimezone(BR).date()
                    except (KeyError, TypeError, ValueError):
                        return None
                serie = [sum(1 for p in reais if dia_de(p) == hoje_d - timedelta(days=d)) for d in range(6, -1, -1)]
                tipos = {i["id"]: i.get("tipo", "foto") for i in self.d["fila"] if i["pagina"] == k}
                medidos = [p["desempenho"] for p in reais if (p.get("desempenho") or {}).get("reacoes") is not None]
                alcances = [x["alcance"] for x in medidos if x.get("alcance") is not None]
                estat = {"postados_total": len(reais), "postados_7d": sum(serie), "serie_7d": serie,
                         "videos": sum(1 for p in reais if tipos.get(p["id"]) == "video"), "fotos": sum(1 for p in reais if tipos.get(p["id"]) != "video"),
                         "ultimo_post": max((p["quando"] for p in reais), default=None),
                         "falhas": sum(1 for i in self.d["fila"] if i["pagina"] == k and i["status"] == "falhou"),
                         "medidos": len(medidos), "alcance_medio": round(sum(alcances) / len(alcances)) if alcances else None,
                         "reacoes_total": sum(x.get("reacoes") or 0 for x in medidos)}
                ritmo[k] = {"limite_dia": self.limite(k), "capacidade_dia": max(0, min(self.limite(k), int((fim - ini) * 60 // folga))),
                            "intervalo_min": self.intervalo(k), "janela": [ini, fim], "pendentes": len(self.pendentes(k)),
                            "postados_hoje": self.postados_hoje(k), "ligada": bool(reg.get("topic")), **estat,
                            "pausada": bool(reg.get("pausado")) or reg.get("pausa_ate", 0) > time.time()}
            dados = {"atualizado": agora().isoformat(timespec="seconds"),
                     "paginas": {k: {"nome": v.get("nome", k), "nicho": self.extra.get(k, {}).get("nicho", "")} for k, v in self.paginas.items()},
                     "ritmo": ritmo,
                     "itens": itens[:300]}
            tmp = pasta / "postados.json.tmp"
            tmp.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, pasta / "postados.json")
        except Exception as e:
            print("não consegui exportar o histórico:", e, file=sys.stderr)

    def tg(self, metodo, dados=None, espera=60):
        req = urllib.request.Request(
            f"{self.c['tg_base']}/bot{self.c['tg_token']}/{metodo}",
            data=json.dumps(dados or {}).encode(), headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=espera) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Telegram respondeu {e.code}: {e.read().decode(errors='replace')[:200]}")

    def dizer(self, thread, texto, reply_to=None, chat=None):
        d = {"chat_id": chat or self.c["tg_chat"], "text": texto, "disable_web_page_preview": True}
        if thread:
            d["message_thread_id"] = thread
        if reply_to:
            d["reply_to_message_id"] = reply_to
            d["allow_sending_without_reply"] = True
        try:
            return (self.tg("sendMessage", d).get("result") or {}).get("message_id")
        except Exception as e:
            print("não consegui avisar no Telegram:", e, file=sys.stderr)

    def reagir(self, message_id, emoji):
        """👀 na fila · 👍 postado · 👎 falhou. Sem emoji = tira a reação. Se o Telegram recusar, ignora."""
        if not message_id:
            return
        try:
            self.tg("setMessageReaction", {"chat_id": self.c["tg_chat"], "message_id": message_id,
                                           "reaction": [{"type": "emoji", "emoji": emoji}] if emoji else []})
        except Exception as e:
            print("reação não aplicada:", e, file=sys.stderr)

    def baixar(self, file_id, nome):
        info = self.tg("getFile", {"file_id": file_id})["result"]
        url = f"{self.c['tg_base']}/file/bot{self.c['tg_token']}/{info['file_path']}"
        pasta = AQUI / "imagens"
        pasta.mkdir(exist_ok=True)
        destino = pasta / f"{nome}{Path(info['file_path']).suffix or '.jpg'}"
        with urllib.request.urlopen(url, timeout=180) as r:
            destino.write_bytes(r.read())
        return str(destino)

    # ---------- regras por Página ----------
    def nome(self, chave):
        return self.paginas.get(chave, {}).get("nome", chave)

    def limite(self, chave):
        """Posts por dia. Com BOT_AUMENTO_DIA > 0 o limite sobe devagar (aquecimento) até BOT_LIMITE_MAX."""
        ex = self.extra.get(chave, {})
        base = int(ex.get("limite_dia", self.c["limite_dia"]))
        maximo = int(ex.get("limite_max", self.c["limite_max"]))
        aumento = int(ex.get("aumento_dia", self.c["aumento_dia"]))
        if aumento <= 0 or maximo <= base:
            return base
        inicio = self.d["paginas"].get(chave, {}).get("inicio")
        dias = (agora().date() - date.fromisoformat(inicio)).days if inicio else 0
        return min(maximo, base + aumento * max(0, dias))

    def intervalo(self, chave):
        return int(self.extra.get(chave, {}).get("intervalo_min", self.c["intervalo_min"]))

    def chave_da_aba(self, thread):
        for k, v in self.d["paginas"].items():
            if v.get("topic") == thread and thread:
                return k
        return None

    def classificar(self, nome):
        """Devolve (Página, motivo). Vence quem tiver mais palavras no nome; sem nenhuma, vai para a Página 'resto'."""
        placar = []
        for k in self.paginas:
            if self.extra.get(k, {}).get("resto"):
                continue
            ex = self.extra.get(k, {})
            palavras = ex["palavras"] if "palavras" in ex else (NICHOS_PADRAO.get(k) or [])
            n, palavra = pontuar(nome, palavras)
            if n:
                placar.append((n, -list(self.paginas).index(k), k, palavra))
        if placar:
            _, _, k, palavra = max(placar)
            return k, f"palavra: {palavra}"
        resto = next((k for k in self.paginas if self.extra.get(k, {}).get("resto")), None) or ("vip" if "vip" in self.paginas else list(self.paginas)[-1])
        return resto, "sem nicho definido → resto"

    def pendentes(self, chave):
        return [i for i in self.d["fila"] if i["pagina"] == chave and i["status"] == "pendente"]

    def postados_hoje(self, chave):
        hoje = agora().date()
        return sum(1 for p in self.d["postados"] if p["pagina"] == chave and datetime.fromisoformat(p["quando"]).astimezone(BR).date() == hoje)

    def ultimo_post(self, chave):
        qs = [datetime.fromisoformat(p["quando"]) for p in self.d["postados"] if p["pagina"] == chave]
        return max(qs) if qs else None

    def estimar(self, chave):
        n = agora()
        ult = self.ultimo_post(chave)
        base = max(n, ult.astimezone(BR) + timedelta(minutes=self.intervalo(chave))) if ult else n
        ini, fim = self.c["janela"]
        if self.postados_hoje(chave) >= self.limite(chave) and base.date() == n.date():
            base = (n + timedelta(days=1)).replace(hour=ini, minute=5)
        if base.hour < ini:
            base = base.replace(hour=ini, minute=5)
        elif base.hour >= fim:
            base = (base + timedelta(days=1)).replace(hour=ini, minute=5)
        return ("hoje " if base.date() == n.date() else base.strftime("%d/%m ")) + base.strftime("%H:%M")

    # ---------- mensagens ----------
    def lote(self):
        r = self.tg("getUpdates", {"offset": self.d["offset"], "timeout": 25, "allowed_updates": ["message"]}, espera=40)
        for u in r.get("result", []):
            self.d["offset"] = u["update_id"] + 1
            try:
                self.mensagem(u.get("message"))
            except Exception as e:
                print("erro ao tratar mensagem:", e, file=sys.stderr)
        self.salvar()

    def fonte(self):
        """(grupo, aba) de onde ler os vídeos: o que foi ligado com /fonte na aba Envios, senão o do .env."""
        f = self.d.get("fonte") or {}
        return (f.get("chat") or self.c["fonte_chat"], f.get("topico") if f.get("chat") else self.c["fonte_topico"])

    def comando_fonte(self, m):
        """/fonte dentro da aba Envios do grupo da Shopee Vídeo liga a leitura daquela aba; /fonte desligar apaga."""
        chat, aba = m["chat"]["id"], m.get("message_thread_id")
        if self.c["usuarios"] and m.get("from", {}).get("id") not in self.c["usuarios"]:
            return
        arg = (m.get("text") or "").partition(" ")[2].strip().lower()
        if arg in ("desligar", "off", "parar"):
            self.d.pop("fonte", None)
            self.salvar()
            return self.dizer(aba, "⏹️ Parei de ler esta aba.", chat=chat)
        self.d["fonte"] = {"chat": chat, "topico": aba or 0}
        self.salvar()
        self.dizer(aba, "✅ Pronto: o robô do Facebook passa a ler os vídeos com link que você mandar NESTA aba e leva para a Entrada. " +
                        "Ele só lê: não apaga nem responde aqui. Para parar: /fonte desligar.", chat=chat)

    def da_fonte(self, m):
        """Vídeo/foto que VOCÊ mandou na aba Envios do grupo da Shopee Vídeo: copia para a aba Entrada e segue o fluxo normal."""
        aba = m.get("message_thread_id")
        f_chat, f_aba = self.fonte()
        if f_aba and aba != f_aba:
            return
        if self.c["usuarios"] and m.get("from", {}).get("id") not in self.c["usuarios"]:
            print(f"[Envios] ignorei: quem mandou não está em TG_USUARIOS", flush=True)
            return
        entrada = self.d.get("topico_entrada")
        doc = m.get("document") or {}
        tipo = "foto" if m.get("photo") else ("video" if (m.get("video") or str(doc.get("mime_type", "")).startswith("video/")) else None)
        texto = (m.get("caption") or "").strip()
        if not tipo:
            return  # texto puro, figurinha etc.: nem anota
        if not entrada:
            print("[Envios] ignorei: a aba Entrada ainda não foi ligada (mande /aqui entrada nela)", flush=True)
            return
        if not URL_RE.search(texto):
            print("[Envios] ignorei um vídeo/foto SEM link na legenda (o link precisa estar na legenda do próprio vídeo, não numa mensagem separada)", flush=True)
            return
        print(f"[Envios] recebi {tipo} com link; copiando para a Entrada", flush=True)
        try:
            novo = (self.tg("copyMessage", {"chat_id": self.c["tg_chat"], "from_chat_id": m["chat"]["id"], "message_id": m["message_id"],
                                            "message_thread_id": entrada}).get("result") or {}).get("message_id")
        except Exception as e:
            return self.dizer(entrada, f"⚠️ Não consegui copiar da Shopee Vídeo: {e}")
        m2 = dict(m)
        m2["chat"], m2["message_id"], m2["message_thread_id"] = {"id": self.c["tg_chat"]}, novo, entrada
        self.novo_item(entrada, m2, texto, tipo)

    def anotar_grupo_desconhecido(self, m):
        """Registra (uma vez por grupo/aba) onde o bot viu mensagens que não são do grupo do Facebook: serve para achar os números da aba Envios."""
        ch = m.get("chat", {})
        chave = (ch.get("id"), m.get("message_thread_id"))
        vistos = self.__dict__.setdefault("_vistos", set())
        if chave in vistos:
            return
        vistos.add(chave)
        print(f"[grupo visto] {ch.get('title') or ch.get('username') or '(privado)'} · TG_FONTE_CHAT_ID={ch.get('id')}" +
              (f" · TG_FONTE_TOPICO={m['message_thread_id']}" if m.get("message_thread_id") else ""), flush=True)

    def mensagem(self, m):
        f_chat, _ = self.fonte()
        if m and m.get("chat", {}).get("id") != self.c["tg_chat"] and (m.get("text") or "").strip().lower().split("@")[0].startswith("/fonte"):
            return self.comando_fonte(m)
        if f_chat and m and m.get("chat", {}).get("id") == f_chat:
            return self.da_fonte(m)
        if m and m.get("chat", {}).get("id") != self.c["tg_chat"]:
            self.anotar_grupo_desconhecido(m)
        if not m or m.get("chat", {}).get("id") != self.c["tg_chat"]:
            return
        self._resposta_a = (m.get("reply_to_message") or {}).get("message_id")
        if self.c["usuarios"] and m.get("from", {}).get("id") not in self.c["usuarios"]:
            return
        thread = m.get("message_thread_id")
        texto = (m.get("text") or m.get("caption") or "").strip()
        if texto.startswith("/"):
            return self.comando(thread, texto)
        if m.get("photo"):
            return self.novo_item(thread, m, texto, "foto")
        doc = m.get("document") or {}
        if m.get("video") or str(doc.get("mime_type", "")).startswith("video/"):
            return self.novo_item(thread, m, texto, "video")
        if (self.chave_da_aba(thread) or thread == self.d.get("topico_entrada")) and URL_RE.search(texto):
            self.dizer(thread, "📷 Mande a FOTO ou o VÍDEO do produto com o link na legenda.")

    def comando(self, thread, texto):
        cmd, _, arg = texto.partition(" ")
        cmd, arg = cmd.split("@")[0].lower(), arg.strip().lower()
        chave = self.chave_da_aba(thread)
        if cmd == "/fonte":
            return self.dizer(thread, "O /fonte deve ser mandado dentro da aba ENVIOS do grupo da Shopee Vídeo (não aqui). Lá ele liga a leitura dos vídeos.")
        if cmd == "/aqui" and arg == "entrada":
            if not thread:
                return self.dizer(thread, "Use /aqui entrada dentro da ABA que você criou para a entrada.")
            self.d["topico_entrada"] = thread
            return self.dizer(thread, "✅ Esta aba agora é a ENTRADA. Mande aqui o vídeo (ou foto) com o link e eu escolho a Página pelo tipo de produto." +
                              ("\n📡 Também leio a aba Envios da Shopee Vídeo." if self.fonte()[0] else ""))
        if cmd == "/mudar":
            return self.mudar(thread, arg)
        if cmd == "/arquivar":
            return self.arquivar(thread, arg)
        if cmd == "/fila" and thread and thread == self.d.get("topico_entrada"):
            linhas = ["📋 Fila por Página"] + [f"• {self.nome(k)}: {len(self.pendentes(k))} na fila · hoje {self.postados_hoje(k)}/{self.limite(k)}" for k in self.paginas]
            return self.dizer(thread, "\n".join(linhas))
        if cmd == "/aqui" and arg == "postados":
            if not thread:
                return self.dizer(thread, "Use /aqui postados dentro da ABA que você criou para os postados.")
            self.d["topico_postados"] = thread
            return self.dizer(thread, "✅ Esta aba agora é a dos POSTADOS. Tudo que for ao Facebook aparece aqui com o link do post" +
                              (" e some da aba da Página." if self.c["mover"] == "mover" else "."))
        if cmd == "/aqui":
            if not thread:
                return self.dizer(thread, "Use /aqui dentro de uma ABA (tópico), não no Geral.")
            if arg not in self.paginas:
                return self.dizer(thread, "Qual Página? Use /aqui " + " | ".join(self.paginas) + ".")
            for v in self.d["paginas"].values():
                if v.get("topic") == thread:
                    v["topic"] = None
            self.d["paginas"].setdefault(arg, {})["topic"] = thread
            self.dizer(thread, f"✅ Esta aba agora é da Página {self.nome(arg)}. Mande uma foto com o link na legenda.")
        elif cmd == "/status":
            self.dizer(thread, self.resumo())
        elif cmd == "/desempenho":
            self.desempenho(thread, chave, max(1, min(int(arg) if arg.isdigit() else 5, 10)))
        elif cmd == "/postados":
            n = int(arg) if arg.isdigit() else 10
            linhas = self.historico(chave, max(1, min(n, 30)))
            titulo = f"📜 Últimos postados — {self.nome(chave)}" if chave else "📜 Últimos postados — todas as Páginas"
            self.dizer(thread, titulo + "\n" + ("\n".join(linhas) if linhas else "Nada postado ainda."))
        elif cmd in ("/ajuda", "/start", "/help", "/comandos"):
            for parte in GUIA:
                self.dizer(thread, parte)
        elif cmd == "/fixar":
            primeiro = None
            for parte in GUIA:
                mid = self.dizer(None, parte)
                primeiro = primeiro or mid
            try:
                if primeiro:
                    self.tg("pinChatMessage", {"chat_id": self.c["tg_chat"], "message_id": primeiro, "disable_notification": True})
                self.dizer(thread, "📌 Guia postado e fixado na aba Geral." if thread else "📌 Guia fixado.")
            except Exception as e:
                self.dizer(thread, f"Postei o guia no Geral, mas não consegui fixar ({e}). Dê ao bot a permissão de 'Fixar mensagens'.")
        elif not chave:
            self.dizer(thread, "Esta aba ainda não está ligada a uma Página. Use /aqui " + " | ".join(self.paginas) + ".")
        elif cmd == "/fila":
            pend = self.pendentes(chave)
            linhas = [f"📋 {self.nome(chave)}: {len(pend)} na fila · hoje {self.postados_hoje(chave)}/{self.limite(chave)} · próximo ~{self.estimar(chave)}"]
            linhas += [f"{n}. {i['produto'].splitlines()[0][:60]}" for n, i in enumerate(pend[:10], 1)]
            if self.d["paginas"][chave].get("pausado"):
                linhas.append("⏸️ Página PAUSADA (use /retomar)")
            self.dizer(thread, "\n".join(linhas))
        elif cmd == "/pausar":
            self.d["paginas"][chave]["pausado"] = True
            self.dizer(thread, f"⏸️ {self.nome(chave)} pausada. Nada será postado até /retomar.")
        elif cmd == "/retomar":
            self.d["paginas"][chave]["pausado"] = False
            self.d["paginas"][chave]["pausa_ate"] = 0
            self.d["paginas"][chave]["pausas_seguidas"] = 0
            self.dizer(thread, f"▶️ {self.nome(chave)} retomada.")
        elif cmd == "/limpar":
            if arg != "sim":
                return self.dizer(thread, f"Isso cancela {len(self.pendentes(chave))} item(ns) da fila. Para confirmar: /limpar sim")
            n = 0
            for i in self.pendentes(chave):
                i["status"] = "cancelado"
                self.reagir(i.get("msg_id"), None)
                n += 1
            self.dizer(thread, f"🧹 {n} item(ns) cancelado(s).")
        else:
            self.dizer(thread, self.ajuda())

    METRICAS_ALCANCE = ("post_impressions_unique", "post_media_view", "post_impressions")

    def medir(self, chave, post_id):
        """Reações, comentários, compartilhamentos e alcance de um post. Cada parte que a Meta recusar fica de fora."""
        pg = self.paginas[chave]
        c = dict(fp.cfg())
        c.update(page_id=pg["page_id"], token=pg["token"])
        r = {}
        try:
            d = fp.api(c, "GET", post_id, {"fields": "reactions.summary(true).limit(0),comments.summary(true).limit(0),shares"})
            r["reacoes"] = d.get("reactions", {}).get("summary", {}).get("total_count")
            r["comentarios"] = d.get("comments", {}).get("summary", {}).get("total_count")
            r["compartilhamentos"] = (d.get("shares") or {}).get("count", 0)
        except Exception as e:
            r["erro"] = str(e)[:120]
        for metrica in self.METRICAS_ALCANCE:
            try:
                d = fp.api(c, "GET", f"{post_id}/insights", {"metric": metrica})
                vals = (d.get("data") or [{}])[0].get("values") or []
                if vals:
                    r["alcance"], r["metrica"] = vals[0].get("value"), metrica
                    break
            except Exception:
                continue
        r["medido"] = agora().isoformat(timespec="seconds")
        return r

    def desempenho(self, thread, chave, n):
        pend = [p for p in self.d["postados"] if (chave is None or p["pagina"] == chave) and p.get("post_id") and not p.get("simulado")]
        pend = sorted(pend, key=lambda p: p["quando"], reverse=True)[:n]
        if not pend:
            return self.dizer(thread, "Nada postado de verdade ainda para medir.")
        por_id = {i["id"]: i for i in self.d["fila"]}
        linhas, sem_alcance = [], False
        for p in pend:
            p["desempenho"] = self.medir(p["pagina"], p["post_id"])
            x = p["desempenho"]
            nome = (por_id.get(p["id"], {}).get("produto") or "?").splitlines()[0][:32]
            if x.get("erro") and x.get("reacoes") is None:
                linhas.append(f"• {nome}: não consegui medir ({x['erro']})")
                continue
            alc = f"👁 {x['alcance']}" if x.get("alcance") is not None else "👁 —"
            sem_alcance = sem_alcance or x.get("alcance") is None
            linhas.append(f"• {nome} [{self.nome(p['pagina'])}]: {alc} · ❤️ {x.get('reacoes', 0)} · 💬 {x.get('comentarios', 0)} · 🔁 {x.get('compartilhamentos', 0)}")
        self.salvar()
        rodape = "\n(— = a Meta não entregou o alcance desse post; vídeos e posts muito recentes costumam demorar.)" if sem_alcance else ""
        self.dizer(thread, "📈 Desempenho dos últimos posts\n" + "\n".join(linhas) + rodape)

    @staticmethod
    def resp(item, topic):
        return item.get("msg_id") if item.get("thread_origem") in (None, topic) else None

    def copiar_para_aba(self, item, destino):
        """Copia a foto/vídeo do item para a aba `destino` e apaga a mensagem antiga (e o aviso do bot). True se deu certo; se falhar, nada é apagado."""
        if not item.get("msg_id"):
            return False
        try:
            novo = (self.tg("copyMessage", {"chat_id": self.c["tg_chat"], "from_chat_id": self.c["tg_chat"], "message_id": item["msg_id"],
                                            "message_thread_id": destino}).get("result") or {}).get("message_id")
        except Exception as e:
            print("não consegui levar o item para a aba da Página:", e, file=sys.stderr)
            return False
        if not novo:
            return False
        antigos = (item.get("msg_id"), item.get("msg_bot"))
        item["msg_id"], item["thread_origem"], item["msg_bot"] = novo, destino, None
        for mid in antigos:
            if mid:
                try:
                    self.tg("deleteMessage", {"chat_id": self.c["tg_chat"], "message_id": mid})
                except Exception as e:
                    print("não consegui apagar a mensagem antiga:", e, file=sys.stderr)
        return True

    def mover_para_postados(self, item, pg, url_post, comentou, quando_dt=None):
        """Copia a foto/vídeo para a aba Postados (com sub-ID e link do post) e, no modo 'mover', apaga o original e o aviso de fila."""
        destino = self.d.get("topico_postados")
        modo = self.c["mover"]
        if not destino or modo == "nao" or not item.get("msg_id"):
            return False
        quando = (quando_dt or agora()).astimezone(BR).strftime("%d/%m %H:%M")
        legenda = f"✅ {pg.get('nome', '')} · {quando}\n{(item.get('produto') or '').splitlines()[0][:150] if item.get('produto') else ''}"
        if item.get("subid"):
            legenda += f"\nsub-ID: {item['subid']}"
        if url_post:
            legenda += f"\n{url_post}"
        if not comentou:
            legenda += "\n⚠️ sem o comentário com o link"
        try:
            self.tg("copyMessage", {"chat_id": self.c["tg_chat"], "from_chat_id": self.c["tg_chat"], "message_id": item["msg_id"],
                                    "message_thread_id": destino, "caption": legenda[:1000]})
        except Exception as e:
            print("não consegui copiar para a aba Postados:", e, file=sys.stderr)
            return False
        item["arquivado"] = True
        if modo == "mover":
            for mid in (item.get("msg_id"), item.get("msg_bot")):
                if mid:
                    try:
                        self.tg("deleteMessage", {"chat_id": self.c["tg_chat"], "message_id": mid})
                    except Exception as e:
                        print("não consegui apagar a mensagem original:", e, file=sys.stderr)
        return True

    def historico(self, chave, n):
        por_id = {i["id"]: i for i in self.d["fila"]}
        regs = sorted((p for p in self.d["postados"] if chave is None or p["pagina"] == chave), key=lambda p: p["quando"], reverse=True)[:n]
        linhas = []
        for p in regs:
            it = por_id.get(p["id"], {})
            quando = datetime.fromisoformat(p["quando"]).astimezone(BR).strftime("%d/%m %H:%M")
            nome = (it.get("produto") or "?").splitlines()[0][:40]
            base = f"{quando} {'🎬' if it.get('tipo') == 'video' else '🖼️'} {nome}" + (f" [{self.nome(p['pagina'])}]" if chave is None else "")
            if p.get("simulado"):
                linhas.append(f"🧪 {base} (teste, não foi ao Facebook)")
                continue
            url = p.get("url") or (f"https://www.facebook.com/{p['post_id']}" if p.get("post_id") else "")
            linhas.append(f"✅ {base}" + (f" · sub-ID {it['subid']}" if it.get("subid") else "") + (f"\n   {url}" if url else "") +
                          ("" if p.get("comentario_ok", True) else "\n   ⚠️ sem o comentário"))
        return linhas

    def arquivar(self, thread, arg):
        """/arquivar [n]: leva para a aba Postados (e tira da aba da Página) o que o robô já postou antes dessa aba existir."""
        if not self.d.get("topico_postados"):
            return self.dizer(thread, "Primeiro crie a aba Postados e mande /aqui postados nela.")
        if self.c["mover"] == "nao":
            return self.dizer(thread, "A aba Postados está desligada (BOT_MOVER_POSTADOS=nao).")
        por_id = {i["id"]: i for i in self.d["fila"]}
        todos = [(p, por_id[p["id"]]) for p in sorted(self.d["postados"], key=lambda x: x["quando"])
                 if p["id"] in por_id and not p.get("simulado") and p.get("post_id") and not por_id[p["id"]].get("arquivado")]
        lote = todos[:max(1, min(int(arg) if arg.isdigit() else 15, 30))]
        if not lote:
            return self.dizer(thread, "✅ Nada para arquivar: tudo que o robô postou já está na aba Postados.")
        feitos = falhos = 0
        for p, item in lote:
            pg = self.paginas.get(p["pagina"], {})
            if self.mover_para_postados(item, pg, p.get("url", ""), p.get("comentario_ok", True), datetime.fromisoformat(p["quando"])):
                feitos += 1
            else:
                item["arquivado"] = "indisponivel"  # a mensagem original não existe mais: não tenta de novo
                falhos += 1
            time.sleep(float(os.environ.get("BOT_PAUSA_ARQUIVAR", "3")))  # o Telegram limita mensagens por minuto num grupo
        self.salvar()
        restam = len(todos) - len(lote)
        self.dizer(thread, f"📁 Arquivados: {feitos}" + (f" · não encontrados: {falhos}" if falhos else "") +
                   (f"\nAinda faltam {restam}. Mande /arquivar de novo para continuar." if restam else "\n✅ Terminou."))

    def mudar(self, thread, arg):
        """/mudar vea — respondendo à foto/vídeo (ou ao aviso do bot): troca a Página de um item que ainda está na fila."""
        if arg not in self.paginas:
            return self.dizer(thread, "Use /mudar " + " | ".join(self.paginas) + " respondendo à foto/vídeo que está na fila.")
        alvo = getattr(self, "_resposta_a", None)
        item = next((i for i in self.d["fila"] if alvo and alvo in (i.get("msg_id"), i.get("msg_bot")) and i["status"] == "pendente"), None)
        if not item:
            return self.dizer(thread, "Não achei esse item na fila. Responda (deslizar → responder) à foto/vídeo ou ao aviso 'Na fila' e mande /mudar " + arg + ".")
        if item["pagina"] == arg:
            return self.dizer(thread, f"Esse item já está na {self.nome(arg)}.")
        if len(self.pendentes(arg)) >= self.c["max_fila"]:
            return self.dizer(thread, f"✋ A fila da {self.nome(arg)} está cheia.")
        aviso = ""
        if item.get("subid") and shopee_link.eh_shopee(item.get("link_original", "")) and shopee_link.disponivel():
            try:
                conv = shopee_link.converter(item["link_original"], arg, item.get("produto", ""))
                item["link"], item["subid"] = conv["link"], conv["subid"]
            except Exception as e:
                aviso = f"\n⚠️ Não consegui refazer o link com o sub-ID novo ({e}); ficou o anterior."
        item["pagina"] = arg
        destino = (self.d["paginas"].get(arg) or {}).get("topic")
        levou = bool(destino) and item.get("thread_origem") != destino and self.copiar_para_aba(item, destino)
        self.salvar()
        msg = f"🔀 Movido para {self.nome(arg)}." + (f" Novo sub-ID: {item['subid']}" if item.get("subid") and not aviso else "") + aviso
        if levou:
            item["msg_bot"] = self.dizer(destino, msg, reply_to=item["msg_id"])
            self.reagir(item["msg_id"], "👀")
            self.salvar()
        else:
            self.dizer(thread, msg, reply_to=alvo)

    def ajuda(self):
        return ("🤖 Robô do Facebook\n"
                "• Mande uma FOTO com o nome do produto e o link na legenda.\n"
                "• /fila — o que está esperando nesta aba\n"
                "• /postados — o que já foi pro Facebook (ex.: /postados 20)\n"
                "• /desempenho — alcance, reações e comentários dos últimos posts\n"
                "• 👀 na foto = na fila · 👍 = postado · 👎 = falhou\n"
                "• /pausar e /retomar — controla esta Página\n"
                "• /limpar sim — esvazia a fila desta aba\n"
                "• /status — resumo de todas as Páginas\n"
                "• /aqui " + " | ".join(self.paginas) + " — liga esta aba a uma Página\n"
                "• /aqui postados — liga esta aba como a dos postados (o que já saiu vai pra cá)\n"
                "• /aqui entrada — liga esta aba como a ENTRADA (eu escolho a Página pelo produto)\n"
                "• /mudar vea — respondendo a um item da fila, troca a Página dele\n"
                + ("" if self.c["enviar"] else "\n🧪 MODO TESTE: nada é postado de verdade."))

    def resumo(self):
        linhas = ["📊 Páginas" + ("" if self.c["enviar"] else " (MODO TESTE)")]
        for k in self.paginas:
            reg = self.d["paginas"].get(k, {})
            estado = "sem aba" if not reg.get("topic") else ("⏸️ pausada" if reg.get("pausado") or reg.get("pausa_ate", 0) > time.time() else "ativa")
            linhas.append(f"• {self.nome(k)}: {estado} · fila {len(self.pendentes(k))} · hoje {self.postados_hoje(k)}/{self.limite(k)}")
        return "\n".join(linhas)

    def novo_item(self, thread, m, texto, tipo="foto"):
        entrada = bool(thread) and thread == self.d.get("topico_entrada")
        chave = None if entrada else self.chave_da_aba(thread)
        if not chave and not entrada:
            return self.dizer(thread, "Esta aba ainda não está ligada a uma Página. Use /aqui " + " | ".join(self.paginas) + ".")
        links = URL_RE.findall(texto)
        if not links:
            return self.dizer(thread, "🔗 Falta o link do produto na legenda.")
        original = links[0].rstrip(".,);")
        nome_dado = re.sub(r"\n{3,}", "\n\n", URL_RE.sub("", texto)).strip()
        motivo = ""
        if entrada:
            nome_para_nicho = nome_dado
            if shopee_link.eh_shopee(original) and shopee_link.disponivel():
                try:
                    ids = shopee_link.extrair_ids(shopee_link.resolver(original)) or shopee_link.extrair_ids(original)
                    prod = shopee_link.produto(*ids) if ids else None
                    nome_para_nicho = ((prod or {}).get("productName") or "") + " " + nome_dado
                except Exception:
                    pass
            chave, motivo = self.classificar(nome_para_nicho)
        # arquivo do Telegram (foto ou vídeo) e a identidade dele: o mesmo arquivo reenviado é repetição; outro vídeo do mesmo produto não é
        arq = (m.get("video") or m.get("document") or {}) if tipo == "video" else (m["photo"][-1] if m.get("photo") else {})
        arquivo_id = arq.get("file_unique_id")
        ativos = ("pendente", "postado")
        if arquivo_id:
            if any(i["pagina"] == chave and i["status"] in ativos and i.get("arquivo_id") == arquivo_id for i in self.d["fila"]):
                return self.dizer(thread, f"⚠️ Esse mesmo {'vídeo' if tipo == 'video' else 'arquivo'} já foi enviado para a {self.nome(chave)}. Não repeti.")
        elif any(i["pagina"] == chave and i["status"] in ativos and i.get("link_original") == original for i in self.d["fila"]):
            return self.dizer(thread, f"⚠️ Esse link já foi enviado para a {self.nome(chave)}. Não repeti.")
        if len(self.pendentes(chave)) >= self.c["max_fila"]:
            return self.dizer(thread, f"✋ A fila da {self.nome(chave)} já tem {self.c['max_fila']} itens. Espere sair alguns ou use /limpar sim.")
        if tipo == "video":
            if int(arq.get("file_size") or 0) > 20 * 1024 * 1024:
                return self.dizer(thread, "🎬 Esse vídeo passa de 20 MB, o limite do Telegram para bots baixarem. Mande uma versão menor (ou comprimida).")
            file_id = arq.get("file_id")
        else:
            file_id = arq.get("file_id")
        # conversão do link (Shopee) com sub-ID rastreável + nome do produto
        link, produto, avisos, subid, item_id = original, nome_dado, [], "", None
        nota = vendas = nome_oficial = None
        if self.c["converter"] and shopee_link.eh_shopee(original):
            if not shopee_link.disponivel():
                avisos.append("⚠️ Sem as chaves da Shopee: o link vai do jeito que veio, SEM rastreio.")
            else:
                try:
                    conv = shopee_link.converter(original, chave, nome_dado)
                    link, subid, item_id = conv["link"], conv["subid"], conv["item_id"]
                    nota, vendas, nome_oficial = conv.get("nota"), conv.get("vendas"), conv.get("nome")
                    if not nome_dado:
                        produto = conv["nome"][:120]
                except Exception as e:
                    avisos.append(f"⚠️ Não consegui converter o link ({e}). Ele vai como veio, SEM rastreio.")
            if item_id:
                limite_dt = agora() - timedelta(days=7)

                def recente(i):
                    try:
                        return datetime.fromisoformat(i.get("criado")).astimezone(BR) >= limite_dt
                    except (TypeError, ValueError):
                        return True
                mesmos = [i for i in self.d["fila"] if i["pagina"] == chave and i["status"] in ativos and i.get("item_id") == item_id and recente(i)]
                if len(mesmos) >= self.c["max_por_produto"]:
                    return self.dizer(thread, f"✋ A {self.nome(chave)} já tem {len(mesmos)} vídeos/fotos desse produto na fila ou postados nos últimos 7 dias (limite {self.c['max_por_produto']}). Para mais, aumente BOT_MAX_POR_PRODUTO.")
                if mesmos:
                    avisos.append(f"🎬 Esse produto já tem {len(mesmos)} {'vídeo/foto' if len(mesmos) == 1 else 'vídeos/fotos'} nesta Página. Este é um arquivo diferente, então entra na fila com sub-ID próprio.")
        if not produto:
            produto = "Achadinho"
            avisos.append("💡 Sem o nome do produto, a legenda sai só como \"Achadinho\". Escreva o nome antes do link.")
        iid = f"{int(time.time())}-{m['message_id']}"
        try:
            caminho = self.baixar(file_id, iid)
        except Exception as e:
            return self.dizer(thread, f"❌ Não consegui baixar o arquivo: {e}")
        self.d["fila"].append({"id": iid, "pagina": chave, "tipo": tipo, "produto": produto, "link": link, "link_original": original,
                               "subid": subid, "item_id": item_id, "arquivo_id": arquivo_id, "nota": nota, "vendas": vendas, "nome_oficial": nome_oficial, "imagem": caminho, "status": "pendente", "falhas": 0,
                               "msg_id": m["message_id"], "thread_origem": thread, "criado": agora().isoformat(timespec="seconds")})
        self.salvar()
        linhas = [f"📥 Na fila — {self.nome(chave)}" + (f" [{motivo}]" if motivo else "") + f" ({'vídeo' if tipo == 'video' else 'foto'}): posição {len(self.pendentes(chave))}.",
                  f"Hoje {self.postados_hoje(chave)}/{self.limite(chave)} · próximo post ~{self.estimar(chave)}"]
        if subid:
            linhas.append(f"🔗 Link convertido · sub-ID: {subid}")
        item_novo = self.d["fila"][-1]
        texto_conf = "\n".join(linhas + avisos)
        destino = (self.d["paginas"].get(chave) or {}).get("topic")
        if entrada and destino and self.c["entrada_mover"] and self.copiar_para_aba(item_novo, destino):
            item_novo["msg_bot"] = self.dizer(destino, texto_conf, reply_to=item_novo["msg_id"])
            self.reagir(item_novo["msg_id"], "👀")
            self.dizer(thread, f"➡️ {self.nome(chave)} [{motivo}] · {(produto or '').splitlines()[0][:40] if produto else ''}" + ("\n" + "\n".join(avisos) if avisos else ""))
            self.salvar()
        else:
            item_novo["msg_bot"] = self.dizer(thread, texto_conf, reply_to=m["message_id"])
            self.reagir(m["message_id"], "👀")

    # ---------- postagem ----------
    def tick(self):
        n = agora()
        ini, fim = self.c["janela"]
        if not (ini <= n.hour < fim):
            return
        for chave in self.paginas:
            reg = self.d["paginas"].get(chave) or {}
            if not reg.get("topic") or reg.get("pausado") or reg.get("pausa_ate", 0) > time.time():
                continue
            if self.postados_hoje(chave) >= self.limite(chave):
                continue
            ult = self.ultimo_post(chave)
            if ult and n - ult.astimezone(BR) < timedelta(minutes=self.intervalo(chave), seconds=reg.get("folga_s", 0)):
                continue
            item = next((i for i in self.pendentes(chave) if i.get("proxima", 0) <= time.time()), None)
            if item:
                self.postar(chave, reg, item)

    def postar(self, chave, reg, item):
        topic, pg = reg["topic"], self.paginas[chave]
        reg.setdefault("inicio", agora().date().isoformat())
        resumo = item["produto"].splitlines()[0][:60]
        video = item.get("tipo") == "video"
        if not self.c["enviar"]:
            item["status"] = "postado"
            self.d["postados"].append({"pagina": chave, "id": item["id"], "quando": agora().isoformat(timespec="seconds"), "simulado": True})
            self.salvar()
            return self.dizer(topic, f"🧪 (modo teste) Eu postaria {'o vídeo' if video else 'agora'} na {pg.get('nome', chave)}: {resumo}")
        if not pg.get("token") or pg["token"] == "PENDENTE":
            reg["pausado"] = True
            return self.dizer(topic, f"🔑 Falta o token da Página {pg.get('nome', chave)}; não postei e pausei esta Página. Rode `node obter-tokens-paginas.js` e depois /retomar.")
        c = dict(fp.cfg())
        c.update(page_id=pg["page_id"], token=pg["token"])
        ex = self.extra.get(chave, {})
        legendas = [x.replace("\\n", "\n") for x in (ex.get("legendas") or ([ex["legenda"]] if ex.get("legenda") else LEGENDAS_PADRAO))]
        comentarios = [x.replace("\\n", "\n") for x in (ex.get("comentarios") or ([ex["comentario"]] if ex.get("comentario") else COMENTARIOS_PADRAO))]
        c["legenda"] = sortear(legendas, reg.get("ultima_legenda"))
        c["comentario"] = sortear(comentarios, reg.get("ultimo_comentario"))
        legenda, comentario = fp.textos(c, item, prova=prova_social(item.get("nota"), item.get("vendas")),
                                        hashtags=hashtags_do_produto(item.get("nome_oficial") or item.get("produto"), ex.get("hashtags")))
        try:
            if video:
                r = fp.api(c, "POST", f"{pg['page_id']}/videos", {"description": legenda, "published": "true"}, arquivo=item["imagem"])
                post_id = r.get("id")
                url_post = f"https://www.facebook.com/watch/?v={post_id}"
            else:
                r = fp.api(c, "POST", f"{pg['page_id']}/photos", {"caption": legenda, "published": "true"}, arquivo=item["imagem"])
                post_id = r.get("post_id") or r.get("id")
                url_post = f"https://www.facebook.com/{post_id}"
            comentou = False
            for tentativa in range(2 if video else 1):  # vídeo pode demorar a processar: tenta o comentário 2 vezes
                try:
                    time.sleep(int(os.environ.get("FB_ESPERA_VIDEO_SEG", "30")) if video else c["espera_comentario"])
                    fp.api(c, "POST", f"{post_id}/comments", {"message": comentario})
                    comentou = True
                    break
                except Exception as e:
                    print("comentário falhou:", e, file=sys.stderr)
            item["status"] = "postado"
            reg["ultima_legenda"], reg["ultimo_comentario"] = c["legenda"], c["comentario"]
            reg["folga_s"] = random.randint(0, max(0, self.c["variacao_min"])) * 60  # folga extra sorteada: o ritmo não fica robótico
            reg["pausas_seguidas"] = 0
            self.d["postados"].append({"pagina": chave, "id": item["id"], "quando": agora().isoformat(timespec="seconds"),
                                       "post_id": post_id, "url": url_post, "comentario_ok": comentou})
            self.salvar()
            if self.mover_para_postados(item, pg, url_post, comentou):
                if not comentou:
                    self.dizer(topic, f"⚠️ O post de {resumo} saiu, mas o comentário com o link falhou. Coloque o link à mão: {url_post}")
                elif self.c["mover"] == "copiar":
                    self.reagir(item.get("msg_id"), "👍")
            else:
                self.dizer(topic, f"✅ {'Vídeo postado' if video else 'Postado'} na {pg.get('nome', chave)}: {resumo}\n{url_post}" +
                                  ("" if comentou else "\n⚠️ O post saiu, mas o comentário com o link falhou. Coloque o link à mão."),
                           reply_to=self.resp(item, topic))
                self.reagir(item.get("msg_id"), "👍")
        except Exception as e:
            msg = str(e)
            item["falhas"] = item.get("falhas", 0) + 1
            item["erro"] = msg[:300]
            if ERRO_DE_LIMITE.search(msg):
                reg["pausa_ate"] = time.time() + self.c["pausa_horas"] * 3600
                reg["pausas_seguidas"] = reg.get("pausas_seguidas", 0) + 1
                if reg["pausas_seguidas"] >= 3:
                    reg["pausado"] = True
                    self.dizer(topic, f"🛑 A Meta pediu calma 3 vezes seguidas ({msg[:100]}). Pausei esta Página até você usar /retomar. Confira o status da Página no Facebook antes.")
                else:
                    self.dizer(topic, f"⏸️ A Meta pediu calma ({msg[:120]}). Pausei esta Página por {self.c['pausa_horas']:g} h.")
            elif item["falhas"] >= self.c["max_tentativas"]:
                item["status"] = "falhou"
                self.dizer(topic, f"❌ Desisti de: {resumo}\nMotivo: {msg[:200]}", reply_to=self.resp(item, topic))
                self.reagir(item.get("msg_id"), "👎")
            else:
                item["proxima"] = time.time() + 1800
                self.dizer(topic, f"⚠️ Não consegui postar ({msg[:150]}). Tento de novo em 30 min.")
            self.salvar()


def descobrir_chat(cfg):
    """Mostra os grupos/abas que o bot viu (para achar o TG_CHAT_ID). Não imprime o token."""
    bot = Bot.__new__(Bot)
    bot.c = cfg
    r = bot.tg("getUpdates", {"timeout": 0, "allowed_updates": ["message"]})
    vistos = {}
    for u in r.get("result", []):
        m = u.get("message") or {}
        ch = m.get("chat", {})
        vistos[(ch.get("id"), m.get("message_thread_id"))] = ch.get("title") or ch.get("username") or "(privado)"
    if not vistos:
        print("O bot ainda não viu nenhuma mensagem. Escreva algo no grupo (numa aba) e rode de novo.")
    for (cid, th), nome in vistos.items():
        print(f"Grupo: {nome} · TG_CHAT_ID={cid}" + (f" · aba (tópico) id {th}" if th else ""))


def main():
    cfg = carregar_config()
    if "--descobrir-chat" in sys.argv:
        if not cfg["tg_token"]:
            sys.exit("Falta TG_BOT_TOKEN no arquivo .env.")
        return descobrir_chat(cfg)
    if not cfg["tg_token"] or not cfg["tg_chat"]:
        sys.exit("Faltam TG_BOT_TOKEN e TG_CHAT_ID no arquivo .env (veja o README).")
    if not cfg["paginas"].exists():
        sys.exit("Falta o paginas.json. Rode antes: node obter-tokens-paginas.js")
    bot = Bot(cfg)
    try:
        bot.tg("setMyCommands", {"commands": [{"command": c, "description": d} for c, d in MENU]})
    except Exception as e:
        print("não consegui montar o menu de comandos:", e, file=sys.stderr)
    if cfg["enviar"] and any((v.get("token") in (None, "", "PENDENTE")) for v in bot.paginas.values()):
        sys.exit("BOT_ENVIAR=sim, mas há Páginas sem token de verdade no paginas.json. Rode: node obter-tokens-paginas.js")
    print("Bot do Facebook no ar · " + ("ENVIANDO DE VERDADE" if cfg["enviar"] else "MODO TESTE (nada é postado)") + " · Páginas: " + ", ".join(bot.paginas), flush=True)
    while True:
        try:
            bot.lote()
        except Exception as e:
            print("erro ao ler o Telegram:", e, file=sys.stderr, flush=True)
            time.sleep(10)
        try:
            bot.tick()
        except Exception as e:
            print("erro ao postar:", e, file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
