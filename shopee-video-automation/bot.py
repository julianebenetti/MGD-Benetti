#!/usr/bin/env python3
"""
Robô do Shopee Video (sempre ligado).

📥 Envios → ✅ Editados (aprovação) → ⏰ Agenda → 🚀 Postados
"""

import html
import json
import re
import logging
from datetime import date, timedelta
import os
import queue
from concurrent.futures import ThreadPoolExecutor
import random
import threading
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / '.env')

import conversions  # noqa: E402
import ideas  # noqa: E402
import lia_sender  # noqa: E402
import scheduler  # noqa: E402  (lê a configuração da agenda do .env)
from pipeline import DetailMismatch, Pipeline, PipelineError, VariationMismatch  # noqa: E402
import pipeline as pipeline_mod  # noqa: E402
import prompts  # noqa: E402
import reviews  # noqa: E402
import estudo  # noqa: E402
import pack_editor  # noqa: E402
import sales_trend  # noqa: E402
from content_generator import HASHTAGS, fit_caption  # noqa: E402
from sub_id import nome_do_sub_id, novo_sub_id, prefixo  # noqa: E402
from shopee_affiliate import ShopeeUnavailable, commission_value  # noqa: E402
from shopee_session import CookieError, save_cookies  # noqa: E402
from storage import Storage  # noqa: E402
from telegram_handler import TelegramBot, extract_shopee_links, keyboard  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger('bot')

BASE = Path(__file__).parent
ASK_AFTER_SECONDS = 8   # só o tempo de chegarem os outros vídeos de um álbum (o link pode vir em um deles)
BATCH_LINK_TTL = 600
JOB_STUCK_MINUTES = int(os.getenv('TRABALHO_TRAVADO_MIN', '40'))   # trabalho preso: reinicia o robô
LOOSE_LINK_SECONDS = 900   # link solto só vale para os vídeos sem link que chegaram nos últimos 15 min
FAILED_RETRY_TTL = 1800
COVER_SECONDS = float(os.getenv('CAPA_SEGUNDOS', '1'))
VIDEO_WORKERS = int(os.getenv('VIDEOS_AO_MESMO_TEMPO', '2'))   # vídeos preparados ao mesmo tempo
VIDEO_NET_RETRIES = 5   # falha de conexão/Shopee fora do ar: refaz sozinho (2, 4, 8, 16 e 30 min depois)
DIAS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']


def topic(name: str) -> Optional[int]:
    return int(os.getenv(name) or 0) or None


ENVIOS = topic('TELEGRAM_TOPIC_ENVIOS')
EDITADOS = topic('TELEGRAM_TOPIC_EDITADOS')
AGENDA = topic('TELEGRAM_TOPIC_AGENDA')
POSTADOS = topic('TELEGRAM_TOPIC_POSTADOS')
PENDENCIAS = topic('TELEGRAM_TOPIC_PENDENCIAS')
RELATORIO = topic('TELEGRAM_TOPIC_RELATORIO')
IDEIAS = topic('TELEGRAM_TOPIC_IDEIAS')
PROMPTS = topic('TELEGRAM_TOPIC_PROMPTS')
PACK = topic('TELEGRAM_TOPIC_PACK')   # 📦 vídeos do pack: o robô junta vídeo + vinheta e manda para Editados
PACK_WAIT_SECONDS = int(os.getenv('PACK_ESPERA', '90'))
# vídeos do pack: por escolha da Juliane (15/11), seguem mesmo se a IA achar diferença com o anúncio (só avisa)
PACK_CHECK = os.getenv('PACK_CONFERIR', 'nao').strip().lower() in ('sim', '1', 'true')
# ao receber o link do pack, procura o mesmo produto em outras lojas (quem paga mais) para você escolher qual divulgar
PACK_ALTERNATIVES = os.getenv('PACK_OUTRAS_LOJAS', 'sim').strip().lower() not in ('nao', 'não', '0', 'false')
PACK_CHOICE_SECONDS = int(os.getenv('PACK_ESPERA_ESCOLHA', '600'))   # espera a escolha da loja até 10 min
PACK_MAX_OPTIONS = 6   # sem nada novo por tanto tempo: o pack está completo
PAGE_WORKERS = int(os.getenv('PAGINAS_CONSULTAS_JUNTAS', '6'))   # consultas à API ao mesmo tempo (listas da extensão)
PAGE_WAIT_SECONDS = int(os.getenv('PAGINAS_ESPERA', '20'))   # sem produto novo por tanto tempo: monta as listas
PACK_MAX_BYTES = 20 * 1024 * 1024   # o Telegram só deixa o robô baixar até 20 MB
PACK_HISTORY = 40   # packs guardados no registro (/packs)
PACK_LOST_SECONDS = 2 * 3600   # vídeo montado sem notícia (nem Editados, nem erro, nem fila) há 2 h: sumiu
IDEAS_TIME = os.getenv('IDEIAS_HORA', '07:30')    # lista diária de ideias em 💡 Ideias
WINNERS_TIME = os.getenv('VENCEDORES_HORA', '07:45')   # 🏆 vencedores do dia em 📊 Relatório
STUDY_DAYS = int(os.getenv('ESTUDO_DIAS', '3'))         # 📈 levantamento do Shopee Vídeo: a cada 3 dias, vs. 3 antes
PANEL_TIME = os.getenv('PAINEL_HORA', '08:05')           # 📊 painel diário da operação no Shopee Vídeo
IDEAS_TRIES = 6                 # tentativas por dia da lista diária (se a Shopee falhar)
IDEAS_RETRY_MINUTES = 30
LIA_CHECK_SECONDS = 300                                              # lê a conversa com a LiA a cada 5 min
# sem ✅ Postei nem confirmação da LiA: passadas tantas horas do horário, vai sozinho para Postados (0 desliga)
AUTO_POSTED_HOURS = int(float(os.getenv('AGENDA_POSTADO_AUTO_HORAS', '0') or 0))   # padrão: desligado
LIA_ALERT_SECONDS = int(float(os.getenv('LIA_ALERTA_HORAS', '2')) * 3600)   # sem confirmação: avisa                          # ideia sugerida não volta antes disso
REPORT_TIME = os.getenv('RELATORIO_HORA', '22:30')   # relatório do dia, depois do último horário da agenda
FAILURES_SHOWN = 7 * 24 * 3600    # falhas sem resposta aparecem nas pendências por até 7 dias
MAX_PENDING_LINES = 40
# Aviso de venda nova em 📊 Relatório: videos (só Shopee Vídeo: robô e app da LiA) | todas | nao
SALES_WATCH = (os.getenv('VENDAS_AVISO') or 'videos').strip().lower()
SALES_WATCH = '' if SALES_WATCH == 'nao' else SALES_WATCH
SALES_WATCH_MINUTES = int(os.getenv('VENDAS_AVISO_MINUTOS', '30'))


def fmt_when(iso: str) -> str:
    when = datetime.fromisoformat(iso).astimezone(scheduler.TZ)
    return f"{DIAS[when.weekday()]}, {when:%d/%m} às {when:%H:%M}"


def brl(value: float) -> str:
    return f"R$ {value:.2f}".replace('.', ',')


def price(p: Dict) -> str:
    low, high = float(p.get('priceMin') or p.get('price') or 0), float(p.get('priceMax') or 0)
    return f"{brl(low)} a {brl(high)}" if high > low else brl(low)


def details(p: Dict) -> str:
    """Preço · nota · comissão da loja."""
    return f"{price(p)} · nota {p.get('ratingStar') or '-'} · comissão <b>{brl(commission_value(p))}</b>"


def product_url(p: Dict) -> str:
    return f"https://shopee.com.br/product/{p['shopId']}/{p['itemId']}"


def postados_caption(post: Dict, label: str) -> str:
    """Resumo curto para a foto em Postados (legenda de foto tem limite de 1024 caracteres; sem links)."""
    e = html.escape
    main = post['products'][0] if post['products'] else {}
    return (f"{label} ({fmt_when(scheduler.now().isoformat())})\n\n"
            f"🎬 {e(post['metadata'].get('cover_title', ''))}\n"
            f"🛍️ {e(post['product_name'][:120])}\n"
            f"⭐ {e(main.get('shopName', ''))}" + (f" · comissão {brl(commission_value(main))}" if main else '') + "\n"
            f"🔗 {len(post['links'])} link(s) · 🏷️ {e(post['sub_id'])}")[:1024]


MODEL_MINUTES = 15


def video_model(text: str) -> Optional[str]:
    """O JSON de um vídeo (o Gemini descreve cenas, câmera, ritmo…), colado no 🎬 Prompts; None se não for JSON."""
    raw = re.sub(r'```(?:json)?', '', text or '', flags=re.IGNORECASE).strip()
    start, end = raw.find('{'), raw.rfind('}')
    if start < 0 or end <= start or end - start < 40:
        return None
    try:
        data = json.loads(raw[start:end + 1])
    except ValueError:
        return None
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'))[:3500] if isinstance(data, dict) else None


def model_note(model: str) -> str:
    return ("MODELO: JSON de um vídeo que JÁ VENDEU (análise do Gemini). Siga a mesma estrutura dele: ordem e duração "
            "das cenas, ângulos e movimentos de câmera, ritmo, tipo de gancho nos 3 primeiros segundos e tom da "
            "narração. Mas o produto é o DESTE anúncio (idêntico à foto, nada do produto do modelo) e respeite todas "
            f"as regras (900 caracteres, nenhuma escrita na tela). JSON: {model}")


def post_text(post: Dict, hint: bool = False) -> str:
    e = html.escape
    m = post['metadata']
    links = '\n'.join(
        f"{i}. {e(p.get('shopName', ''))}{' ⭐ divulgado' if i == 1 else ''}: {details(p)}\n{e(link)}"
        + (f"\n   🔎 <a href=\"{e(product_url(p))}\">conferir o anúncio</a>" if p.get('shopId') else '')
        for i, (p, link) in enumerate(zip(post['products'], post['links']), 1))
    return (
        f"🎬 <b>Headline:</b> {e(m['cover_title'])}\n\n"
        f"📝 <b>Legenda</b> ({len(m['description']) + 1 + len(' '.join(m['hashtags']))}/150 caracteres):\n"
        f"{e(m['description'])}\n\n"
        f"#️⃣ <b>Hashtags:</b>\n{e(' '.join(m['hashtags']))}\n\n"
        f"🔍 <b>SEO:</b>\n{e(', '.join(m['seo_keywords']))}\n\n"
        + (f"📣 <b>CTA (5 s finais):</b> {e(m['cta'])}\n\n" if m.get('cta') else '') +
        f"🛍️ <b>Produto:</b> {e(post['product_name'])}\n"
        f"🔗 <b>Links</b> (para a LiA vão do menor pro maior comissionamento, o divulgado por último):\n{links}\n"
        f"🏷️ <b>Sub_id:</b> {e(post['sub_id'])}"
        + (f"\n🔎 {e(m['validacao'])}" if m.get('validacao') else '')
        + ("\n\n✍️ <i>Responda esta mensagem: texto curto = nova headline · texto com #hashtags = nova legenda</i>"
           "\n🚫 <i>Link esgotado? Toque no 🚫 com o número dele: troco pela próxima loja.</i>"
           "\n🔁 <i>Achou um link melhor? Responda com o número e o link (ex.: 3 https://…): troco pelo seu.</i>"
           if hint else '')
    )


class Bot:
    def __init__(self):
        self.tg = TelegramBot(os.environ['TELEGRAM_BOT_TOKEN'], os.environ['TELEGRAM_CHAT_ID'])
        self.db = Storage()
        self.trend = sales_trend.Trend(self.db)   # vendas do mês (histórico do total de vendas)
        ideas.TREND = self.trend
        self.tg.on_sent = lambda thread, ids: self.db.log_sent(thread, ids) if thread == AGENDA else None
        self.pipeline = Pipeline(BASE / os.getenv('VIDEOS_OUTPUT_DIR', 'processed_videos'))
        self.pipeline.is_sold_out = self.db.is_sold_out
        self.pipeline.reviews_for = lambda item_id: reviews.stored(self.db, item_id, 15)   # para capa e legenda
        # vídeos novos numa fila; botões e respostas em outra (não esperam os vídeos); LiA na sua
        self.queues = {'video': queue.Queue(), 'ui': queue.Queue(), 'lia': queue.Queue(), 'report': queue.Queue(),
                       'ideas': queue.Queue(),   # ideias numa fila só delas: nada trava a lista do dia
                       # agendar (validação por IA, até 1 min cada) e limpar mensagens numa fila própria: os botões
                       # de Editados (capa, legenda, headline, print) não esperam atrás deles
                       'approve': queue.Queue(), 'tidy': queue.Queue()}
        self.approving: set = set()
        self.pack_lock = threading.Lock()   # registro dos packs (packs_hist): fila de vídeo e loop principal
        self.running: Dict[int, tuple] = {}
        self.flash_prints: List[Dict] = []   # prints da Oferta Relâmpago esperando o álbum terminar
        self.flash_albums: set = set()   # trabalho em andamento em cada fila: (tipo, início)   # posts com agendamento na fila ou em andamento
        self.pending: List[Dict] = []
        self.album_links: Dict[str, Dict] = {}
        self.prompt_prints: List[tuple] = []   # (quando, álbum, file_id) de prints mandados no 🎬 Prompts
        self.prompt_review_files: List[tuple] = []   # (quando, file_id) de JSON/CSV de avaliações (extensão)
        self.prompt_model: Optional[tuple] = None    # (quando, JSON do vídeo modelo vindo do Gemini) no 🎬 Prompts
        self.batch_link: Optional[Dict] = None
        self.lia = lia_sender.enabled()
        self.lia_when = os.getenv('LIA_ENVIAR', 'agenda').strip().lower()
        self.pending_last = ''
        self.agenda_last = ''
        self.sales_checked = 0.0
        self.lia_checked = 0.0

    def submit(self, job: tuple):
        kind = job[0]
        name = 'video' if kind in ('video', 'pack', 'pack_alts') else 'lia' if kind in ('lia', 'lia_check', 'lia_retro') else \
            'ideas' if kind in ('ideas', 'idea_links', 'datafeed', 'flash', 'priority') else \
            'approve' if kind in ('approve', 'use_identical') else \
            'tidy' if kind in ('tidy', 'clean_agenda') else 'report' if kind in ('report', 'sales', 'validate_agenda', 'prompt', 'narrations', 'prompt_narr', 'extension', 'sales_watch', 'winners', 'study', 'panel') \
            else 'ui'
        if name == 'approve':
            self.approving.add(job[1])
        self.queues[name].put(job)

    # ---------- Envios ----------

    def on_cookies(self, msg: Dict, text: str):
        """/cookies + arquivo exportado (Cookie-Editor JSON ou cookies.txt), ou colado na mensagem."""
        try:
            if msg.get('document'):
                path = self.tg.download(msg['document']['file_id'], BASE / 'downloads')
                raw = path.read_text(errors='ignore')
                path.unlink(missing_ok=True)
            else:
                raw = text.split(None, 1)[1] if len(text.split(None, 1)) > 1 else ''
            count, validade = save_cookies(raw)
            reply = f"✅ Login da Shopee salvo ({count} cookies, válido até {validade}). Mensagem apagada por segurança."
        except CookieError as e:
            reply = f"⚠️ {html.escape(str(e))}"
        except Exception as e:
            logger.exception("Falha ao salvar cookies")
            reply = f"⚠️ Não consegui ler os cookies: {html.escape(str(e))}"
        self.tg.delete([msg['message_id']])
        self.tg.send_text(ENVIOS, reply)

    def on_envios(self, msg: Dict):
        try:
            self._on_envios(msg)
        finally:
            self.save_pending()

    def _on_envios(self, msg: Dict):
        command = (msg.get('caption') or msg.get('text') or '').strip()
        if command.lower().startswith('/cookies'):
            self.on_cookies(msg, command)
            return
        file_id = None
        if 'video' in msg:
            file_id = msg['video']['file_id']
        elif msg.get('document', {}).get('mime_type', '').startswith('video/'):
            file_id = msg['document']['file_id']
        text = msg.get('caption') or msg.get('text') or ''
        links = extract_shopee_links(text)

        album = msg.get('media_group_id')
        logger.info(f"Envios: mensagem {msg['message_id']} ({'vídeo' if file_id else 'texto'}"
                    f"{', com link' if links else ', sem link'}"
                    f"{', resposta a ' + str(msg['reply_to_message']['message_id']) if msg.get('reply_to_message') else ''})")
        if file_id:
            if links:
                self.enqueue_video(msg['message_id'], file_id, links[0], text)
                if album:  # álbum: a legenda com o link vem num vídeo só e vale para os outros do álbum
                    self.album_links[album] = {'link': links[0], 'text': text, 'at': time.time()}
                    for p in [p for p in self.pending if p.get('album') == album]:
                        self.pending.remove(p)
                        self.enqueue_video(p['msg_id'], p['file_id'], links[0], f"{p['text']}\n{text}")
            elif album in self.album_links:
                shared = self.album_links[album]
                self.enqueue_video(msg['message_id'], file_id, shared['link'], f"{shared['text']}\n{text}")
            elif self.batch_link and time.time() - self.batch_link['at'] < BATCH_LINK_TTL:
                self.enqueue_video(msg['message_id'], file_id, self.batch_link['link'],
                                   f"{self.batch_link['text']}\n{text}")
            else:
                self.tg.react(msg['message_id'], '👀')   # recebido; o pedido do link vem em seguida
                self.pending.append({'msg_id': msg['message_id'], 'file_id': file_id, 'text': text,
                                     'at': time.time(), 'album': album, 'asked': False})
        elif links:
            replied_id = (msg.get('reply_to_message') or {}).get('message_id')
            waiting = next((p for p in self.pending if p['msg_id'] == replied_id), None)
            # link solto (sem responder nada) nunca refaz sozinho uma falha antiga: só respondendo a mensagem dela
            retry = None if waiting else self.failed_to_retry(msg, allow_latest=False)
            recent = [p for p in self.pending if time.time() - p['at'] < LOOSE_LINK_SECONDS]
            if waiting:  # resposta a um vídeo que esperava o link: só ele, com a conferência normal
                self.pending.remove(waiting)
                self.tg.react(msg['message_id'], '👌')
                self.enqueue_video(waiting['msg_id'], waiting['file_id'], links[0], f"{waiting['text']}\n{text}")
            elif retry:
                self.db.remove_failure(retry['msg_id'])
                self.tg.react(msg['message_id'], '👌')
                # link reenviado por você: vale o link, sem a conferência da IA
                self.enqueue_video(retry['msg_id'], retry['file_id'], links[0], f"{retry['text']}\n{text}",
                                   trust_link=True)
            elif recent:  # link solto: vale só para os vídeos sem link que chegaram há pouco (os seus de agora)
                for p in recent:
                    self.pending.remove(p)
                    self.enqueue_video(p['msg_id'], p['file_id'], links[0], f"{p['text']}\n{text}")
                self.tg.react(msg['message_id'], '👌')
                self.tg.send_text(ENVIOS, f"🔗 Esse link vale para os {len(recent)} vídeo(s) que você mandou agora.",
                                  reply_to=msg['message_id'])
            else:
                self.batch_link = {'link': links[0], 'text': text, 'at': time.time()}
                self.tg.react(msg['message_id'], '✍')
                old = len(self.pending)
                self.tg.send_text(ENVIOS, f"🔗 Guardei o link: vale para os vídeos que você mandar nos próximos "
                                          f"{BATCH_LINK_TTL // 60} min." + (
                                              f" ({old} vídeo(s) mais antigos continuam esperando link: para usar este "
                                              "link neles, responda o vídeo com o link.)" if old else ''),
                                  reply_to=msg['message_id'])

    def failed_to_retry(self, msg: Dict, allow_latest: bool = True) -> Optional[Dict]:
        """
        Vídeo a refazer quando chega só um link: o vídeo respondido (o Telegram manda o vídeo junto
        com a resposta), a falha cuja mensagem de erro foi respondida, ou (link solto, sem vídeos
        esperando link) a falha mais recente.
        """
        replied = msg.get('reply_to_message') or {}
        video = replied.get('video') or (replied.get('document') if replied.get('document', {})
                                         .get('mime_type', '').startswith('video/') else None)
        if video:
            return {'msg_id': replied['message_id'], 'file_id': video['file_id'],
                    'text': replied.get('caption') or ''}
        failure = self.db.find_failure(replied.get('message_id'), FAILED_RETRY_TTL)
        if failure and not allow_latest and replied.get('message_id') not in (failure['msg_id'], failure['err_msg_id']):
            return None
        return failure

    # ---------- 📦 Pack ----------

    def pack_state(self) -> Dict:
        try:
            return json.loads(self.db.get_meta('pack_atual') or '{}')
        except ValueError:
            return {}

    # registro dos packs: cada pack recebido, o produto, e o que aconteceu com cada vídeo (fila → Editados ou erro)

    def pack_history(self) -> List[Dict]:
        try:
            return json.loads(self.db.get_meta('packs_hist') or '[]')
        except ValueError:
            return []

    def pack_update(self, pack_id: int, video_msg: Optional[int] = None, **changes):
        """Atualiza um pack do registro (ou só um vídeo dele, com `video_msg`) e grava."""
        with self.pack_lock:
            hist = self.pack_history()
            for rec in hist:
                if rec['id'] == pack_id:
                    if video_msg is None:
                        rec.update(changes)
                    else:
                        for v in rec.get('videos', []):
                            if v['msg'] == video_msg:
                                v.update(changes)
                    break
            self.db.set_meta('packs_hist', json.dumps(hist[-PACK_HISTORY:]))

    def pack_add(self, rec: Dict):
        with self.pack_lock:
            hist = [r for r in self.pack_history() if r['id'] != rec['id']] + [rec]
            self.db.set_meta('packs_hist', json.dumps(hist[-PACK_HISTORY:]))

    def pack_of_video(self, video_msg: int) -> Optional[int]:
        for rec in reversed(self.pack_history()):
            if any(v['msg'] == video_msg for v in rec.get('videos', [])):
                return rec['id']
        return None

    def pack_video_status(self, video_msg: int, status: str, erro: str = '', post: Optional[int] = None):
        pack_id = self.pack_of_video(video_msg)
        if pack_id is not None:
            changes = {'status': status, 'erro': erro, 'at': time.time()}
            if post:
                changes['post'] = post
            self.pack_update(pack_id, video_msg, **changes)

    POST_LABEL = {'editado': '✅ em Editados', 'agendando': '📅 agendando', 'agendado': '📅 na Agenda',
                  'enviando': '🤖 indo para a LiA', 'na_lia': '🤖 na LiA', 'avisado': '📅 na Agenda',
                  'postado': '📤 postado', 'descartado': '🗑️ descartado'}

    def pack_video_line(self, rec: Dict, v: Dict, queued: set) -> tuple:
        """(linha, faltou?) de um vídeo do pack: onde ele está agora."""
        if v.get('post'):
            post = self.db.get_post(v['post'])
            return f"vídeo {v['n']}: {self.POST_LABEL.get(post['status'], post['status']) if post else '✅ criado'}", False
        if v.get('status') == 'erro':
            return f"vídeo {v['n']}: ⚠️ {html.escape((v.get('erro') or 'erro')[:90])}", True
        if v['msg'] in queued or time.time() - float(v.get('at') or rec.get('at') or 0) < PACK_LOST_SECONDS:
            return f"vídeo {v['n']}: ⏳ sendo preparado", False
        return f"vídeo {v['n']}: ❓ <b>não chegou em Editados</b>", True

    def packs_text(self, days: int = 15) -> tuple:
        """
        /packs: cada pack dos últimos dias, com o produto e onde está cada vídeo. Os packs anteriores ao registro
        (antes desta versão) são conferidos pelos vídeos montados na pasta downloads e pelos posts criados deles.
        Devolve (texto, há algo para refazer?).
        """
        e = html.escape
        since = time.time() - days * 86400
        queued = {j['msg_id'] for j in self.db.video_jobs()}
        hist = [r for r in self.pack_history() if float(r.get('at') or 0) > since]
        lines, missing, total_ok = [f"📦 <b>Packs dos últimos {days} dias</b>"], 0, 0
        for rec in reversed(hist):
            when = datetime.fromtimestamp(rec['at'], scheduler.now().tzinfo).strftime('%d/%m %H:%M')
            name = e((rec.get('produto') or rec['link'])[:70])
            head = f"\n<b>{when} · {name}</b>\n{rec['recebidos']} vídeo(s) recebido(s)"
            if rec.get('grandes'):
                head += f" · {rec['grandes']} acima de 20 MB (não entraram)"
                missing += rec['grandes']
            lines.append(head)
            if rec.get('status') == 'erro':
                lines.append(f"⚠️ <b>o pack não foi montado</b>: {e((rec.get('erro') or '')[:100])}")
                missing += rec['recebidos']
                continue
            if rec.get('status') in ('na fila', 'montando') and not any(v.get('path') for v in rec['videos']) \
                    and time.time() - float(rec.get('at') or 0) > PACK_LOST_SECONDS:
                lines.append("❓ <b>o pack não foi montado</b> (o robô parou no meio)")
                missing += rec['recebidos']
                continue
            for v in rec.get('videos', []):
                text, lost = self.pack_video_line(rec, v, queued)
                lines.append('• ' + text)
                missing += lost
                total_ok += bool(v.get('post'))
        # packs de antes do registro: pelas pastas downloads/pack_<id>/montados
        known = {r['id'] for r in self.pack_history()}
        old = []
        for folder in sorted((BASE / 'downloads').glob('pack_*'), key=lambda p: p.stat().st_mtime, reverse=True):
            pid = folder.name[5:]
            if not pid.isdigit() or int(pid) in known or folder.stat().st_mtime < since:
                continue
            built = sorted((folder / 'montados').glob(f'pack_{pid}_*.mp4'),
                           key=lambda p: int(p.stem.rsplit('_', 1)[-1]) if p.stem.rsplit('_', 1)[-1].isdigit() else 0)
            received = len([p for p in folder.iterdir() if p.is_file()])   # vídeos + vinhetas baixados
            when = datetime.fromtimestamp(folder.stat().st_mtime, scheduler.now().tzinfo).strftime('%d/%m %H:%M')
            if not built:
                old.append(f"\n<b>{when} · pack {pid}</b>\n❓ <b>baixei {received} arquivo(s) mas não montei</b>")
                missing += 1
                continue
            name, rows = '', []
            for path in built:
                n = path.stem.rsplit('_', 1)[-1]
                posts = self.db.posts_from_video(f"pack_{pid}_{n}.mp4")
                fails = self.db.failures_from_file(f"pack_{pid}_{n}.mp4")
                if posts:
                    name = name or posts[0].get('product_name') or ''
                    rows.append(f"• vídeo {n}: {self.POST_LABEL.get(posts[-1]['status'], posts[-1]['status'])}")
                    total_ok += 1
                elif fails:
                    rows.append(f"• vídeo {n}: ⚠️ {e((fails[-1].get('reason') or 'erro')[:90])}")
                    missing += 1
                else:
                    rows.append(f"• vídeo {n}: ❓ <b>não chegou em Editados</b>")
                    missing += 1
            old.append(f"\n<b>{when} · {e(name[:70]) or 'pack ' + pid}</b> (antes do registro)\n" + '\n'.join(rows))
        lines += old
        if len(lines) == 1:
            return f"📦 Nenhum pack recebido nos últimos {days} dias.", False
        lines.append(f"\n<b>Resumo:</b> {total_ok} vídeo(s) criado(s)" +
                     (f" · <b>{missing} ficaram sem criar</b> (⚠️/❓ acima)" if missing else " · nada ficou para trás ✅"))
        if missing:
            lines.append("⚠️ recusado na conferência: /refazer pack gera sem conferir. ⚠️ não baixou ou acima de "
                         "20 MB: encaminhe o vídeo de novo (como vídeo, não arquivo). ❓ sumiu no caminho: toque em 🔁 "
                         "para eu montar de novo (dos packs antigos, encaminhe os vídeos de novo).")
        return '\n'.join(lines), bool(missing)

    def redo_lost_packs(self) -> int:
        """Põe de novo na fila o que sumiu: packs que não montaram e vídeos montados que não chegaram em Editados."""
        queued = {j['msg_id'] for j in self.db.video_jobs()}
        count = 0
        for rec in self.pack_history():
            stale = time.time() - float(rec.get('at') or 0) > PACK_LOST_SECONDS
            built = any(v.get('path') for v in rec.get('videos', []))
            if rec.get('status') == 'erro' or (rec.get('status') in ('na fila', 'montando') and stale and not built):
                self.pack_update(rec['id'], status='na fila', at=time.time())
                self.submit(('pack', rec['estado']))
                count += rec['recebidos']
                continue
            for v in rec.get('videos', []):
                _, lost = self.pack_video_line(rec, v, queued)
                path = v.get('path')
                if lost and v.get('status') != 'erro' and path and Path(path).exists():
                    self.pack_update(rec['id'], v['msg'], status='conferindo', at=time.time())
                    self.enqueue_video(v['msg'], 'local:' + path, rec['estado']['link'], 'pack', not PACK_CHECK)
                    count += 1
        return count

    def on_packs_command(self, thread: Optional[int]):
        text, redo = self.packs_text()
        self.tg.send_text(thread or PACK, text,
                          markup=keyboard([('🔁 Montar de novo o que sumiu', 'pm:faltam')]) if redo else None)

    def on_pack_redo(self, cb: Dict, raw: str):
        if raw == 'faltam':
            n = self.redo_lost_packs()
            self.tg.answer_callback(cb['id'], f"{n} vídeo(s) de volta na fila" if n else "Nada para montar de novo")
            if n:
                self.tg.send_text(PACK, f"🔁 {n} vídeo(s) do pack voltaram para a fila. Os recusados (⚠️) só voltam "
                                        "com /refazer pack.")
            return
        rec = next((r for r in self.pack_history() if str(r['id']) == raw), None)
        if not rec or rec.get('status') != 'erro':
            self.tg.answer_callback(cb['id'], 'Esse pack já foi montado ou não está mais no registro')
            return
        self.pack_update(rec['id'], status='na fila', at=time.time())
        self.submit(('pack', rec['estado']))
        self.tg.answer_callback(cb['id'], 'Montando de novo')
        msg = (cb.get('message') or {}).get('message_id')
        if msg:
            self.tg.edit_markup(msg, keyboard())

    def pack_product_name(self, link: str) -> str:
        try:
            found = self.pipeline.shopee.find_candidates(link)
            return found[0]['productName'] if found else ''
        except Exception as e:
            logger.warning(f"Pack: não achei o nome do produto ({e})")
            return ''

    def on_pack(self, msg: Dict):
        """
        📦 Pack: um link de produto e, depois, os vídeos dele (encaminhados do grupo do pack, em qualquer ordem).
        Vídeos de MAIN_MIN_SECONDS+ são os principais; os curtos, vinhetas. Imagens são ignoradas. O pack fecha com
        /montar, com o próximo link ou depois de PACK_WAIT_SECONDS sem nada novo.
        """
        text = (msg.get('caption') or msg.get('text') or '').strip()
        state = self.pack_state()
        if text.lower().startswith('/montar'):
            if state.get('principais'):
                self.close_pack(state)
            else:
                self.tg.send_text(PACK, "Ainda não recebi vídeos deste pack. Mande o link do produto e os vídeos.")
            return
        links = extract_shopee_links(text)
        video = msg.get('video') or (msg.get('document') if msg.get('document', {}).get('mime_type', '')
                                     .startswith('video/') else None)
        if links and not video:
            if state.get('principais'):
                self.close_pack(state)
            self.db.set_meta('pack_atual', json.dumps({'link': links[0], 'link_msg': msg['message_id'],
                                                       'principais': [], 'vinhetas': [], 'at': time.time(),
                                                       'escolhendo': PACK_ALTERNATIVES, 'link_at': time.time()}))
            self.tg.react(msg['message_id'], '👌')
            if PACK_ALTERNATIVES:
                self.submit(('pack_alts', links[0], msg['message_id']))
            return
        if not video:
            return   # imagens e textos ("Vídeos 👇", "Vinhetas 👇"): nada a fazer
        if int(video.get('file_size') or 0) > PACK_MAX_BYTES:   # o robô não consegue baixar: avisa já, não some
            self.tg.react(msg['message_id'], '🤔')
            self.tg.send_text(PACK, f"⚠️ Este vídeo tem {int(video['file_size']) / 1024 / 1024:.0f} MB e o Telegram só "
                                    "deixa o robô baixar até 20 MB, então ele <b>não vai entrar no pack</b>. Mande de "
                                    "novo como <b>vídeo</b> (não como arquivo), que o Telegram comprime, ou uma versão "
                                    "menor.", reply_to=msg['message_id'])
            state.setdefault('grandes', []).append(msg['message_id'])
            self.db.set_meta('pack_atual', json.dumps(state))
            return
        if links:
            state = {**state, 'link': links[0], 'link_msg': msg['message_id']}
        duration = float(video.get('duration') or 0)
        kind = 'principais' if duration >= pack_editor.MAIN_MIN_SECONDS else 'vinhetas'
        state.setdefault('principais', [])
        state.setdefault('vinhetas', [])
        state[kind].append([msg['message_id'], video['file_id'], duration])
        state['at'] = time.time()
        self.db.set_meta('pack_atual', json.dumps(state))
        self.tg.react(msg['message_id'], '👌')

    def job_pack_alternatives(self, link: str, link_msg: int):
        """
        O mesmo produto do link do pack em outras lojas: busca pelo nome, confere pelas fotos se é o mesmo modelo e
        mostra as opções por comissão, com botões para escolher qual link os vídeos deste pack vão divulgar.
        """
        from product_matcher import compare_photos
        shopee = self.pipeline.shopee
        try:
            found = shopee.find_candidates(link)
            if not found:
                self.tg.send_text(PACK, "⚠️ Não achei o produto desse link na Shopee; os vídeos vão usar ele mesmo.",
                                  reply_to=link_msg)
                self.pack_choice_done(link_msg)
                return
            ref = found[0]
            ref['commissionValue'] = commission_value(ref)
            state = self.pack_state()
            if state.get('link_msg') == link_msg:   # o nome do produto vai nas mensagens e no registro (/packs)
                state['produto'] = ref.get('productName', '')
                self.db.set_meta('pack_atual', json.dumps(state))
            from ai_client import conferencia_on
            if not conferencia_on():   # sem IA não dá para conferir se outra loja é o mesmo modelo: usa o do pack
                self.pack_choice_done(link_msg)
                return
            alts = [p for p in shopee.other_sellers(ref, min_rating=4.6) if p['commissionValue'] > 0][:12]
        except Exception as e:
            logger.warning(f"Pack: busca de outras lojas falhou: {e}")
            self.tg.send_text(PACK, f"⚠️ Não consegui procurar outras lojas agora ({html.escape(str(e)[:120])}); "
                                    "os vídeos vão usar o link do pack.", reply_to=link_msg)
            self.pack_choice_done(link_msg)
            return
        same = []
        for p in alts:   # só o mesmo modelo (o vídeo precisa bater com o anúncio)
            result, reason = compare_photos(ref, p)
            if result in ('sim', 'variacao'):
                same.append({**p, 'conferencia': result, 'motivo': reason})
            if len(same) >= PACK_MAX_OPTIONS:
                break
        e = html.escape
        if not same:
            self.tg.send_text(PACK, f"🔎 Procurei <b>{e(ref['productName'][:70])}</b> em outras lojas e não achei o "
                                    "mesmo modelo com comissão. Os vídeos vão usar o link do pack.", reply_to=link_msg)
            self.pack_choice_done(link_msg)
            return
        options = [ref] + same
        state = self.pack_state()
        if state.get('link_msg') == link_msg:
            state['opcoes'] = [{'shopId': p['shopId'], 'itemId': p['itemId'], 'shopName': p.get('shopName', '')}
                               for p in options]
            self.db.set_meta('pack_atual', json.dumps(state))
        lines = [f"🔎 <b>Outras lojas com o mesmo produto</b> (conferi pelas fotos)\n{e(ref['productName'][:80])}\n"]
        for n, p in enumerate(options):
            tag = 'link do pack' if n == 0 else ('mesmo modelo' if p.get('conferencia') == 'sim' else
                                                  'mesmo modelo, outra cor na foto')
            sales = f"{int(p.get('sales') or 0):,}".replace(',', '.')
            lines.append(f"<b>{n}. {e(p.get('shopName', '')[:40])}</b> ({tag})\n{details(p)} · {sales} vendas"
                         f"\n{e(product_url(p))}")
        lines.append("\nToque na loja que os vídeos deste pack vão divulgar. Abra o link e confira se a foto é a "
                     "mesma do vídeo. <i>A API não informa quantos afiliados divulgam cada anúncio: loja com menos "
                     "vendas costuma ter menos concorrência.</i> Sem escolha em "
                     f"{PACK_CHOICE_SECONDS // 60} min, sigo com o link do pack.")
        rows = [[(f"{n}. {p.get('shopName', '')[:22]} · {brl(commission_value(p))}", f"pk:{link_msg}.{n}")]
                for n, p in enumerate(options)]
        self.tg.send_text(PACK, '\n'.join(lines), reply_to=link_msg, markup=keyboard(*rows))

    def pack_choice_done(self, link_msg: int):
        state = self.pack_state()
        if state.get('link_msg') == link_msg:
            state['escolhendo'] = False
            state['at'] = time.time()
            self.db.set_meta('pack_atual', json.dumps(state))

    def on_pack_choice(self, cb: Dict, raw: str):
        link_msg, _, n = raw.partition('.')
        state = self.pack_state()
        if not link_msg.isdigit() or not n.isdigit() or state.get('link_msg') != int(link_msg) \
                or int(n) >= len(state.get('opcoes') or []):
            self.tg.answer_callback(cb['id'], 'Esse pack já foi montado (a escolha vale antes de montar)')
            return
        chosen = state['opcoes'][int(n)]
        state['link'] = product_url(chosen)
        state['escolhendo'] = False
        state['at'] = time.time()
        self.db.set_meta('pack_atual', json.dumps(state))
        self.tg.answer_callback(cb['id'], f"Ok: {chosen.get('shopName', '')[:40]}")
        msg = (cb.get('message') or {}).get('message_id')
        if msg:
            self.tg.edit_markup(msg, keyboard())
        self.tg.send_text(PACK, f"✅ Os vídeos deste pack vão divulgar <b>{html.escape(chosen.get('shopName', ''))}</b>."
                                + (" Pode mandar os vídeos (ou /montar, se já mandou)." if not state.get('principais')
                                   else " Monto em instantes (ou mande /montar)."), reply_to=msg)

    def pack_tick(self):
        state = self.pack_state()
        if state.get('escolhendo') and time.time() - float(state.get('link_at') or 0) < PACK_CHOICE_SECONDS:
            return   # esperando você escolher a loja (no máximo PACK_CHOICE_SECONDS; depois segue com o link do pack)
        if state.get('principais') and time.time() - float(state.get('at') or 0) > PACK_WAIT_SECONDS:
            self.close_pack(state)

    def close_pack(self, state: Dict):
        self.db.set_meta('pack_atual', '{}')
        if not state.get('link'):
            self.tg.send_text(PACK, f"⚠️ Recebi {len(state.get('principais', []))} vídeo(s) do pack, mas nenhum link. "
                                    "Mande o link do produto e encaminhe os vídeos de novo (o link primeiro).")
            return
        produto = state.get('produto') or ''
        self.pack_add({'id': state['link_msg'], 'at': time.time(), 'link': state['link'], 'produto': produto,
                       'recebidos': len(state['principais']), 'vinhetas': len(state.get('vinhetas', [])),
                       'grandes': len(state.get('grandes', [])), 'status': 'na fila', 'estado': state,
                       'videos': [{'msg': m, 'n': i + 1, 'status': 'na fila'}
                                  for i, (m, _, _) in enumerate(state['principais'])]})
        self.tg.send_text(PACK, f"🎬 Pack recebido{': <b>' + html.escape(produto[:80]) + '</b>' if produto else ''}\n"
                                f"{len(state['principais'])} vídeo(s) e {len(state.get('vinhetas', []))} vinheta(s). "
                                "Montando as combinações…")
        self.submit(('pack', state))

    def job_pack(self, state: Dict):
        """Monta o pack; se der erro, avisa no 📦 Pack com o produto e um botão para tentar de novo (nada some calado)."""
        pack_id = state['link_msg']
        try:
            self._job_pack(state)
        except Exception as e:
            logger.exception("Falha ao montar o pack")
            rec = next((r for r in self.pack_history() if r['id'] == pack_id), {})
            self.pack_update(pack_id, status='erro', erro=str(e)[:200])
            name = rec.get('produto') or state.get('produto') or state['link']
            self.tg.send_text(PACK, f"⚠️ <b>Não consegui montar o pack de {html.escape(name[:80])}</b>\n"
                                    f"{html.escape(str(e)[:200])}", reply_to=pack_id,
                              markup=keyboard([('🔁 Tentar de novo', f"pm:{pack_id}")]))

    def _job_pack(self, state: Dict):
        """Baixa, junta cada vídeo com a vinheta de outro (sorteio) e põe cada um na fila normal (validação, capa…)."""
        pack_id = state['link_msg']
        produto = state.get('produto') or self.pack_product_name(state['link'])
        self.pack_update(pack_id, produto=produto, status='montando')
        folder = BASE / 'downloads' / f"pack_{pack_id}"
        mains, main_msgs, skipped = [], [], []
        for n, (msg_id, f, _) in enumerate(state['principais'], 1):   # um vídeo que não baixa não derruba o pack
            try:
                mains.append(str(self.tg.download(f, folder)))
                main_msgs.append(msg_id)
            except Exception as e:
                skipped.append(f"• vídeo {n}: não consegui baixar ({html.escape(str(e)[:100])})")
                self.pack_update(pack_id, msg_id, status='erro', erro=f"não baixou: {str(e)[:120]}")
        extras = []
        for _, f, _ in state.get('vinhetas', []):
            try:
                extras.append(str(self.tg.download(f, folder)))
            except Exception as e:
                logger.warning(f"Pack {pack_id}: vinheta não baixou ({e})")
        if not mains:
            raise RuntimeError("nenhum vídeo do pack baixou do Telegram")
        built = pack_editor.build(mains, extras, folder / 'montados', int(pack_id))
        lines = []
        for item, msg_id in zip(built, main_msgs):
            n = next(i for i, (m, _, _) in enumerate(state['principais'], 1) if m == msg_id)
            what = (f"vídeo {n} + vinheta {item['extra']} ({'antes' if item['before'] else 'depois'})"
                    if item['extra'] else f"vídeo {n} (sem vinheta)")
            lines.append(f"• {what}")
            self.pack_update(pack_id, msg_id, status='conferindo', path=item['path'], at=time.time())
            self.db.add_video_job(msg_id, 'local:' + item['path'], state['link'], 'pack', not PACK_CHECK)
            self.submit(('video', msg_id, 'local:' + item['path'], state['link'], 'pack', not PACK_CHECK))
        self.pack_update(pack_id, status='montado', montados=len(built))
        e = html.escape
        total = len(state['principais'])
        head = f"✅ <b>Montei {len(built)} de {total} vídeo(s)</b>" + (f" de\n📦 <b>{e(produto[:90])}</b>" if produto else '')
        extra = ''
        if skipped:
            extra += "\n\n⚠️ <b>Ficaram de fora:</b>\n" + '\n'.join(skipped)
        if state.get('grandes'):
            extra += f"\n\n⚠️ {len(state['grandes'])} vídeo(s) acima de 20 MB não entraram (avisei em cada um)."
        self.tg.send_text(PACK, head + f"\n{e(state['link'])}\n\n" + '\n'.join(lines) + extra
                          + "\n\nEles seguem para a conferência e a capa e chegam em ✅ Editados. Para conferir se "
                            "todos chegaram: /packs", reply_to=pack_id)

    def enqueue_video(self, msg_id: int, file_id: str, link: str, text: str, trust_link: bool = False):
        self.tg.react(msg_id, '👌')
        self.db.add_video_job(msg_id, file_id, link, text, trust_link)
        self.submit(('video', msg_id, file_id, link, text, trust_link))

    def save_pending(self):
        """Vídeos esperando link ficam gravados: um reinício (ex.: atualização) não os perde."""
        self.db.set_meta('videos_sem_link', json.dumps(self.pending))

    def job_video(self, msg_id: int, file_id: str, link: str, text: str, trust_link: bool = False,
                  attempt: int = 0):
        retry = False
        try:
            retry = self._job_video(msg_id, file_id, link, text, trust_link, attempt)
        finally:
            if not retry:
                self.db.remove_video_job(msg_id)

    def _job_video(self, msg_id: int, file_id: str, link: str, text: str, trust_link: bool = False,
                   attempt: int = 0) -> bool:
        """Devolve True quando o vídeo voltou para a fila (falha de conexão: tenta de novo sozinho)."""
        try:
            video = file_id[6:] if file_id.startswith('local:') else self.tg.download(file_id, BASE / 'downloads')
            result = self.pipeline.prepare(str(video), link, text, self.db.headlines_for, trust_link)
        except Exception as e:
            network = isinstance(e, requests.RequestException)
            if network and attempt < VIDEO_NET_RETRIES:
                # internet do VPS / Telegram / Shopee lenta: espera e refaz, sem mensagem de erro
                wait = min(120 * 2 ** attempt, 1800)
                logger.warning(f"Vídeo {msg_id}: falha de conexão ({e}); tentando de novo em {wait} s")
                threading.Timer(wait, self.submit, args=(
                    ('video', msg_id, file_id, link, text, trust_link, attempt + 1),)).start()
                return True
            if not isinstance(e, PipelineError):
                logger.exception("Falha ao preparar vídeo")
            reason = str(e) if isinstance(e, PipelineError) else \
                f"Falha de conexão / Shopee fora do ar (tentei {attempt + 1} vezes em ~1 h): {e}" if network else \
                f"Erro inesperado: {e}"
            self.tg.react(msg_id, '🤔')
            rows = [[('✅ Pode seguir', f"vk:{msg_id}")]] if isinstance(e, VariationMismatch) else \
                [[('✅ Gerar mesmo assim', f"vk:{msg_id}")]] if file_id.startswith('local:') and link \
                and isinstance(e, PipelineError) else []
            if PROMPTS and isinstance(e, (VariationMismatch, DetailMismatch)):
                rows.append([('🎬 Prompt corrigido', f"pc:{msg_id}")])
            if not isinstance(e, PipelineError):
                rows.append([('🔁 Tentar de novo', f"rt:{msg_id}")])
            markup = keyboard(*rows) if rows else None
            err_id = self.tg.send_text(PACK if PACK and file_id.startswith("local:") else ENVIOS,   # do pack: avisa no Pack
                                       f"⚠️ {html.escape(reason)}", reply_to=msg_id, markup=markup)
            self.db.add_failure(msg_id, err_id, file_id, text, link, reason)
            if file_id.startswith('local:'):
                self.pack_video_status(msg_id, 'erro', reason[:160])
            return False
        if file_id.startswith('local:'):   # veio do 📦 Pack: a validação antes da Agenda só avisa
            result['metadata'] = {**result.get('metadata', {}), 'origem': 'pack'}
        post_id = self.db.create_post(source_msg_id=msg_id, **result)
        if file_id.startswith('local:'):
            self.pack_video_status(msg_id, 'editados', post=post_id)
        self.db.add_headline(result['product_key'], result['metadata']['cover_title'])
        self.deliver_to_editados(post_id)
        self.tg.react(msg_id, '👍')
        return False

    def deliver_to_editados(self, post_id: int, attempt: int = 0):
        """Manda o vídeo pronto para Editados; se a conexão falhar no envio, tenta de novo depois (até 4 vezes)."""
        try:
            self.send_to_editados(self.db.get_post(post_id))
        except requests.RequestException as e:
            if attempt >= 3:
                raise
            logger.warning(f"Post {post_id}: envio para Editados falhou ({e}); tentando de novo em 2 min")
            threading.Timer(120, self.submit, args=(('deliver', post_id, attempt + 1),)).start()

    # ---------- Editados ----------

    @staticmethod
    def editados_markup(post: Dict) -> str:
        pid = post['id']
        # ⬜ falta aprovar · ✔️ já aprovado (tocar de novo não faz nada) · 🔒 agendar libera com capa e legenda
        capa = ('✔️ CAPA APROVADA', f"cv:{pid}") if post['cover_approved'] else ('⬜ Aprovar capa', f"cv:{pid}")
        legenda = ('✔️ LEGENDA APROVADA', f"ca:{pid}") if post.get('caption_approved') \
            else ('⬜ Aprovar legenda', f"ca:{pid}")
        ready = post['cover_approved'] and post.get('caption_approved')
        agendar = ('📅 Aprovar e agendar', f"ap:{pid}") if ready else ('🔒 Aprovar e agendar', f"ap:{pid}")
        esgotado = [(f"🚫 {i}", f"eg{i}:{pid}") for i in range(1, len(post['links']) + 1)]
        return keyboard(
            [capa, ('🔄 Outra headline', f"hl:{pid}")],
            [legenda, ('📝 Outra legenda', f"lg:{pid}")],
            esgotado,
            [agendar, ('❌ Descartar', f"dc:{pid}")])

    def retire_editados(self, post: Dict, ids: List[int], note: str):
        """
        Tira de Editados as mensagens de um vídeo que foi refeito/agendado/descartado. O que o Telegram não deixar
        apagar vira uma linha curta (`note`) sem botões, para não ficar uma versão velha com cara de pendente; os
        números ficam anotados no post para uma resposta (print, link) mandada nelas ainda achar o vídeo.
        """
        left = self.tg.tidy(ids, note) if ids else []
        old = post['metadata'].get('msgs_antigas', [])
        fresh = self.db.get_post(post['id']) or post
        self.db.update_post(post['id'], metadata={**fresh['metadata'], 'msgs_antigas': (old + list(ids))[-60:]})
        if left:
            logger.warning(f"Editados: {len(left)} mensagem(ns) antiga(s) do post {post['id']} ficaram como estavam")

    def send_to_editados(self, post: Dict):
        """Capa, vídeo, textos com botões e, enquanto faltar, o pedido do print das variações."""
        ids = self.tg.send_cover_and_video(EDITADOS, post['cover_path'], post['video_path'])
        ids.append(self.tg.send_text(EDITADOS, post_text(post, hint=True), markup=self.editados_markup(post)))
        if post.get('troca') == 'pendente':
            options = [[(f"{i}. {p.get('shopName', '')[:24]} ({brl(commission_value(p))})", f"tm{i}:{post['id']}")]
                       for i, p in enumerate(post['melhores'], 1)]
            ids.append(self.tg.send_text(EDITADOS, self.switch_question(post), reply_to=ids[-1], markup=keyboard(
                *options, [('Manter o meu', f"mm:{post['id']}")])))
        elif post.get('variacoes', 'pendente') == 'pendente' and not post.get('sticker_path'):
            ids.append(self.tg.send_text(
                EDITADOS, "🖼️ <b>Responda esta mensagem com o print das variações</b> do produto "
                          "(a tela com as miniaturas). Eu recorto e coloco o cartão na capa.",
                reply_to=ids[-1], markup=keyboard([('Sem variações', f"sv:{post['id']}")])))
        self.db.update_post(post['id'], editados_msgs=ids)

    @staticmethod
    def switch_question(post: Dict) -> str:
        e = html.escape
        mine = post['products'][0]
        options = '\n\n'.join(
            f"<b>{i}. {e(p.get('shopName', ''))}</b>\n{details(p)}\n{e(product_url(p))}"
            for i, p in enumerate(post['melhores'], 1))
        return (f"💰 <b>Achei {len(post['melhores'])} loja(s) pagando mais que a do seu link</b>\n\n"
                f"<b>Seu link: {e(mine.get('shopName', ''))}</b>\n{details(mine)}\n\n{options}\n\n"
                "Toque na loja que você quer <b>divulgar</b> (ou Manter o meu). Abra o link dela para tirar "
                "o print das variações, que eu peço em seguida.")

    def job_switch(self, post_id: int, escolha: Optional[int]):
        """Troca o item divulgado pela loja escolhida (posição em `melhores`; None mantém) e reenvia o post."""
        post = self.db.get_post(post_id)
        if not post or post['status'] != 'editado' or post.get('troca') != 'pendente':
            return
        trocar = escolha is not None and escolha < len(post['melhores'])
        fields = self.pipeline.switch_to(post, escolha) if trocar else {}
        self.retire_editados(post, post['editados_msgs'], "↪️ Refeito com a loja escolhida: use a mensagem nova abaixo")
        self.db.update_post(post_id, troca='trocado' if trocar else 'mantido', **fields)
        if trocar:
            self.db.add_headline(fields['product_key'], post['metadata']['cover_title'])
        self.send_to_editados(self.db.get_post(post_id))

    def job_headline(self, post_id: int, headline: Optional[str]):
        post = self.db.get_post(post_id)
        if not post or post['status'] != 'editado':
            return
        if headline is None:
            headline = self.pipeline.new_headline(post, self.db.headlines_for(post['product_key']))
        cover = self.pipeline.make_cover(post['video_path'], headline, post.get('sticker_path'))
        # headline nova = capa nova: precisa aprovar de novo
        self.retire_editados(post, post['editados_msgs'], "↪️ Capa refeita (headline nova): use a mensagem nova abaixo")
        metadata = {**self.db.get_post(post_id)['metadata'], 'cover_title': headline}
        self.db.update_post(post_id, metadata=metadata, cover_path=cover, cover_approved=0)
        self.db.add_headline(post['product_key'], headline)
        self.send_to_editados(self.db.get_post(post_id))

    def job_caption(self, post_id: int, text: Optional[str]):
        """Outra legenda da IA (None) ou a sua (com #hashtags, já aprovada); atualiza a mensagem dos textos."""
        post = self.db.get_post(post_id)
        if not post or post['status'] != 'editado':
            return
        m = post['metadata']
        if text is None:
            avoid = m.get('legendas_usadas', []) + [m['description']]
            new = self.pipeline.new_caption(post, avoid)
            approved = 0
        else:
            hashtags = re.findall(r'#\w+', text)[:HASHTAGS] or m['hashtags']
            new = {'description': fit_caption(re.sub(r'#\w+', '', text), hashtags), 'hashtags': hashtags}
            approved = 1
        new['description'] = fit_caption(new['description'], new['hashtags'])
        metadata = {**m, **new, 'legendas_usadas': m.get('legendas_usadas', []) + [m['description']]}
        self.db.update_post(post_id, metadata=metadata, caption_approved=approved)
        post = self.db.get_post(post_id)
        if len(post['editados_msgs']) > 2:
            self.tg.edit_text(post['editados_msgs'][2], post_text(post, hint=True), markup=self.editados_markup(post))

    def job_replace_link(self, post_id: int, index: int, url: str, reply_to: int):
        """Troca o link `index` pelo produto do link que você mandou (com o seu link de afiliado e o mesmo sub_id)."""
        post = self.db.get_post(post_id)
        if not post or post['status'] != 'editado':
            return
        index = min(index, len(post['products']))   # número além da lista: entra no fim
        shopee = self.pipeline.shopee
        found = shopee.find_candidates(url)
        if not found:
            self.tg.react(reply_to, '🤔')
            self.tg.send_text(EDITADOS, "⚠️ Não encontrei o produto desse link. Mande o link do anúncio (produto).",
                              reply_to=reply_to)
            return
        new = found[0]
        new['commissionValue'] = commission_value(new)
        new['escolhido'] = True   # você escolheu: a validação antes de agendar só avisa, não tira
        products, links = list(post['products']), list(post['links'])
        same_shop = [i + 1 for i, p in enumerate(products) if str(p['shopId']) == str(new['shopId']) and i != index]
        link = shopee.affiliate_link(new, post['sub_id'])
        if index < len(products):
            products[index], links[index] = new, link
        else:
            products.append(new)
            links.append(link)
        fields = {'products': products, 'links': links}
        if index == 0:
            fields.update(product_key=f"{new['shopId']}:{new['itemId']}", product_name=new['productName'])
        self.db.update_post(post_id, **fields)
        post = self.db.get_post(post_id)
        if len(post['editados_msgs']) > 2:
            self.tg.edit_text(post['editados_msgs'][2], post_text(post, hint=True), markup=self.editados_markup(post))
        note = f"🔁 Link {index + 1} trocado por <b>{html.escape(new.get('shopName', ''))}</b>: {details(new)}"
        if same_shop:
            note += f"\n⚠️ Essa loja já está no link {', '.join(map(str, same_shop))}."
        self.tg.react(reply_to, '👍')
        self.tg.send_text(EDITADOS, note, reply_to=reply_to)

    def job_sold_out(self, post_id: int, index: int):
        """Link esgotado: anota (não volta por 7 dias), tira e repõe com a próxima loja conferida."""
        post = self.db.get_post(post_id)
        if not post or post['status'] != 'editado' or index >= len(post['products']):
            return
        self.db.mark_sold_out(f"{post['products'][index]['shopId']}:{post['products'][index]['itemId']}")
        fields = self.pipeline.replace_sold_out(post, index, self.db.is_sold_out)
        extra = fields.pop('reposto')
        self.db.update_post(post_id, **fields)
        post = self.db.get_post(post_id)
        if len(post['editados_msgs']) > 2:
            self.tg.edit_text(post['editados_msgs'][2], post_text(post, hint=True), markup=self.editados_markup(post))
        note = (f"🚫 Link {index + 1} tirado (esgotado)"
                + (f" e trocado por <b>{html.escape(extra.get('shopName', ''))}</b>." if extra
                   else ". Não havia outra loja conferida para repor."))
        if index == 0:
            note += f"\n⭐ Agora a divulgada é <b>{html.escape(post['products'][0].get('shopName', ''))}</b>."
        self.tg.send_text(EDITADOS, note, reply_to=post['editados_msgs'][2] if len(post['editados_msgs']) > 2 else None)

    def validate_before_agenda(self, post: Dict) -> Optional[Dict]:
        """
        Validação rigorosa (6 quadros, mesmo modelo) antes de agendar. Tira lojas extras que não são o produto
        do vídeo (e repõe com reservas validadas). Se o produto divulgado não bater, devolve None: o post volta
        para Editados com o motivo e o botão "Agendar mesmo assim".
        """
        e = html.escape
        v = self.pipeline.validate(post)
        if v.get('sem_ia'):   # IA_CONFERENCIA=nao: a Ginga confere vídeo × anúncio antes do envio
            return {'note': ''}
        result, reason = v['main']
        # A Shopee pune o DIVULGADO como "irrelevante" quando o vídeo não mostra exatamente o item da foto do
        # anúncio (inclusive outra cor/estampa/modelo). Só passa idêntico; o resto só com "Agendar mesmo assim".
        confirmed = post['metadata'].get('validacao_forcada') or \
            (post['metadata'].get('origem') == 'pack' and not PACK_CHECK)
        if pipeline_mod.ACCEPT_VARIATION and result == 'variacao':
            result = 'sim'   # só outra cor do mesmo produto: aceito (a capa mostra as variações)
        if result != 'sim' and not confirmed:
            self.db.update_post(post['id'], status='editado')
            post = self.db.get_post(post['id'])
            self.refresh_buttons(post)
            self.validation_alert(post, result, reason)
            return None
        lines = [f"🔎 <b>Validação antes da Agenda:</b> {len(v['products'])} link(s) idênticos ao vídeo"]
        if result != 'sim':
            lines.append(f"• ⚠️ Divulgado agendado mesmo assim (risco de irrelevante): {e(reason)}")
        lines += [f"• ❌ Tirei {e(shop)}: {e(why)}" for shop, _, why in v['removed']]
        lines += [f"• ➕ Pus {e(shop)} no lugar (validado)" for shop in v['added']]
        lines += [f"• ⚠️ {e(shop)} (escolhido por você) pode não ser idêntico: {e(why)}" for shop, _, why in v['warnings']]
        metadata = {**post['metadata'], 'validacao': f"{len(v['products'])} link(s) validados (mesmo modelo do vídeo)"}
        self.db.update_post(post['id'], products=v['products'], links=v['links'], metadata=metadata)
        return {'note': '\n'.join(lines)}

    def validation_alert(self, post: Dict, result: str, reason: str, from_agenda: bool = False):
        """Em Editados: por que o divulgado não passou e as saídas (anúncio idêntico, agendar mesmo assim)."""
        e = html.escape
        what = {'variacao': 'Outra variação (cor/estampa/modelo) da foto do anúncio',
                'nao': 'Diferente'}.get(result, 'Não deu para confirmar')
        alt = self.pipeline.find_identical(post)
        buttons = []
        if alt:
            self.db.update_post(post['id'], metadata={**post['metadata'], 'alternativa_identica': alt})
            buttons.append([(f"🔁 Usar {alt.get('shopName', '')[:22]} (idêntico)", f"vm:{post['id']}")])
        buttons.append([('📅 Agendar mesmo assim (risco)', f"af:{post['id']}")])
        alt_text = (f"\n\n✅ Achei um anúncio <b>idêntico ao vídeo</b>: {e(alt.get('shopName', ''))} · "
                    f"{details(alt)}\n{e(product_url(alt))}") if alt else \
            "\n\nNão achei outro anúncio idêntico. Responda os textos com <code>1 https://…</code> de um anúncio " \
            "cuja foto seja igual ao vídeo, ou descarte."
        buttons.append([('❌ Descartar', f"dc:{post['id']}")])
        origin = "Tirei da Agenda e voltei para cá" if from_agenda else "Não agendei"
        self.tg.send_text(
            EDITADOS, f"🔎 <b>Diferenças entre o vídeo e o anúncio</b> ({what.lower()})\n"
                      f"📦 {e(post['product_name'][:80])}\n\n{e(reason)}\n\n"
                      f"<i>Cor diferente também conta: a Shopee confere a cor da foto do anúncio.</i>\n\n"
                      f"<b>O que fazer:</b> a Shopee pune isso como \"produto irrelevante\". {origin}.{alt_text}",
            reply_to=post['editados_msgs'][2] if len(post['editados_msgs']) > 2 else None,
            markup=keyboard(*buttons))

    def clear_agenda(self, ids: List[int], note: str):
        """Tira da Agenda as mensagens de um post resolvido (em segundo plano: pode levar alguns segundos)."""
        if ids:
            self.submit(('tidy', list(ids), note))

    def summarized_msgs(self) -> List[int]:
        """Mensagens que o Telegram não deixou apagar e viraram o quadrado verde / linha "resolvido"."""
        try:
            return json.loads(self.db.get_meta('msgs_resumidas') or '[]')
        except ValueError:
            return []

    def job_tidy(self, ids: List[int], note: str) -> List[int]:
        """
        Apaga; o que não der vira quadrado verde/linha curta e fica anotado para ser apagado depois (quando o robô
        tiver a permissão "Apagar mensagens", na limpeza diária ou no /limparagenda).
        """
        old = set(self.summarized_msgs())
        retry = [i for i in ids if i in old]
        deleted, summarized, left = self.tg.tidy_report([i for i in ids if i not in old], note)
        if retry:   # já está verde: só tenta apagar de novo (não reenvia a imagem)
            failed = self.tg.delete(retry)
            deleted += [i for i in retry if i not in failed]
        self.db.forget_sent(deleted)
        self.db.set_meta('msgs_resumidas', json.dumps(sorted((old | set(summarized)) - set(deleted))[-3000:]))
        return left + [i for i in summarized + retry if i not in deleted]

    def job_clean_agenda(self, thread: Optional[int], quiet: bool = False):
        """
        /limparagenda (e todo dia sozinho): tudo que o robô mandou na Agenda e não é de um vídeo que ainda está lá
        (nem o resumo) sai: apagado ou, se o Telegram não deixar, vira o quadrado verde, que é apagado assim que o
        robô tiver a permissão "Apagar mensagens".
        """
        self.auto_posted()
        keep = {int(self.db.get_meta('agenda_resumo_msg', '0'))}
        for p in self.db.scheduled():
            keep |= set(p['agenda_msgs'])
        stale = [i for i in self.db.sent_in(AGENDA) if i not in keep]
        left = self.job_tidy(stale, "✅ resolvido") if stale else []
        self.refresh_agenda_summary(repost=True)
        if quiet and not left and not stale:
            return
        can = self.tg.can_delete()
        text = (f"🧹 Agenda limpa: apaguei {len(stale) - len(left)} mensagem(ns) de vídeos já resolvidos."
                if stale else "🧹 Nada para limpar nas mensagens que o robô conhece.")
        if left:
            text += f"\n🟩 {len(left)} o Telegram não deixou apagar (ficam como quadrado verde / \"resolvido\")."
            if self.tg.last_delete_error:
                text += f"\nMotivo dado pelo Telegram: <i>{html.escape(self.tg.last_delete_error[:200])}</i>"
        if can is False:
            text += ("\n\n⚠️ <b>O robô não tem permissão para apagar mensagens</b>, por isso os quadrados verdes. "
                     "No grupo: toque no nome do grupo → Administradores → AfiliDash Shopee Video Bot → ligue "
                     "<b>Apagar mensagens</b> → Salvar. Depois mande /limparagenda: os verdes somem.")
        elif left:
            text += " Tento apagar de novo no próximo /reorganizar ou /limparagenda."
        if not quiet:
            text += ("\n<i>Mensagens de antes de o robô anotar o que manda: essas, apague à mão "
                     "(segure numa, toque em Selecionar e marque as outras).</i>")
        self.tg.send_text(thread or AGENDA, text)

    def auto_posted(self):
        """
        Vídeo que já passou AUTO_POSTED_HOURS do horário e ficou esperando o ✅ Postei (ou a confirmação da LiA) vai
        sozinho para 🚀 Postados, com a data do horário agendado: você posta pelo app da LiA e não precisa tocar em
        cada um. Se a LiA avisar que falhou, a conferência dela reagenda o vídeo como sempre.
        """
        if AUTO_POSTED_HOURS <= 0:
            return
        limit = scheduler.now() - timedelta(hours=AUTO_POSTED_HOURS)
        for post in self.db.with_status('avisado', 'na_lia'):
            if post.get('scheduled_at') and datetime.fromisoformat(post['scheduled_at']) <= limit:
                try:
                    self.move_to_postados(post, f"⏱️ Considerado postado ({AUTO_POSTED_HOURS} h depois do "
                                                "horário, sem ✅ Postei)", via='auto', when=post['scheduled_at'])
                except Exception as e:
                    logger.warning(f"Post {post['id']}: não consegui mover para Postados ({e})")

    def back_to_editados(self, post: Dict, result: Optional[str] = None, reason: str = ''):
        """Tira o post da Agenda (apaga as mensagens dele lá) e manda de novo para Editados, sem horário."""
        self.clear_agenda(post['agenda_msgs'], f"↩️ {post['product_name'][:50]}: voltou para ✅ Editados")
        meta = {k: v for k, v in post['metadata'].items() if k not in ('validacao_forcada', 'lia_alertado')}
        self.db.update_post(post['id'], status='editado', scheduled_at=None, agenda_msgs=[], metadata=meta)
        post = self.db.get_post(post['id'])
        self.send_to_editados(post)
        if result:
            self.validation_alert(self.db.get_post(post['id']), result, reason, from_agenda=True)

    def job_use_identical(self, post_id: int):
        """Põe o anúncio idêntico ao vídeo como divulgado (1º link, mesmo sub_id) e agenda de novo."""
        post = self.db.get_post(post_id)
        alt = post['metadata'].get('alternativa_identica') if post else None
        if not alt or post['status'] != 'editado':
            return
        alt['commissionValue'] = commission_value(alt)
        rest = [(p, l) for p, l in zip(post['products'][1:], post['links'][1:])
                if f"{p['shopId']}:{p['itemId']}" != f"{alt['shopId']}:{alt['itemId']}"]
        products = [alt] + [p for p, _ in rest]
        links = [self.pipeline.shopee.affiliate_link(alt, post['sub_id'])] + [l for _, l in rest]
        meta = {k: v for k, v in post['metadata'].items() if k != 'alternativa_identica'}
        self.db.update_post(post_id, products=products, links=links, product_key=f"{alt['shopId']}:{alt['itemId']}",
                            product_name=alt['productName'], metadata=meta, status='agendando')
        self.job_approve(post_id)

    def job_approve(self, post_id: int):
        """
        Agendamento com rede de segurança: se algo falhar no meio (IA, vídeo, Telegram, agenda cheia), o post não fica
        preso em "⏳ Agendando…": volta a ser editável em Editados, com o motivo.
        """
        try:
            self._approve(post_id)
        except Exception as e:
            logger.exception(f"Agendamento do post {post_id} falhou")
            post = self.db.get_post(post_id)
            if not post or post['status'] != 'agendando':
                return
            self.db.update_post(post_id, status='editado')
            post = self.db.get_post(post_id)
            self.refresh_buttons(post)
            self.tg.send_text(EDITADOS, f"⚠️ Não consegui agendar <b>{html.escape(post['product_name'][:60])}</b> "
                                        f"({html.escape(str(e)[:150])}). Os botões voltaram: toque 📅 Aprovar e "
                                        "agendar de novo.",
                              reply_to=post['editados_msgs'][2] if len(post['editados_msgs']) > 2 else None)
        finally:
            self.approving.discard(post_id)

    def _approve(self, post_id: int):
        """Valida os produtos, junta a capa na abertura do vídeo, reserva o horário e move para a Agenda."""
        post = self.db.get_post(post_id)
        if not post or post['status'] != 'agendando':
            return   # já agendado/descartado (ex.: botão tocado duas vezes)
        checked = self.validate_before_agenda(post)
        if checked is None:
            return
        note = checked['note']
        post = self.db.get_post(post_id)
        final = str(Path(post['video_path']).with_name(f"final_{post_id}.mp4"))
        sticker = self.pick_sticker(post)
        if not self.pipeline.video.prepend_cover(post['cover_path'], post['video_path'], final, COVER_SECONDS,
                                                 sticker):
            self.db.update_post(post_id, status='editado')
            self.refresh_buttons(self.db.get_post(post_id))
            self.tg.send_text(EDITADOS, "⚠️ Não consegui juntar a capa ao vídeo. Tente aprovar de novo.",
                              reply_to=post['editados_msgs'][-1] if post['editados_msgs'] else None)
            return
        slot = self.next_slot(post)
        self.retire_editados(post, post['editados_msgs'], "📅 Agendado: está na ⏰ Agenda")
        self.db.update_post(post_id, status='agendado', scheduled_at=slot.isoformat(),
                            editados_msgs=[], final_video_path=final)
        self.resubid(self.db.get_post(post_id), force=True)   # sub_id definitivo, com a data da publicação
        post = self.db.get_post(post_id)
        ids = self.tg.send_cover_and_video(AGENDA, post['cover_path'], final)
        ids.append(self.tg.send_text(
            AGENDA, f"⏰ <b>{fmt_when(post['scheduled_at'])}</b>\n\n{post_text(post)}",
            markup=self.agenda_markup(post_id)))
        if note:
            ids.append(self.tg.send_text(AGENDA, note, reply_to=ids[-1]))
        self.db.update_post(post_id, agenda_msgs=ids)
        if self.lia and self.lia_when == 'aprovar':
            self.send_to_lia(self.db.get_post(post_id))
        elif self.is_priority(post):   # campanha (/prioridade): passa na frente de um vídeo comum
            new = self.bring_forward(post_id)
            if new:
                self.tg.send_text(AGENDA, f"🧡 Prioridade: <b>{html.escape(post['product_name'][:60])}</b> passou na frente "
                                          f"para <b>{fmt_when(new.isoformat())}</b>.", reply_to=ids[-1])

    def pick_sticker(self, post: Dict) -> Optional[str]:
        """
        Figurinha do vídeo (assets/figurinhas), variando: nunca a mesma de um dos últimos vídeos. 'cores' só em
        produto com variações (cartão de cores na capa); 'qualidade' só com nota 4,7+. FIGURINHAS=nao desliga.
        """
        if os.getenv('FIGURINHAS', 'nao').strip().lower() not in ('sim', '1', 'true'):   # desligadas desde 24/11
            return None
        folder = BASE / 'assets' / 'figurinhas'
        files = sorted(folder.glob('*.png'))
        if not files:
            return None
        has_colors = bool(post.get('sticker_path')) or post.get('variacoes') == 'ok'
        rating = float((post.get('products') or [{}])[0].get('ratingStar') or 0)
        ok = [f for f in files if (has_colors or 'cores' not in f.name)
              and (rating >= 4.7 or 'qualidade' not in f.name)]
        recent = json.loads(self.db.get_meta('figurinhas_recentes', '[]') or '[]')
        fresh = [f for f in ok if f.name not in recent] or ok
        if has_colors and any('cores' in f.name for f in fresh) and random.random() < 0.4:
            fresh = [f for f in fresh if 'cores' in f.name]   # produto com cores: às vezes avisa das cores
        choice = random.choice(fresh)
        self.db.set_meta('figurinhas_recentes', json.dumps((recent + [choice.name])[-6:]))
        return str(choice)

    def next_slot(self, post: Dict) -> datetime:
        """Próximo horário livre da agenda para o post (os já postados contam no limite do dia)."""
        since = (scheduler.now() - timedelta(days=2)).isoformat()
        posted = [p for p in self.db.with_status('postado') if p['posted_at'] and p['posted_at'] >= since]
        last = max((p['posted_at'] for p in posted), default=None)
        others = [p for p in self.db.scheduled() if p['id'] != post['id']]
        return scheduler.next_slot(post['product_key'], others, posted=posted,
                                   last_posted=datetime.fromisoformat(last) if last else None)

    def reschedule(self, post: Dict, reason: str):
        """
        A LiA não conseguiu publicar: o post ganha o próximo horário livre da agenda (mesmas regras) e, nessa
        hora, vai de novo para a LiA, até ser publicado. Avisa na Agenda com o motivo e o novo horário.
        """
        slot = self.next_slot(post)
        tries = post['metadata'].get('lia_tentativas', 0) + 1
        self.db.update_post(post['id'], status='agendado', scheduled_at=slot.isoformat(), posted_at=None,
                            posted_via=None, metadata={**post['metadata'], 'lia_tentou': True,
                                                       'lia_tentativas': tries, 'lia_alertado': False})
        self.resubid(self.db.get_post(post['id']))   # a data da publicação mudou: sub_id e links acompanham
        post = self.db.get_post(post['id'])
        text = f"⏰ <b>{fmt_when(post['scheduled_at'])}</b>\n\n{post_text(post)}"
        msgs = post['agenda_msgs']
        if len(msgs) > 2 and self.tg.edit_text(msgs[2], text, markup=self.agenda_markup(post['id'])):
            ids = list(msgs)
        else:   # as mensagens da Agenda já tinham sido apagadas (ex.: tinha ido para Postados)
            video = post.get('final_video_path') or post['video_path']
            ids = self.tg.send_cover_and_video(AGENDA, post['cover_path'], video) if Path(video).exists() else []
            ids.append(self.tg.send_text(AGENDA, text, markup=self.agenda_markup(post['id'])))
        ids.append(self.tg.send_text(
            AGENDA, f"❌ <b>A LiA não conseguiu publicar</b> {html.escape(post['product_name'][:60])} "
                    f"(tentativa {tries})\nMotivo: {html.escape(reason)}\n\n🔁 <b>Reagendado para "
                    f"{fmt_when(post['scheduled_at'])}</b>: nessa hora mando de novo. Deixe o tablet/celular "
                    "ligado e conectado.", reply_to=ids[-1] if ids else None, markup=self.agenda_markup(post['id'])))
        self.db.update_post(post['id'], agenda_msgs=ids)

    def resubid(self, post: Dict, force: bool = False) -> bool:
        """
        Refaz o sub_id com a data agendada (SV-<data>-<produto>) e os links com ele. Vídeo e horário não
        mudam. Se a Shopee falhar, mantém o sub_id e os links que já estavam.
        """
        when = datetime.fromisoformat(post['scheduled_at']).astimezone(scheduler.TZ).date()
        name = post['metadata'].get('short_name') or nome_do_sub_id(post['sub_id'])
        if not force and post['sub_id'].startswith(prefixo(when)):
            return False   # já está com a data certa
        sub_id = novo_sub_id(name, when)
        try:
            links = [self.pipeline.shopee.affiliate_link(p, sub_id) for p in post['products']]
        except Exception as e:
            logger.warning(f"Não consegui refazer os links do post {post['id']} com o sub_id {sub_id}: {e}")
            return False
        self.db.update_post(post['id'], sub_id=sub_id, links=links)
        logger.info(f"Post {post['id']}: sub_id {post['sub_id']} -> {sub_id}")
        return True

    def job_resubid_agenda(self):
        """Posts que já estavam na Agenda: sub_id novo com a data agendada e a mensagem atualizada."""
        changed = 0
        for post in self.db.with_status('agendado', 'avisado'):
            if not post['scheduled_at'] or not self.resubid(post):
                continue
            changed += 1
            post = self.db.get_post(post['id'])
            if len(post['agenda_msgs']) > 2:
                self.tg.edit_text(post['agenda_msgs'][2], f"⏰ <b>{fmt_when(post['scheduled_at'])}</b>\n\n{post_text(post)}",
                                  markup=self.agenda_markup(post['id']))
        if changed:
            self.tg.send_text(AGENDA, f"🏷️ Sub_id atualizado em {changed} post(s) da Agenda: agora é "
                                      "SV-&lt;data da publicação&gt;-&lt;produto&gt;. Vídeos e horários não mudaram.")

    # ---------- Agenda / LiA ----------

    def agenda_markup(self, post_id: int) -> str:
        row = [('✅ Postei', f"ok:{post_id}")]
        if self.lia:
            row.append(('📤 Enviar à LiA', f"la:{post_id}"))
        return keyboard(row, [('↩️ Voltar p/ Editados', f"bk:{post_id}"), ('❌ Descartar', f"dc:{post_id}")])

    def send_to_lia(self, post: Dict):
        self.db.update_post(post['id'], status='enviando')
        self.submit(('lia', post['id']))

    def job_lia(self, post_id: int):
        """Manda o vídeo final para a LiA e toca em Publicar; deu certo → Postados."""
        post = self.db.get_post(post_id)
        if not post or post['status'] != 'enviando':
            return
        reply_to = post['agenda_msgs'][-1] if post['agenda_msgs'] else None
        try:
            result = lia_sender.send(post)
        except Exception as e:
            if not isinstance(e, lia_sender.LiaError):
                logger.exception("Falha ao enviar à LiA")
            self.reschedule(post, f"não consegui passar o vídeo para a LiA ({e})")
            return
        if result.published:   # a publicação acontece depois, no aparelho: confirmo lendo a LiA
            self.db.update_post(post_id, status='na_lia', lia_msg_id=result.sent_id, lia_sent_at=time.time())
            msg_id = self.tg.send_text(AGENDA, f"🤖 <b>{html.escape(post['product_name'][:60])}</b> está com a LiA, "
                                               "publicando. Te aviso se der problema.", reply_to=reply_to)
            self.db.update_post(post_id, agenda_msgs=post['agenda_msgs'] + [msg_id])
            return
        self.db.update_post(post_id, status='avisado')
        if result.organized:   # não reenvia: ficaria repetido no app dela
            msg_id = self.tg.send_text(
                AGENDA, f"📲 <b>{html.escape(post['product_name'][:60])}</b>: a LiA não publicou, só deixou o vídeo "
                        "organizado no app dela. Abra o app da LiA → Nova postagem e publique; depois toque "
                        "✅ Postei aqui.", reply_to=reply_to, markup=self.agenda_markup(post_id))
            self.db.update_post(post_id, agenda_msgs=post['agenda_msgs'] + [msg_id])
            return
        msg_id = self.tg.send_text(
            AGENDA, f"📤 Enviado à LiA: falta tocar <b>Publicar</b> na conversa com ela. Depois toque ✅ Postei."
                    f"\n\n{lia_sender.summary_html(result)}", reply_to=reply_to, markup=self.agenda_markup(post_id))
        self.db.update_post(post_id, agenda_msgs=post['agenda_msgs'] + [msg_id])

    def job_lia_check(self):
        """Confere na conversa com a LiA se os vídeos foram publicados ou se ela não conseguiu."""
        waiting = [p for p in self.db.with_status('na_lia') if p.get('lia_msg_id')]
        if not waiting:
            return
        try:
            results = lia_sender.check(waiting)
        except Exception as e:
            logger.warning(f"Não consegui ler a conversa com a LiA: {e}")
            return
        for post in waiting:
            outcome = results.get(post['id'])
            reply_to = post['agenda_msgs'][-1] if post['agenda_msgs'] else None
            if outcome and outcome[0] == 'ok':
                self.move_to_postados(post, "🤖 Publicado pela LiA", via='lia', when=outcome[2])
            elif outcome:
                self.reschedule(post, outcome[1])
            elif time.time() - (post.get('lia_sent_at') or time.time()) > LIA_ALERT_SECONDS \
                    and not post['metadata'].get('lia_alertado'):
                self.db.update_post(post['id'], metadata={**post['metadata'], 'lia_alertado': True})
                msg_id = self.tg.send_text(
                    AGENDA, f"⏳ A LiA ainda não confirmou a publicação de "
                            f"<b>{html.escape(post['product_name'][:60])}</b> (faz mais de "
                            f"{LIA_ALERT_SECONDS // 3600} h). O tablet/celular está ligado? Se já postou, toque ✅ Postei.",
                    reply_to=reply_to, markup=self.agenda_markup(post['id']))
                self.db.update_post(post['id'], agenda_msgs=post['agenda_msgs'] + [msg_id])

    def on_pause_command(self, thread: Optional[int], command: str):
        """/pausar (até /retomar) ou /pausar 25/10 18:30: nada vai para a LiA até lá; depois a Agenda é refeita."""
        parts = command.split()[1:]
        if not parts:
            self.db.set_meta('pausa_ate', 'indefinida')
            self.tg.send_text(thread, "⏸️ Postagens pausadas: nada vai para a LiA até você mandar /retomar.")
            return
        try:
            d, m = (int(x) for x in parts[0].split('/')[:2])
            hh, mm = (int(x) for x in (parts[1] if len(parts) > 1 else '00:00').split(':'))
            now = scheduler.now()
            until = datetime(now.year + (1 if m < now.month else 0), m, d, hh, mm, tzinfo=scheduler.TZ)
        except (ValueError, IndexError):
            self.tg.send_text(thread, "Use /pausar 25/10 18:30 (ou só /pausar, até /retomar).")
            return
        self.db.set_meta('pausa_ate', until.isoformat())
        self.tg.send_text(thread, f"⏸️ Postagens pausadas até {fmt_when(until.isoformat())}. Os vídeos agendados nesse "
                                  "período ganham novos horários quando a pausa acabar.")

    def job_replan(self, thread: Optional[int]):
        """
        Refaz os horários de todos os posts agendados (depois de uma pausa, ou com /reorganizar): em ordem, nos
        próximos lotes livres (AGENDA_HORARIOS, 30 por dia desde 22/12). Os que já estão com a LiA ou esperando você não mudam.
        """
        now = scheduler.now()
        since = (now - timedelta(days=2)).isoformat()
        posted = [p for p in self.db.with_status('postado') if p['posted_at'] and p['posted_at'] >= since]
        fixed = [p for p in self.db.scheduled() if p['status'] != 'agendado' and p['scheduled_at']]
        movable = sorted((p for p in self.db.with_status('agendado') if p['scheduled_at']),
                         key=lambda p: (not self.is_priority(p), p['scheduled_at'], p['id']))   # /prioridade primeiro
        assigned, plan = [], []
        for post in movable:
            slot = scheduler.next_slot(post['product_key'], fixed + assigned, now, posted=posted)
            assigned.append({'scheduled_at': slot.isoformat(), 'product_key': post['product_key']})
            plan.append((post, slot))
        moved = 0
        for post, slot in plan:
            if post['scheduled_at'] == slot.isoformat():
                continue
            moved += 1
            self.db.update_post(post['id'], scheduled_at=slot.isoformat())
            self.resubid(self.db.get_post(post['id']))
            post = self.db.get_post(post['id'])
            if len(post['agenda_msgs']) > 2:
                self.tg.edit_text(post['agenda_msgs'][2], f"⏰ <b>{fmt_when(post['scheduled_at'])}</b>\n\n{post_text(post)}",
                                  markup=self.agenda_markup(post['id']))
        lines = []
        for slot in sorted({s for _, s in plan}):
            names = [html.escape(p['product_name'][:30]) for p, s in plan if s == slot]
            lines.append(f"<b>{fmt_when(slot.isoformat())}</b> ({scheduler.period(slot)}, {len(names)}): "
                         + ' · '.join(names))
        text = (f"🗓️ <b>Agenda reorganizada</b>: {len(plan)} vídeo(s), {scheduler.POSTS_PER_DAY} por dia nos horários da "
                f"audiência ({', '.join(f'{h}h:{n}' for h, n in scheduler.SLOTS)}); {moved} mudaram de horário.\n\n"
                + '\n'.join(lines)) if plan else "🗓️ Nenhum vídeo agendado para reorganizar."
        self.tg.send_text(thread, text[:4000])
        self.agenda_last = ''
        # junto: tira da Agenda as mensagens dos vídeos que você já marcou ✅ Postei (ou descartou)
        self.submit(('clean_agenda', thread or AGENDA, True))

    def job_validate_agenda(self, thread: Optional[int]):
        """
        Validação rigorosa dos posts que já estão na Agenda (montados antes dela): tira lojas extras que não são o
        produto do vídeo; se o divulgado não bater, o post fica retido (não vai para a LiA) até você decidir.
        """
        from ai_client import conferencia_on
        if not conferencia_on():
            self.tg.send_text(thread or AGENDA, "🔎 A conferência por IA está desligada (IA_CONFERENCIA=nao): a Ginga "
                                                "confere vídeo × anúncio antes do envio. Nada foi mudado na Agenda.")
            return
        e = html.escape
        kept, fixed, held = 0, [], []
        for post in self.db.with_status('agendado', 'avisado'):
            try:
                v = self.pipeline.validate(post)
            except Exception as err:
                logger.warning(f"Validação do post {post['id']} falhou: {err}")
                continue
            result, reason = v['main']
            meta = {**post['metadata'], 'validacao': f"{len(v['products'])} link(s) validados (mesmo modelo do vídeo)"}
            self.db.update_post(post['id'], products=v['products'], links=v['links'], metadata=meta)
            if result != 'sim' and not post['metadata'].get('validacao_forcada'):   # divulgado: só idêntico
                held.append(f"{e(post['product_name'][:45])}: {e(reason)}")
                self.back_to_editados(self.db.get_post(post['id']), result, reason)
                continue
            elif v['removed'] or v['added']:
                fixed.append(f"{e(post['product_name'][:45])}: tirei {len(v['removed'])}, pus {len(v['added'])}")
            else:
                kept += 1
            post = self.db.get_post(post['id'])
            if len(post['agenda_msgs']) > 2:
                self.tg.edit_text(post['agenda_msgs'][2], f"⏰ <b>{fmt_when(post['scheduled_at'])}</b>\n\n{post_text(post)}",
                                  markup=self.agenda_markup(post['id']))
        parts = [f"🔎 <b>Validação da Agenda</b>\n✅ {kept} post(s) ok"]
        if fixed:
            parts.append(f"🔧 {len(fixed)} com lojas extras trocadas:\n" + '\n'.join(f"• {f}" for f in fixed))
        if held:
            parts.append(f"↩️ {len(held)} voltaram para ✅ Editados (o produto divulgado não é idêntico ao vídeo; lá "
                         "você escolhe: anúncio idêntico, agendar mesmo assim ou descartar):\n"
                         + '\n'.join(f"• {h}" for h in held))
        self.tg.send_text(thread, '\n\n'.join(parts))

    def job_lia_retro(self, thread: Optional[int] = None):
        """
        Confere a conversa toda com a LiA e acerta cada vídeo pelo resultado da ÚLTIMA tentativa:
        - deu certo (reenviado depois de uma falha, inclusive): fica em Postados com a data/hora real da
          mensagem "Vídeo salvo na Shopee";
        - falhou e não houve tentativa depois: ganha um novo horário na Agenda (reagendado) e é reenviado nele.
        """
        try:
            results = lia_sender.recent_outcomes()
        except Exception as e:
            logger.warning(f"Não consegui ler a conversa com a LiA: {e}")
            if thread:
                self.tg.send_text(thread, f"⚠️ Não consegui ler a conversa com a LiA: {html.escape(str(e)[:200])}")
            return
        fixed, back = [], []
        # posts 'na_lia' (reenviados, esperando a LiA) ficam com a checagem de 5 min, que só olha as respostas
        # depois do envio: aqui uma falha antiga do mesmo produto os reagendaria por engano
        for post in self.db.with_status('postado', 'avisado'):
            sent_to_lia = post.get('lia_msg_id') or post['metadata'].get('lia_tentou') or post.get('posted_via') == 'lia'
            if not sent_to_lia:
                continue
            outcome = next((v for k, v in results.items() if lia_sender.same_product(k, post['product_name'])), None)
            if not outcome:
                continue
            status, text, when = outcome
            real = datetime.fromisoformat(when).astimezone(scheduler.TZ)
            if status == 'ok' and post['status'] == 'postado':
                if post['posted_at'] != real.isoformat(timespec='seconds'):
                    self.db.update_post(post['id'], posted_at=real.isoformat(timespec='seconds'), posted_via='lia')
                    fixed.append(f"{post['product_name'][:45]} → {real:%d/%m %H:%M}")
            elif status == 'ok':
                self.move_to_postados(post, "🤖 Publicado pela LiA", via='lia', when=when)
                fixed.append(f"{post['product_name'][:45]} → {real:%d/%m %H:%M}")
            elif post['status'] == 'postado':
                self.reschedule(post, text)
                back.append(post['product_name'][:50])
        parts = []
        if fixed:
            parts.append(f"✅ {len(fixed)} vídeo(s) publicados pela LiA, com a data/hora real da postagem:\n"
                         + '\n'.join(f"• {html.escape(f)}" for f in fixed))
        if back:
            parts.append(f"❌ {len(back)} vídeo(s) não foram publicados e foram reagendados na ⏰ Agenda:\n"
                         + '\n'.join(f"• {html.escape(n)}" for n in back))
        if parts or thread:
            self.tg.send_text(thread or AGENDA, "🔎 <b>Conferi a conversa com a LiA</b>\n\n"
                              + ('\n\n'.join(parts) if parts else "Tudo certo: nenhum vídeo ficou sem publicar."))

    def move_to_postados(self, post: Dict, label: str = "✅ Postado", via: str = 'manual',
                         when: Optional[str] = None, announce: bool = True):
        """`when`: horário real da publicação (ex.: a mensagem "Vídeo salvo na Shopee" da LiA); sem ele, agora."""
        posted_at = (datetime.fromisoformat(when).astimezone(scheduler.TZ) if when else scheduler.now())
        self.clear_agenda(post['agenda_msgs'], f"✅ {post['product_name'][:50]}: postado (está em 🚀 Postados)")
        self.db.update_post(post['id'], status='postado', agenda_msgs=[],
                            posted_at=posted_at.isoformat(timespec='seconds'), posted_via=via)
        if announce:
            self.tg.send_photo(POSTADOS, post['cover_path'], postados_caption(post, label))

    def on_post_all_command(self, thread: Optional[int]):
        """/posteitudo: pergunta antes de marcar como postados os vídeos que estão na Agenda."""
        posts = self.db.scheduled()
        target = thread or AGENDA
        if not posts:
            self.tg.send_text(target, "✅ A Agenda já está vazia: nenhum vídeo esperando ✅ Postei.")
            return
        now = scheduler.now()
        past = [p for p in posts if p.get('scheduled_at') and datetime.fromisoformat(p['scheduled_at']) <= now]
        rows = [[(f"✅ Sim, marcar os {len(posts)} como postados", "pt:all")]]
        if past and len(past) < len(posts):
            rows.append([(f"Só os {len(past)} cujo horário já passou", "pt:past")])
        rows.append([("Cancelar", "pt:no")])
        self.tg.send_text(target, f"🚀 <b>Marcar como postados de uma vez?</b>\n\nNa Agenda: <b>{len(posts)}</b> "
                                  f"vídeo(s) ({len(past)} com o horário já passado, {len(posts) - len(past)} "
                                  "com horário no futuro). Eles vão para 🚀 Postados e as mensagens deles saem da "
                                  "Agenda. Não manda nada para a LiA.", markup=keyboard(*rows))

    def on_post_all_button(self, cb: Dict, which: str):
        msg = (cb.get('message') or {}).get('message_id')
        if which == 'no':
            self.tg.answer_callback(cb['id'], 'Ok, nada mudou')
            if msg:
                self.tg.edit_text(msg, "Cancelado: a Agenda ficou como estava.", markup=keyboard())
            return
        now = scheduler.now()
        posts = [p for p in self.db.scheduled()
                 if which == 'all' or (p.get('scheduled_at') and datetime.fromisoformat(p['scheduled_at']) <= now)]
        names = []
        for post in posts:
            when = post.get('scheduled_at')
            if not when or datetime.fromisoformat(when) > now:
                when = None   # horário no futuro: postado agora
            self.move_to_postados(post, "✅ Postado (marcado com /posteitudo)", when=when, announce=False)
            names.append(post['product_name'][:45])
        self.tg.answer_callback(cb['id'], f"{len(posts)} vídeo(s) movidos para Postados")
        if msg:
            self.tg.edit_text(msg, f"✅ {len(posts)} vídeo(s) marcados como postados. Limpando as mensagens "
                                   "deles da Agenda…", markup=keyboard())
        if names:
            self.tg.send_text(POSTADOS, f"🚀 <b>{len(names)} vídeo(s) marcados como postados de uma vez</b> "
                                        "(/posteitudo):\n" + '\n'.join(f"• {html.escape(n)}" for n in names)[:3800])
        self.submit(('clean_agenda', AGENDA, True))

    def job_variations(self, post_id: int, file_id: str, reply_to: int):
        """Print das variações → cartão → capa refeita (precisa aprovar de novo)."""
        post = self.db.get_post(post_id)
        if not post or post['status'] != 'editado':
            return
        folder = Path(post['video_path']).parent / f"variacoes_post_{post_id}"
        image = self.tg.download(file_id, folder)
        card = self.pipeline.variations_card_from_print(str(image), folder)
        if not card:
            self.tg.react(reply_to, '🤔')
            self.tg.send_text(EDITADOS, "⚠️ Não encontrei as miniaturas das variações nesse print. "
                                        "Mande um print em que elas apareçam (ou toque em Sem variações).",
                              reply_to=reply_to)
            return
        cover = self.pipeline.make_cover(post['video_path'], post['metadata']['cover_title'], card)
        self.retire_editados(post, post['editados_msgs'] + [reply_to], "↪️ Capa refeita com as variações: use a mensagem nova abaixo")
        self.db.update_post(post_id, sticker_path=card, cover_path=cover, cover_approved=0, variacoes='ok')
        self.send_to_editados(self.db.get_post(post_id))

    def on_editados_reply(self, msg: Dict):
        target = msg['reply_to_message']['message_id']
        post = self.db.post_by_editados_msg(target) or next(
            (p for p in self.db.with_status('editado') if target in p['metadata'].get('msgs_antigas', [])), None)
        if not post:
            if not msg['reply_to_message'].get('from', {}).get('is_bot'):
                return   # resposta a uma mensagem sua: conversa, não é para o robô
            self.tg.react(msg['message_id'], '🤔')
            self.tg.send_text(EDITADOS, "Esta mensagem é de um vídeo que não está mais em ✅ Editados (já foi "
                                        "agendado ou descartado). Veja o que falta no tópico 📌 Pendências.",
                              reply_to=msg['message_id'])
            return
        image_id = None
        if msg.get('photo'):
            image_id = msg['photo'][-1]['file_id']  # maior resolução
        elif msg.get('document', {}).get('mime_type', '').startswith('image/'):
            image_id = msg['document']['file_id']
        text = (msg.get('text') or '').strip()
        if image_id and post.get('troca') == 'pendente':
            self.tg.send_text(EDITADOS, "Antes do print, escolha a loja que vai divulgar "
                                        "(botões da mensagem 💰).", reply_to=msg['message_id'])
        elif image_id:
            self.tg.react(msg['message_id'], '👌')
            self.submit(('variations', post['id'], image_id, msg['message_id']))
        elif text and re.match(r'^\s*\d\s+\S', text) and extract_shopee_links(text):  # "3 <link>": troca o link 3
            self.tg.react(msg['message_id'], '👌')
            self.submit(('replace_link', post['id'], int(text.strip()[0]) - 1, extract_shopee_links(text)[0],
                         msg['message_id']))
        elif text and extract_shopee_links(text):
            self.tg.send_text(EDITADOS, "Para trocar um link, mande o <b>número</b> dele e o link novo, "
                                        "ex.: <code>3 https://s.shopee.com.br/…</code>", reply_to=msg['message_id'])
        elif text and '#' in text:  # com hashtags: é uma legenda sua
            self.tg.react(msg['message_id'], '✍')
            self.submit(('caption', post['id'], text))
        elif text:
            self.tg.react(msg['message_id'], '✍')
            self.submit(('headline', post['id'], text[:60]))

    # ---------- Botões ----------

    def on_variation_ok(self, cb: Dict, msg_id: int):
        """✅ Pode seguir: outra variação confirmada por você, refaz com o mesmo link sem conferir."""
        failure = self.db.find_failure(msg_id, 0)
        if not failure or failure['msg_id'] != msg_id or not failure.get('link'):
            self.tg.answer_callback(cb['id'], 'Já resolvido')
            return
        self.db.remove_failure(msg_id)
        self.tg.edit_markup(failure['err_msg_id'], keyboard())
        self.tg.answer_callback(cb['id'], 'Ok, seguindo com este link')
        self.enqueue_video(msg_id, failure['file_id'], failure['link'], failure['text'], trust_link=True)

    def refresh_buttons(self, post: Dict):
        """Põe os botões atuais na mensagem dos textos (posts enviados antes de uma atualização)."""
        if len(post['editados_msgs']) > 2:
            self.tg.edit_markup(post['editados_msgs'][2], self.editados_markup(post))

    def on_callback(self, cb: Dict):
        action, _, raw_id = cb.get('data', '').partition(':')
        logger.info(f"Botão {cb.get('data', '')}")
        if action == 'vk' and raw_id.isdigit():
            self.on_variation_ok(cb, int(raw_id))
            return
        if action == 'pm':   # 📦 Pack: montar de novo (pack com erro ou o que sumiu no /packs)
            self.on_pack_redo(cb, raw_id)
            return
        if action == 'pk':   # 📦 Pack: loja escolhida para divulgar
            self.on_pack_choice(cb, raw_id)
            return
        if action == 'r4':   # /retidos: confirmação do reprocessamento dos retidos pelo 429
            self.on_held_button(cb, raw_id)
            return
        if action == 'pt':   # /posteitudo: confirmação
            self.on_post_all_button(cb, raw_id)
            return
        if action == 'rt' and raw_id.isdigit():   # 🔁 tentar de novo um vídeo que falhou por erro/conexão
            failure = self.db.find_failure(int(raw_id), 0)
            if not failure or failure['msg_id'] != int(raw_id) or not failure.get('link'):
                self.tg.answer_callback(cb['id'], 'Já resolvido (ou não achei o link: responda o vídeo com ele)')
                return
            self.db.remove_failure(failure['msg_id'])
            self.tg.edit_markup(failure['err_msg_id'], keyboard())
            self.tg.answer_callback(cb['id'], 'Ok, preparando de novo…')
            self.enqueue_video(failure['msg_id'], failure['file_id'], failure['link'], failure['text'])
            return
        if action == 'wv':   # 🏆 vencedores: nova versão do vídeo de um produto que já vende
            self.on_new_version(cb, raw_id)
            return
        if action == 'nv':   # 🎙 narração escolhida (nv:<mensagem>.<n>) ou outras 4 (nv:<mensagem>.0)
            self.on_narration_button(cb, raw_id)
            return
        if action == 'pc' and raw_id.isdigit():
            failure = self.db.find_failure(int(raw_id), 0)
            if not failure or not failure.get('link'):
                self.tg.answer_callback(cb['id'], 'Não achei o link desse vídeo')
                return
            self.tg.answer_callback(cb['id'], 'Gerando o prompt corrigido em 🎬 Prompts…')
            self.submit(('prompt', failure['link'], f"O vídeo anterior saiu com o produto diferente do anúncio; corrija: {(failure.get('reason') or '')[:600]}",
                         None, None))
            return
        post = self.db.get_post(int(raw_id)) if raw_id.isdigit() else None
        if not post:
            self.tg.answer_callback(cb['id'], 'Post não encontrado')
            return
        tapped = (cb.get('message') or {}).get('message_id')
        self.on_post_button(cb, post, action, tapped)
        # Botão tocado numa mensagem antiga do vídeo (o Telegram não deixou apagar quando ele foi refeito): a ação
        # vale para o vídeo certo; a mensagem tocada também mostra os botões atuais, para não parecer travada.
        if tapped and tapped not in post['editados_msgs'] and (action in ('cv', 'ca', 'ap') or action[:2] == 'eg'):
            current = self.db.get_post(post['id'])
            if current['status'] == 'editado' and len(current['editados_msgs']) > 2:
                self.tg.edit_markup(tapped, self.editados_markup(current))

    def on_post_button(self, cb: Dict, post: Dict, action: str, tapped: Optional[int]):
        if action == 'sv' and post['status'] == 'editado':
            pedido = post['editados_msgs'][3:]
            self.retire_editados(post, pedido, "✔️ Sem variações")
            self.db.update_post(post['id'], variacoes='sem', editados_msgs=post['editados_msgs'][:3])
            self.tg.answer_callback(cb['id'], 'Ok, capa sem cartão de variações')

        elif (action == 'mm' or action[:2] == 'tm' and action[2:].isdigit()) and post['status'] == 'editado' \
                and post.get('troca') == 'pendente':
            escolha = int(action[2:]) - 1 if action != 'mm' else None
            self.tg.answer_callback(cb['id'], 'Trocando a loja divulgada…' if escolha is not None
                                    else 'Ok, mantendo o seu link')
            self.submit(('switch', post['id'], escolha))

        elif action in ('cv', 'ap') and post['status'] == 'editado' and post.get('troca') == 'pendente':
            self.tg.answer_callback(cb['id'], 'Antes, escolha a loja que vai divulgar')

        elif action == 'cv' and post['status'] == 'editado' and post.get('variacoes') == 'pendente' \
                and not post.get('sticker_path'):
            self.tg.answer_callback(cb['id'], 'Antes, mande o print das variações (ou toque em Sem variações)')

        elif action == 'cv' and post['status'] == 'editado':
            if post['cover_approved']:
                self.refresh_buttons(post)
                self.tg.answer_callback(cb['id'], 'Capa já aprovada')
                return
            self.db.update_post(post['id'], cover_approved=1)
            self.refresh_buttons(self.db.get_post(post['id']))
            self.tg.answer_callback(cb['id'], 'Capa aprovada')

        elif action == 'ap' and post['status'] == 'editado' and not post['cover_approved']:
            self.refresh_buttons(post)
            self.tg.answer_callback(cb['id'], 'Aprove a capa primeiro (⬜ Aprovar capa)')

        elif action == 'ap' and post['status'] == 'editado' and not post.get('caption_approved'):
            self.refresh_buttons(post)  # mensagens antigas não tinham o botão da legenda
            self.tg.answer_callback(cb['id'], 'Aprove a legenda primeiro (⬜ Aprovar legenda, logo acima)')

        elif action == 'ca' and post['status'] == 'editado':
            if post.get('caption_approved'):
                self.tg.answer_callback(cb['id'], 'Legenda já aprovada')
                return
            self.db.update_post(post['id'], caption_approved=1)
            self.refresh_buttons(self.db.get_post(post['id']))
            self.tg.answer_callback(cb['id'], 'Legenda aprovada')

        elif action == 'lg' and post['status'] == 'editado':
            self.tg.answer_callback(cb['id'], 'Gerando outra legenda…')
            self.submit(('caption', post['id'], None))

        elif action == 'ap' and post['status'] == 'editado':
            self.db.update_post(post['id'], status='agendando')
            waiting = keyboard([('⏳ Agendando…', f"ag:{post['id']}")])
            for m in {post['editados_msgs'][2] if len(post['editados_msgs']) > 2 else None, tapped} - {None}:
                self.tg.edit_markup(m, waiting)
            ahead = len(self.approving)
            self.tg.answer_callback(cb['id'], 'Validando os produtos e agendando… (até 1 minuto' +
                                    (f"; {ahead} vídeo(s) na frente)" if ahead else ')'))
            self.submit(('approve', post['id']))

        elif action[:2] == 'eg' and action[2:].isdigit() and post['status'] == 'editado':
            index = int(action[2:]) - 1
            if index >= len(post['links']):
                self.tg.answer_callback(cb['id'], 'Esse link já foi trocado')
                return
            self.tg.answer_callback(cb['id'], f"Trocando o link {index + 1} (esgotado)…")
            self.submit(('soldout', post['id'], index))

        elif action == 'vm' and post['status'] == 'editado' and post['metadata'].get('alternativa_identica'):
            self.tg.answer_callback(cb['id'], 'Trocando pelo anúncio idêntico e agendando…')
            self.submit(('use_identical', post['id']))

        elif action == 'af' and post['status'] == 'editado':
            self.db.update_post(post['id'], status='agendando',
                                metadata={**post['metadata'], 'validacao_forcada': True})
            self.tg.answer_callback(cb['id'], 'Ok, agendando mesmo assim…')
            self.submit(('approve', post['id']))

        elif action == 'ag' and post['status'] == 'agendando' and post['id'] not in self.approving:
            # ficou "⏳ Agendando…" sem nada em andamento (ex.: falha antiga): agenda de novo
            self.tg.answer_callback(cb['id'], 'Retomando o agendamento deste vídeo…')
            self.submit(('approve', post['id']))

        elif action == 'ag' and post['status'] == 'agendando':
            ahead = max(len(self.approving) - 1, 0)
            self.tg.answer_callback(cb['id'], 'Já estou agendando, aguarde' +
                                    (f" ({ahead} vídeo(s) na frente, ~1 min cada)" if ahead else ' uns segundos'))

        elif action == 'ag' and post['status'] == 'editado':
            self.refresh_buttons(post)
            if tapped and tapped not in post['editados_msgs']:
                self.tg.edit_markup(tapped, self.editados_markup(post))
            self.tg.answer_callback(cb['id'], 'Não agendou: os botões voltaram, veja o aviso logo abaixo')

        elif action == 'hl' and post['status'] == 'editado':
            self.tg.answer_callback(cb['id'], 'Gerando outra headline…')
            self.submit(('headline', post['id'], None))

        elif action == 'dc' and post['status'] in ('editado', 'agendado', 'avisado', 'na_lia'):
            self.retire_editados(post, post['editados_msgs'], "❌ Descartado")
            self.clear_agenda(post['agenda_msgs'], f"❌ {post['product_name'][:50]}: descartado")
            self.db.update_post(post['id'], status='descartado',
                                discarded_at=scheduler.now().isoformat(timespec='seconds'))
            self.tg.answer_callback(cb['id'], 'Descartado')

        elif action == 'bk' and post['status'] in ('agendado', 'avisado'):
            self.db.update_post(post['id'], status='voltando')
            self.tg.answer_callback(cb['id'], 'Voltando para Editados…')
            self.submit(('back', post['id']))

        elif action == 'bk':
            self.tg.answer_callback(cb['id'], 'Já está com a LiA ou saiu da Agenda')

        elif action == 'ok' and post['status'] in ('agendado', 'avisado', 'na_lia'):
            self.move_to_postados(post)
            self.tg.answer_callback(cb['id'], 'Movido para Postados')

        elif action == 'la' and post['status'] in ('agendado', 'avisado', 'na_lia') and self.lia:
            self.send_to_lia(post)
            self.tg.answer_callback(cb['id'], 'Enviando à LiA…')

        else:
            self.answer_resolved(cb, post, action)

    STATUS_TEXT = {
        'postado': 'Este vídeo já está em 🚀 Postados', 'descartado': 'Este vídeo já foi descartado',
        'editado': 'Este vídeo está em ✅ Editados (não está na Agenda)', 'enviando': 'Este vídeo está indo para a LiA agora',
        'agendando': 'Este vídeo está sendo agendado', 'voltando': 'Este vídeo está voltando para ✅ Editados',
        'na_lia': 'A LiA está publicando este vídeo',
    }

    def answer_resolved(self, cb: Dict, post: Dict, action: str):
        """
        Botão de um post que já mudou de lugar: diz onde ele está e, se já foi postado/descartado, tira da Agenda a
        mensagem que sobrou (a do botão tocado).
        """
        text = self.STATUS_TEXT.get(post['status'], 'Já resolvido')
        if post['status'] == 'postado' and post.get('posted_at'):
            text += f" (desde {fmt_when(post['posted_at'])})"
        msg = (cb.get('message') or {}).get('message_id')
        if post['status'] in ('postado', 'descartado') and msg and action in ('ok', 'la', 'dc', 'bk'):
            text += ". Tirei esta mensagem da Agenda; as outras dele você pode apagar."
            self.clear_agenda([msg], f"✅ {post['product_name'][:50]}: "
                                     f"{'postado (está em 🚀 Postados)' if post['status'] == 'postado' else 'descartado'}")
        self.tg.answer_callback(cb['id'], text[:200])

    # ---------- Relógio ----------

    def watchdog(self):
        """
        Um trabalho preso há mais de JOB_STUCK_MINUTES (Shopee/IA sem responder) trava a fila inteira: o robô avisa e
        reinicia sozinho (o serviço volta em 5 s e retoma os vídeos que estavam na fila).
        """
        stuck = [(kind, (time.time() - start) / 60) for kind, start in list(self.running.values())
                 if time.time() - start > JOB_STUCK_MINUTES * 60]
        if not stuck:
            return
        what = ', '.join(f"{k} ({m:.0f} min)" for k, m in stuck)
        logger.error(f"Trabalho travado: {what}; reiniciando o robô")
        try:
            self.tg.send_text(RELATORIO or ENVIOS, f"♻️ Um trabalho travou ({html.escape(what)}): reiniciei o robô para "
                                                   "destravar as filas. Vídeos na fila são retomados; print de variação "
                                                   "ou /montar mandados nesse período: mande de novo.")
        finally:
            os._exit(1)

    def queue_text(self) -> str:
        names = {'video': '🎬 vídeos/pack', 'ui': '✅ Editados (capa, legenda, prints)', 'approve': '📅 agendamentos',
                 'lia': '🤖 LiA', 'report': '📊 relatórios', 'ideas': '💡 ideias', 'tidy': '🧹 limpeza'}
        lines = ["⚙️ <b>Filas do robô</b>"]
        for key, q in self.queues.items():
            lines.append(f"• {names.get(key, key)}: {q.qsize()} esperando")
        running = list(self.running.values())
        lines.append("\n<b>Em andamento</b>" if running else "\nNada em andamento agora.")
        for kind, start in running:
            lines.append(f"• {html.escape(kind)} há {(time.time() - start) / 60:.0f} min")
        pack = self.pack_state()
        if pack.get('link'):
            lines.append(f"\n📦 Pack aberto: {len(pack.get('principais', []))} vídeo(s), "
                         f"{len(pack.get('vinhetas', []))} vinheta(s)"
                         + (" · esperando você escolher a loja" if pack.get('escolhendo') else ''))
        return '\n'.join(lines)

    def tick(self):
        self.watchdog()
        self.pack_tick()
        self.flash_tick()
        for album in [a for a, v in self.album_links.items() if time.time() - v['at'] > BATCH_LINK_TTL]:
            del self.album_links[album]
        for p in self.pending:  # cada vídeo sem link é perguntado sozinho; os outros seguem
            if not p['asked'] and time.time() - p['at'] > ASK_AFTER_SECONDS:
                p['asked'] = True
                self.save_pending()
                self.tg.send_text(ENVIOS, "🔗 Falta o link deste vídeo: <b>responda este vídeo</b> com o link do "
                                          "produto.", reply_to=p['msg_id'])

        current = scheduler.now()
        paused_until = self.db.get_meta('pausa_ate')
        if paused_until:
            if paused_until == 'indefinida' or current < datetime.fromisoformat(paused_until):
                return   # postagens pausadas: nada vai para a LiA
            self.db.set_meta('pausa_ate', '')
            self.submit(('replan', AGENDA))
            return
        for post in self.db.scheduled():
            if post['status'] == 'agendado' and datetime.fromisoformat(post['scheduled_at']) <= current:
                if self.lia and self.lia_when == 'agenda':
                    self.send_to_lia(post)
                    continue
                reply_to = post['agenda_msgs'][-1] if post['agenda_msgs'] else None
                msg_id = self.tg.send_text(AGENDA, f"⏰ <b>Hora de postar!</b> {html.escape(post['product_name'])}",
                                           reply_to=reply_to)
                self.db.update_post(post['id'], status='avisado', agenda_msgs=post['agenda_msgs'] + [msg_id])

    # ---------- Pendências ----------

    def pending_items(self) -> List[tuple]:
        """(quando, tópico, o que fazer, nome, mensagem) de tudo que espera uma ação sua."""
        items = []
        for p in self.pending:
            items.append((p['at'], ENVIOS, '🔗 Mandar o link', 'vídeo sem link', p['msg_id']))
        for f in self.db.recent_failures(FAILURES_SHOWN):
            what = '✅ Confirmar variação ou mandar outro link' if f.get('link') else '⚠️ Responder com o link certo'
            items.append((f['at'], ENVIOS, what, 'vídeo que não passou', f['err_msg_id'] or f['msg_id']))
        for post in self.db.with_status('editado'):
            msgs = post['editados_msgs']
            if len(msgs) < 3:
                continue
            if post.get('troca') == 'pendente':
                what, target = '💰 Escolher a loja divulgada', msgs[3] if len(msgs) > 3 else msgs[2]
            elif post.get('variacoes') == 'pendente' and not post.get('sticker_path'):
                what, target = '🖼️ Mandar o print das variações', msgs[3] if len(msgs) > 3 else msgs[2]
            elif not post['cover_approved']:
                what, target = '✅ Aprovar a capa', msgs[2]
            elif not post.get('caption_approved'):
                what, target = '✍️ Aprovar a legenda', msgs[2]
            else:
                what, target = '✅ Aprovar e agendar', msgs[2]
            items.append((datetime.fromisoformat(post['created_at']).timestamp(), EDITADOS, what,
                          post['product_name'], target))
        for post in self.db.with_status('avisado'):
            if post['agenda_msgs']:
                items.append((datetime.fromisoformat(post['scheduled_at']).timestamp(), AGENDA,
                              '🚀 Postar (ou reenviar à LiA) e tocar ✅ Postei', post['product_name'],
                              post['agenda_msgs'][-1]))
        return sorted(items)

    def pending_text(self) -> str:
        items = self.pending_items()
        if not items:
            return "📌 <b>Pendências</b>\n\n✅ Nada esperando por você."
        names = {ENVIOS: '📥 Envios', EDITADOS: '✅ Editados', AGENDA: '⏰ Agenda'}
        lines = [f"📌 <b>Pendências ({len(items)})</b> · toque no item para ir até a mensagem"]
        for thread in (ENVIOS, EDITADOS, AGENDA):
            group = [i for i in items if i[1] == thread]
            if not group:
                continue
            lines.append(f"\n<b>{names[thread]}</b>")
            for when, _, what, name, msg_id in group[:MAX_PENDING_LINES]:
                since = datetime.fromtimestamp(when, scheduler.TZ).strftime('%d/%m %H:%M')
                link = self.tg.message_link(thread, msg_id)
                lines.append(f"• {what}: <a href=\"{link}\">{html.escape(name[:45])}</a> · desde {since}")
            if len(group) > MAX_PENDING_LINES:
                lines.append(f"… e mais {len(group) - MAX_PENDING_LINES}")
        return '\n'.join(lines)

    def agenda_summary_text(self) -> str:
        """
        Resumo da Agenda: primeiro o que precisa de você, depois o que espera a pausa acabar, depois os próximos
        horários por dia (o que vai sair sozinho).
        """
        e = html.escape
        posts = [p for p in self.db.scheduled() if p['scheduled_at']]
        if not posts:
            return "🗓️ <b>Agenda</b>\n\nNenhum vídeo agendado."
        now = scheduler.now()
        pause = self.db.get_meta('pausa_ate')
        paused = bool(pause) and (pause == 'indefinida' or now < datetime.fromisoformat(pause))

        def item(p, icon, show_day=False):
            when = datetime.fromisoformat(p['scheduled_at']).astimezone(scheduler.TZ)
            name = e(p['product_name'][:45])
            if p['agenda_msgs']:
                name = f"<a href=\"{self.tg.message_link(AGENDA, p['agenda_msgs'][-1])}\">{name}</a>"
            stamp = f"{when:%d/%m %H:%M}" if show_day else f"{when:%H:%M}"
            return f"{icon} {stamp} · {name}"

        need = [p for p in posts if p['status'] == 'avisado']
        late = [p for p in posts if p['status'] == 'agendado' and datetime.fromisoformat(p['scheduled_at']) <= now]
        going = [p for p in posts if p['status'] in ('enviando', 'na_lia')]
        upcoming = [p for p in posts if p['status'] == 'agendado' and datetime.fromisoformat(p['scheduled_at']) > now]
        lines = ["🗓️ <b>Agenda</b> (toque no nome para ir até o vídeo)"]
        if paused:
            lines.append("⏸️ <b>Postagens pausadas</b>" + ('' if pause == 'indefinida' else f" até {fmt_when(pause)}")
                         + ": nada vai para a LiA até lá.")
        if need:
            lines.append(f"\n⚠️ <b>Precisa de você ({len(need)})</b>: publique (ou toque 📤 Enviar à LiA) e depois "
                         "✅ Postei; ou ↩️ Voltar p/ Editados / ❌ Descartar")
            lines += [item(p, '⚠️', True) for p in need]
        if late:
            why = ("ganham horário novo quando a pausa acabar" if paused
                   else "vão para a LiA em instantes")
            lines.append(f"\n⏸️ <b>Horário já passou ({len(late)})</b>: {why}")
            lines += [item(p, '⏸️', True) for p in late]
        if going:
            lines.append(f"\n🤖 <b>Com a LiA ({len(going)})</b>")
            lines += [item(p, '🤖', True) for p in going]
        day = None
        if upcoming:
            lines.append(f"\n⏰ <b>Próximos ({len(upcoming)})</b>: saem sozinhos no horário")
        for p in upcoming:
            when = datetime.fromisoformat(p['scheduled_at']).astimezone(scheduler.TZ)
            if when.date() != day:
                day = when.date()
                lines.append(f"<b>{DIAS[when.weekday()]}, {when:%d/%m}</b>")
            lines.append(item(p, '⏰'))
        return '\n'.join(lines)

    def refresh_agenda_summary(self, repost: bool = False):
        """Mensagem fixada na Agenda com o resumo (só edita se mudou; /agenda manda uma nova no fim)."""
        if not AGENDA:
            return
        text = self.agenda_summary_text()
        if text == self.agenda_last and not repost:
            return
        msg_id = int(self.db.get_meta('agenda_resumo_msg', '0'))
        if repost and msg_id:
            self.tg.delete([msg_id])
            msg_id = 0
        if not msg_id or not self.tg.edit_text(msg_id, text):
            msg_id = self.tg.send_text(AGENDA, text)
            self.db.set_meta('agenda_resumo_msg', str(msg_id))
            self.tg.pin(msg_id)
        self.agenda_last = text

    def refresh_pending(self):
        """Mantém uma mensagem fixada em 📌 Pendências com tudo que espera ação (só edita se mudou)."""
        if not PENDENCIAS:
            return
        text = self.pending_text()
        if text == self.pending_last:
            return
        msg_id = int(self.db.get_meta('pendencias_msg', '0'))
        if not msg_id or not self.tg.edit_text(msg_id, text):
            msg_id = self.tg.send_text(PENDENCIAS, text)
            self.db.set_meta('pendencias_msg', str(msg_id))
            self.tg.pin(msg_id)
        self.pending_last = text

    # ---------- Relatório ----------

    @staticmethod
    def _day(iso: Optional[str]) -> Optional[date]:
        return datetime.fromisoformat(iso).astimezone(scheduler.TZ).date() if iso else None

    def report_text(self, day: date) -> str:
        e = html.escape
        posted = [p for p in self.db.with_status('postado') if self._day(p['posted_at'] or p['scheduled_at']) == day]
        posted.sort(key=lambda p: p['posted_at'] or p['scheduled_at'] or '')
        discarded = [p for p in self.db.with_status('descartado') if self._day(p['discarded_at']) == day]
        by_lia = sum(1 for p in posted if p['posted_via'] == 'lia')
        meta = scheduler.POSTS_PER_DAY
        lines = [f"📊 <b>Relatório de {DIAS[day.weekday()]}, {day:%d/%m}</b>", "",
                 f"🚀 Postados: <b>{len(posted)}</b> de {meta} (meta do dia)"]
        if posted:
            lines.append(f"     🤖 pela LiA: {by_lia} · ✋ manual: {len(posted) - by_lia}")
        lines.append(f"❌ Descartados: {len(discarded)}")
        if posted:
            values = [commission_value(p['products'][0]) for p in posted if p['products']]
            best = max(posted, key=lambda p: commission_value(p['products'][0]) if p['products'] else 0)
            lines.append(f"💰 Comissão por venda dos itens divulgados: média {brl(sum(values) / len(values))}, "
                         f"maior {brl(max(values))} ({e(best['product_name'][:30])})")
            trocas = sum(1 for p in posted if p.get('troca') == 'trocado')
            lines.append(f"🔁 Trocados por loja de comissão maior: {trocas}")
            lines += ["", "<b>Postados</b>"]
            for p in posted:
                when = datetime.fromisoformat(p['posted_at'] or p['scheduled_at']).astimezone(scheduler.TZ)
                main = p['products'][0] if p['products'] else {}
                lines.append(f"{when:%H:%M} · {e(p['product_name'][:40])} · {e(main.get('shopName', '')[:20])} "
                             f"({brl(commission_value(main)) if main else '-'})")

        lines += ["", f"💵 Vendas do dia (Shopee): {self.day_sales(day)}"]

        tomorrow = day + timedelta(days=1)
        scheduled = self.db.scheduled()
        lines += ["", "<b>Agora</b>",
                  f"✅ Em Editados: {len(self.db.with_status('editado'))}",
                  f"⏰ Agendados: {len(scheduled)} (para {tomorrow:%d/%m}: "
                  f"{sum(1 for p in scheduled if self._day(p['scheduled_at']) == tomorrow)})",
                  f"📌 Pendências: {len(self.pending_items())}"]

        all_posted = self.db.with_status('postado')
        week = [(day - timedelta(days=i)) for i in range(6, -1, -1)]
        counts = [sum(1 for p in all_posted if self._day(p['posted_at'] or p['scheduled_at']) == d) for d in week]
        lines += ["", "<b>Últimos 7 dias</b>"]
        for d, n in zip(week, counts):
            lines.append(f"<code>{DIAS[d.weekday()]} {d:%d/%m} {'▇' * min(n, 15):<15} {n}</code>")
        lines.append(f"Total: <b>{sum(counts)}</b> · média {sum(counts) / 7:.1f} por dia".replace('.', ','))
        return '\n'.join(lines)

    def shop_by_item(self) -> Dict[str, str]:
        """ID do item divulgado → ID da loja, dos posts do robô (para montar o link quando a conversão não traz)."""
        out = {}
        for p in self.db.with_status('agendado', 'enviando', 'na_lia', 'avisado', 'postado'):
            if p['products'] and p['products'][0].get('shopId'):
                out[str(p['products'][0].get('itemId', ''))] = str(p['products'][0]['shopId'])
        return out

    def job_winners(self, thread: Optional[int], days: int = 7, daily: bool = False):
        """
        🏆 Vencedores do Shopee Vídeo: o produto que mais vendeu pelo vídeo (📌 fixar no perfil) e os que venderam,
        com botão para uma nova versão do vídeo em 🎬 Prompts.
        """
        end = scheduler.now()
        try:
            items = conversions.fetch(self.pipeline.shopee, end - timedelta(days=days), end)
        except Exception as e:
            logger.warning(f"Vencedores: consulta falhou ({e})")
            if not daily:
                self.tg.send_text(thread, f"⚠️ Não consegui consultar as vendas agora ({html.escape(str(e)[:150])}).")
            return
        rows = conversions.winners(items, self.posts_by_sub(), self.posts_by_item())
        shops = self.shop_by_item()
        buttons = []
        for n, g in enumerate(rows[:8], 1):
            shop = g['shop_id'] or shops.get(g['item_id'], '')
            if shop and g['item_id']:
                buttons.append((f"🎬 {n}", f"wv:{shop}.{g['item_id']}"))
        markup = keyboard(*[buttons[i:i + 4] for i in range(0, len(buttons), 4)]) if buttons else None
        self.tg.send_text(thread, conversions.winners_text(rows, days), markup=markup)
        if daily:
            self.db.set_meta('vencedores_dia', end.date().isoformat())

    def job_study(self, thread: Optional[int], days: int = STUDY_DAYS, auto: bool = False):
        """📈 Levantamento do Shopee Vídeo (canal vídeo): o que vendeu, quando, cancelamentos; entra no histórico."""
        end = scheduler.now()
        try:
            items = conversions.fetch(self.pipeline.shopee, end - timedelta(days=days), end)
        except Exception as e:
            logger.warning(f"Levantamento: consulta falhou ({e})")
            if not auto:
                self.tg.send_text(thread, f"⚠️ Não consegui consultar as vendas agora ({html.escape(str(e)[:150])}).")
            return
        videos = conversions.from_videos(items, self.posts_by_sub())
        summary = estudo.summary(videos)
        previous = json.loads(self.db.get_meta('estudo_anterior', 'null') or 'null')
        if auto:
            self.tg.send_text(thread, "🔔 <b>Hora do levantamento do Shopee Vídeo</b> (a cada "
                                      f"{STUDY_DAYS} dias): veja como a conta está e o que ajustar.")
        self.tg.send_text(thread, estudo.report_text(summary, days, previous))
        if auto:   # só o automático entra no histórico (o pedido na hora é consulta)
            self.db.set_meta('estudo_anterior', json.dumps(summary))
            estudo.add(self.db, 'estudo', estudo.history_line(summary, days), end.date().isoformat())
        if auto:
            self.db.set_meta('estudo_dia', end.date().isoformat())

    def manual_videos(self) -> Dict[str, int]:
        """Vídeos postados fora do robô (app da LiA, outra conta), registrados com /postei: {AAAA-MM-DD: n}."""
        try:
            return json.loads(self.db.get_meta('videos_manuais') or '{}')
        except ValueError:
            return {}

    def videos_per_day(self) -> Dict[str, int]:
        """
        Vídeos por dia: os do robô que foram postados ou enviados à LiA (pela data de postagem; sem ela, pelo horário
        agendado) + os registrados com /postei.
        """
        out: Dict[str, int] = {}
        for p in self.db.with_status('postado', 'na_lia', 'avisado'):
            when = p.get('posted_at') or p.get('scheduled_at')
            if not when or (p['status'] != 'postado' and datetime.fromisoformat(when) > scheduler.now()):
                continue
            d = datetime.fromisoformat(when).astimezone(scheduler.TZ).date().isoformat()
            out[d] = out.get(d, 0) + 1
        for d, n in self.manual_videos().items():
            out[d] = out.get(d, 0) + int(n)
        return out

    def on_redo_command(self, thread: Optional[int], command: str = ''):
        """
        /refazer: põe de novo na fila os vídeos das últimas 48 h que falharam por erro inesperado ou conexão.
        /refazer pack: os vídeos do 📦 Pack recusados na conferência com o anúncio, agora sem conferir.
        """
        pack = 'pack' in command.lower()
        redo = [f for f in self.db.recent_failures(48 * 3600) if f.get('link') and f.get('file_id')
                and ((pack and str(f['file_id']).startswith('local:'))
                     or (not pack and re.match(r'(Erro inesperado|Falha de conexão)', f.get('reason') or '')))]
        for f in redo:
            self.db.remove_failure(f['msg_id'])
            self.tg.edit_markup(f['err_msg_id'], keyboard())
            self.enqueue_video(f['msg_id'], f['file_id'], f['link'], f['text'], trust_link=pack)
        self.tg.send_text(thread or ENVIOS, f"🔁 {len(redo)} vídeo(s) que deram erro voltaram para a fila." if redo
                          else ("Nenhum vídeo do pack recusado nas últimas 48 h." if pack else
                                "Nenhum vídeo com erro de conexão/inesperado nas últimas 48 h."))

    # ---------- Retidos por falta de crédito da OpenAI (429, 20/12) ----------

    QUOTA_RE = re.compile(r'429|insufficient_quota|exceeded your current quota|n[ãa]o foi poss[ií]vel conferir', re.I)

    def quota_held(self) -> List[Dict]:
        """Vídeos retidos porque a IA não respondeu (sem crédito), na ordem em que chegaram; sem os que já viraram post."""
        out = []
        queued = {j['msg_id'] for j in self.db.video_jobs()}
        for f in self.db.recent_failures(90 * 86400):
            if not (f.get('link') and f.get('file_id') and self.QUOTA_RE.search(f.get('reason') or '')):
                continue
            if f['msg_id'] in queued or self.db.post_by_source(f['msg_id']):
                continue
            out.append(f)
        return out

    def on_held_command(self, thread: Optional[int]):
        """/retidos: PRÉVIA dos vídeos retidos pelo 429, sem mexer em nada; só o botão de confirmação reprocessa."""
        from ai_client import conferencia_on
        target = thread or ENVIOS
        held = self.quota_held()
        if not held:
            self.tg.send_text(target, "✅ Nenhum vídeo retido por falta de crédito da OpenAI (429).")
            return
        e = html.escape
        days = {}
        for f in held:
            days.setdefault(datetime.fromtimestamp(f['at'], scheduler.TZ).strftime('%d/%m'), []).append(f)
        lines = [f"🗂️ <b>Prévia: {len(held)} vídeo(s) retido(s) pelo erro 429</b> (sem crédito da OpenAI), na ordem de "
                 "chegada. Nada foi mexido ainda.\n"]
        for day, items in days.items():
            lines.append(f"<b>{day}</b> ({len(items)})")
            for f in items[:25]:
                when = datetime.fromtimestamp(f['at'], scheduler.TZ).strftime('%H:%M')
                lines.append(f"• {when} · {e(f['link'][:45])}")
            if len(items) > 25:
                lines.append(f"• … e mais {len(items) - 25}")
        if conferencia_on():
            lines.append("\n⚠️ A conferência por IA está LIGADA (IA_CONFERENCIA=sim): se ainda não houver crédito, eles "
                         "seriam retidos de novo. Desligue no .env antes de reprocessar.")
        lines.append("\nFaça antes o teste com 1 vídeo em 📥 Envios. Com o teste aprovado, toque abaixo: eles entram na "
                     "fila nesta ordem e seguem o caminho normal (✅ Editados). Os que já viraram post ou estão na fila "
                     "não entram de novo.")
        self.tg.send_text(target, '\n'.join(lines)[:4000], markup=keyboard(
            [(f"✅ Reprocessar os {len(held)} na ordem", 'r4:go')], [('Agora não', 'r4:no')]))

    def on_held_button(self, cb: Dict, raw: str):
        if raw != 'go':
            self.tg.answer_callback(cb['id'], 'Ok, nada foi mexido.')
            self.tg.edit_markup(cb['message']['message_id'], keyboard())
            return
        held = self.quota_held()   # de novo agora: o que já foi resolvido nesse meio-tempo sai
        self.tg.edit_markup(cb['message']['message_id'], keyboard())
        self.tg.answer_callback(cb['id'], f'Reprocessando {len(held)}…')
        for f in held:
            self.db.remove_failure(f['msg_id'])
            if f.get('err_msg_id'):
                self.tg.edit_markup(f['err_msg_id'], keyboard())
            self.enqueue_video(f['msg_id'], f['file_id'], f['link'], f['text'])
        self.tg.send_text(cb['message'].get('message_thread_id') or ENVIOS,
                          f"🔁 {len(held)} vídeo(s) retido(s) pelo 429 voltaram para a fila, na ordem de chegada. Cada um "
                          "chega em ✅ Editados como os vídeos novos." if held else "Nada a reprocessar: já estavam resolvidos.")

    # ---------- Contas do Shopee Vídeo (só no robô, no VPS: nunca no repositório, que é público) ----------

    def sv_accounts(self) -> List[Dict]:
        try:
            return json.loads(self.db.get_meta('sv_contas') or '[]')
        except ValueError:
            return []

    def on_accounts_command(self, thread: Optional[int], command: str):
        """
        /contas: a lista. /conta usuario | aparelho | observação (uma por linha, várias de uma vez): guarda/atualiza.
        /removerconta usuario: tira. Nunca senha, código ou token.
        """
        target = thread or RELATORIO or IDEIAS
        e = html.escape
        low = command.lower()
        accounts = self.sv_accounts()
        if low.startswith('/removerconta'):
            user = command.split(maxsplit=1)[1].strip().lstrip('@').lower() if ' ' in command else ''
            left = [a for a in accounts if a['usuario'].lower() != user]
            if not user or len(left) == len(accounts):
                self.tg.send_text(target, "Use /removerconta usuario (ex.: /removerconta benetti_shop_)")
                return
            self.db.set_meta('sv_contas', json.dumps(left, ensure_ascii=False))
            self.tg.send_text(target, f"🗑️ Conta <b>{e(user)}</b> tirada da lista.")
            return
        if low.startswith('/conta') and not low.startswith('/contas'):
            body = command.split(maxsplit=1)[1] if len(command.split(maxsplit=1)) > 1 else ''
            lines = [l.strip() for l in body.splitlines() if l.strip()]
            if not lines or re.search(r'senha|password|c[oó]digo|token', body, re.IGNORECASE):
                self.tg.send_text(target, "Use: <code>/conta usuario | aparelho | observação</code> (uma conta por "
                                          "linha; a observação é opcional). Ex.:\n<code>/conta benetti_shop_ | Celular "
                                          "da Valentina | LiA</code>\n⚠️ Nunca mande senha ou código de verificação.")
                return
            saved = []
            for line in lines:
                parts = [p.strip() for p in line.split('|')]
                user = parts[0].lstrip('@')
                if not user:
                    continue
                old = next((a for a in accounts if a['usuario'].lower() == user.lower()), None)
                item = old or {'usuario': user}
                if len(parts) > 1 and parts[1]:
                    item['aparelho'] = parts[1]
                if len(parts) > 2 and parts[2]:
                    item['obs'] = parts[2]
                item['atualizado'] = scheduler.now().strftime('%d/%m/%Y')
                if not old:
                    accounts.append(item)
                saved.append(user)
            self.db.set_meta('sv_contas', json.dumps(accounts, ensure_ascii=False))
            self.tg.send_text(target, f"✍️ Guardei: {e(', '.join(saved))}. Veja a lista com /contas.")
            return
        if not accounts:
            self.tg.send_text(target, "Nenhuma conta guardada ainda. Use: <code>/conta usuario | aparelho | "
                                      "observação</code> (uma por linha).")
            return
        by_device: Dict[str, List[Dict]] = {}
        for a in sorted(accounts, key=lambda a: a['usuario'].lower()):
            by_device.setdefault(a.get('aparelho') or 'aparelho não informado', []).append(a)
        lines = ["📱 <b>Contas do Shopee Vídeo (LiA)</b>"]
        for device, items in by_device.items():
            lines.append(f"\n<b>{e(device)}</b>")
            for a in items:
                lines.append(f"• <code>{e(a['usuario'])}</code>" + (f" · {e(a['obs'])}" if a.get('obs') else '')
                             + (f" <i>(atualizado {e(a['atualizado'])})</i>" if a.get('atualizado') else ''))
        lines.append("\n<i>Mudar: /conta usuario | aparelho | observação · tirar: /removerconta usuario</i>")
        self.tg.send_text(target, '\n'.join(lines))

    def on_posted_command(self, thread: Optional[int], command: str):
        """/postei N [DD/MM]: registra vídeos postados fora do robô naquele dia (soma). /postei 0 DD/MM zera o dia."""
        parts = command.split()[1:]
        n = next((int(p) for p in parts if p.isdigit()), None)
        day_arg = next((p for p in parts if re.fullmatch(r'\d{1,2}/\d{1,2}', p)), None)
        if n is None or n > 500:
            self.tg.send_text(thread or RELATORIO, "Use assim: <b>/postei 12</b> (12 vídeos hoje) ou "
                                                   "<b>/postei 12 04/11</b> (no dia 04/11). /postei 0 04/11 zera o dia.")
            return
        today = scheduler.now().date()
        day = today
        if day_arg:
            dd, mm = (int(x) for x in day_arg.split('/'))
            try:
                day = today.replace(month=mm, day=dd)
            except ValueError:
                self.tg.send_text(thread or RELATORIO, "Data inválida. Ex.: /postei 12 04/11")
                return
            if day > today:
                day = day.replace(year=day.year - 1)
        manual = self.manual_videos()
        key = day.isoformat()
        manual[key] = 0 if n == 0 else manual.get(key, 0) + n
        if not manual[key]:
            manual.pop(key)
        self.db.set_meta('videos_manuais', json.dumps(manual))
        total = self.videos_per_day().get(key, 0)
        self.tg.send_text(thread or RELATORIO,
                          f"✍️ Registrado: {day:%d/%m} agora tem <b>{total}</b> vídeo(s) no painel "
                          f"({manual.get(key, 0)} postado(s) fora do robô). Errou? /postei 0 {day:%d/%m} zera "
                          f"os registrados à mão desse dia.")

    def job_panel(self, thread: Optional[int], daily: bool = False):
        """📊 Painel da operação no Shopee Vídeo (30 dias + dia a dia), fixado em 📊 Relatório; sai todo dia."""
        end = scheduler.now()
        try:
            items = conversions.fetch(self.pipeline.shopee, end - timedelta(days=30), end)
        except Exception as e:
            logger.warning(f"Painel: consulta falhou ({e})")
            if not daily:
                self.tg.send_text(thread, f"⚠️ Não consegui consultar as vendas agora ({html.escape(str(e)[:150])}).")
            return
        videos = conversions.from_videos(items, self.posts_by_sub())
        posted = self.videos_per_day()
        marks = [h for h in estudo.history(self.db) if h['tipo'] in ('decisao', 'punicao', 'nota')]
        text = estudo.panel_text(videos, posted, end.date(), 30, marks[-1]['texto'] if marks else '')
        msg_id = self.tg.send_text(thread, text)
        if daily:
            self.tg.pin(msg_id)
            self.db.set_meta('painel_dia', end.date().isoformat())

    def daily_panel(self):
        """No horário PAINEL_HORA, o painel do Shopee Vídeo vai sozinho para 📊 Relatório (uma vez por dia)."""
        current = scheduler.now()
        hour, minute = (int(x) for x in PANEL_TIME.split(':'))
        today = current.date().isoformat()
        if (current.hour, current.minute) < (hour, minute) or self.db.get_meta('painel_dia') == today:
            return
        tried = float(self.db.get_meta('painel_tentativa', '0') or 0)
        if time.time() - tried < 30 * 60:
            return
        self.db.set_meta('painel_tentativa', str(time.time()))
        self.submit(('panel', RELATORIO or POSTADOS, True))

    def periodic_study(self):
        """A cada STUDY_DAYS dias, às 8h, o levantamento vai sozinho para 📊 Relatório e entra no histórico."""
        current = scheduler.now()
        if current.hour < 8:
            return
        last = self.db.get_meta('estudo_dia')
        if not last:   # o 1º levantamento automático conta a partir de hoje (o estudo de 05/11 já está no histórico)
            self.db.set_meta('estudo_dia', current.date().isoformat())
            return
        if (current.date() - date.fromisoformat(last)).days < STUDY_DAYS:
            return
        tried = float(self.db.get_meta('estudo_tentativa', '0') or 0)
        if time.time() - tried < 60 * 60:
            return
        self.db.set_meta('estudo_tentativa', str(time.time()))
        self.submit(('study', RELATORIO or POSTADOS, STUDY_DAYS, True))

    def daily_winners(self):
        """No horário VENCEDORES_HORA, o relatório de vencedores vai sozinho para 📊 Relatório (uma vez por dia)."""
        current = scheduler.now()
        hour, minute = (int(x) for x in WINNERS_TIME.split(':'))
        today = current.date().isoformat()
        if (current.hour, current.minute) < (hour, minute) or self.db.get_meta('vencedores_dia') == today:
            return
        last = float(self.db.get_meta('vencedores_tentativa', '0') or 0)
        if time.time() - last < 30 * 60:
            return
        self.db.set_meta('vencedores_tentativa', str(time.time()))
        self.submit(('winners', RELATORIO or POSTADOS, 7, True))

    def on_new_version(self, cb: Dict, raw: str):
        """🎬 do relatório de vencedores: 4 narrações novas para outra versão do vídeo desse produto."""
        shop, _, item = raw.partition('.')
        if not (shop.isdigit() and item.isdigit()):
            self.tg.answer_callback(cb['id'], 'Produto não encontrado')
            return
        if not PROMPTS:
            self.tg.answer_callback(cb['id'], 'Falta o tópico 🎬 Prompts')
            return
        self.tg.answer_callback(cb['id'], 'Montando a nova versão em 🎬 Prompts…')
        notes = ("NOVA VERSÃO de um vídeo que já está vendendo: mesmo produto, idêntico ao anúncio, mas com OUTRO "
                 "gancho nos 3 primeiros segundos, outra cena de uso e outra narração (não repita o vídeo anterior).")
        self.submit(('narrations', f"https://shopee.com.br/product/{shop}/{item}", notes, None))

    def posts_by_item(self) -> Dict[str, str]:
        """ID do item divulgado (1º link) → nome do post, dos vídeos que já foram para a Shopee ou estão indo."""
        out = {}
        for p in self.db.with_status('agendado', 'enviando', 'na_lia', 'avisado', 'postado'):
            if p['products']:
                out[str(p['products'][0].get('itemId', ''))] = p['product_name']
        return out

    def posts_by_sub(self) -> Dict[str, str]:
        return {p['sub_id']: p['product_name'] for p in
                self.db.with_status('editado', 'agendando', 'agendado', 'enviando', 'avisado', 'postado', 'descartado')
                if p['sub_id']}

    def day_sales(self, day: date) -> str:
        start = datetime.combine(day, datetime.min.time(), scheduler.TZ)
        try:
            items = conversions.fetch(self.pipeline.shopee, start, min(start + timedelta(days=1), scheduler.now()))
        except Exception as e:
            logger.warning(f"Relatório de conversões falhou: {e}")
            return f"não consegui consultar ({html.escape(str(e)[:120])})"
        videos = conversions.from_videos(items, self.posts_by_sub())
        return conversions.summary_line(videos) + " (Shopee Vídeo)"

    def job_sales(self, thread: Optional[int], days: int, everything: bool = False):
        end = scheduler.now()
        start = datetime.combine((end - timedelta(days=days - 1)).date(), datetime.min.time(), scheduler.TZ)
        try:
            items = conversions.fetch(self.pipeline.shopee, start, end)
        except Exception as e:
            logger.warning(f"Relatório de conversões falhou: {e}")
            self.tg.send_text(thread, f"⚠️ Não consegui consultar as vendas na Shopee: {html.escape(str(e)[:300])}")
            return
        title = 'Vendas de hoje' if days == 1 else f"Vendas dos últimos {days} dias ({start:%d/%m} a {end:%d/%m})"
        self.tg.send_text(thread, conversions.report(items, self.posts_by_sub(), title, only_videos=not everything,
                                                     posts_by_item=self.posts_by_item())[:4000])

    def on_sales_command(self, thread: Optional[int], command: str):
        """
        /vendas (últimos 7 dias), /vendas hoje ou /vendas 30: só as vendas do Shopee Vídeo (vídeos do robô e do app
        da LiA). Com "todas" (/vendas todas, /vendas 30 todas), também as de outros links.
        """
        args = [a.lower() for a in command.split()[1:]]
        everything = 'todas' in args
        args = [a for a in args if a != 'todas']
        arg = args[0] if args else '7'
        days = 1 if arg == 'hoje' else int(arg) if arg.isdigit() else 0
        if not 1 <= days <= 90:
            self.tg.send_text(thread, "Use /vendas, /vendas hoje ou /vendas 30 (até 90 dias); com \"todas\" no fim, "
                                      "também as vendas de fora do Shopee Vídeo.")
            return
        self.tg.send_text(thread or RELATORIO, "💵 Consultando as vendas na Shopee… (leva até 1 minuto)")
        self.submit(('sales', thread or RELATORIO, days, everything))

    def on_report_command(self, thread: Optional[int], command: str):
        """/relatorio (hoje) ou /relatorio 10/10 (outro dia), respondido no tópico em que foi pedido."""
        day = scheduler.now().date()
        arg = command.split()[1] if len(command.split()) > 1 else ''
        try:
            if arg:
                d, m = (int(x) for x in arg.split('/')[:2])
                day = date(day.year, m, d)
        except ValueError:
            self.tg.send_text(thread, "Use /relatorio ou /relatorio 10/10.")
            return
        self.submit(('report', thread or RELATORIO, day))

    # ---------- Prompts de vídeo ----------

    def on_prompts(self, msg: Dict):
        """
        Link de produto (+ observação) = 4 opções de narração para escolher; depois da escolha vem o prompt.
        Resposta às opções = outras 4 com o ajuste ("minha: …" = usar a narração dela); resposta a um prompt =
        ajuste dele. Prints do anúncio e das avaliações (fotos, em álbum ou soltas, até 5 min antes do link ou com
        o link na legenda) entram como fatos reais.
        """
        text = (msg.get('text') or msg.get('caption') or '').strip()
        if msg.get('photo'):
            self.prompt_prints = [p for p in self.prompt_prints if time.time() - p[0] < 300]
            self.prompt_prints.append((time.time(), msg.get('media_group_id'), msg['photo'][-1]['file_id']))
            if not extract_shopee_links(text):
                if not msg.get('media_group_id'):
                    self.tg.react(msg['message_id'], '👌')
                return
        replied = (msg.get('reply_to_message') or {}).get('message_id')
        previous = json.loads(self.db.get_meta(f"prompt:{replied}", 'null')) if replied else None
        options = json.loads(self.db.get_meta(f"narr:{replied}", 'null')) if replied else None
        links = extract_shopee_links(text)
        model = video_model(text.replace(links[0], '') if links else text)
        if model and not links:   # 🧩 JSON do vídeo que vendeu (Gemini): vira o modelo de cenas/câmera/ritmo
            self.tg.react(msg['message_id'], '👌')
            if options:   # respondendo as 4 opções: refaz no estilo do modelo
                self.submit(('narrations', options['link'], model_note(model), msg['message_id'], None, None,
                             {**options, 'notes': model_note(model),
                              'pedido': 'refaça as 4 narrações no estilo do vídeo modelo (JSON)'}))
            elif previous:   # respondendo um prompt: ajusta no estilo do modelo
                self.submit(('prompt', previous['link'], model_note(model),
                             {**previous, 'pedido': 'refaça seguindo a estrutura do vídeo modelo (JSON)'},
                             msg['message_id']))
            else:
                self.prompt_model = (time.time(), model)
                self.tg.send_text(PROMPTS, "🧩 <b>Modelo de vídeo guardado</b> (JSON do Gemini). Agora mande o link do "
                                           f"produto em até {MODEL_MINUTES} min: as narrações e o prompt seguem a mesma "
                                           "estrutura (cenas, câmera, ritmo, gancho), com o produto novo idêntico ao "
                                           "anúncio.", reply_to=msg['message_id'])
            return
        doc = msg.get('document') or {}
        if (doc.get('file_name') or '').lower().endswith(('.json', '.csv')):
            # avaliações baixadas pela extensão "Shopee Reviews Grabber" (JSON ou CSV)
            if options and not links:   # respondendo as opções: refaz as 4 com as avaliações do arquivo
                self.tg.react(msg['message_id'], '✍')
                self.submit(('narrations', options['link'], options.get('notes', ''), msg['message_id'], None, None,
                             {**options, 'pedido': text or 'refaça usando as avaliações do arquivo'},
                             [doc['file_id']]))
                return
            self.prompt_review_files = [f for f in self.prompt_review_files if time.time() - f[0] < 300]
            self.prompt_review_files.append((time.time(), doc['file_id']))
            if not links:
                self.tg.react(msg['message_id'], '👌')
                return
        if links:
            notes = text.replace(links[0], '').strip()
            if model:   # JSON do vídeo modelo junto com o link
                notes = model_note(model)
            elif self.prompt_model and time.time() - self.prompt_model[0] < MODEL_MINUTES * 60:
                notes = (notes + '\n' + model_note(self.prompt_model[1])).strip()
                self.prompt_model = None
            self.tg.react(msg['message_id'], '👀')
            prints, self.prompt_prints = [p[2] for p in self.prompt_prints], []
            files, self.prompt_review_files = [f[1] for f in self.prompt_review_files], []
            # o resto do álbum pode chegar logo depois da foto com o link: espera uns segundos
            self.submit(('narrations', links[0], notes, msg['message_id'], prints, msg.get('media_group_id'), None,
                         files))
        elif options and text:
            own = re.match(r'\s*minha\s*:\s*(.+)', text, re.IGNORECASE | re.DOTALL)
            self.tg.react(msg['message_id'], '✍')
            if own:
                self.submit(('prompt_narr', replied, own.group(1).strip(), msg['message_id']))
            else:
                self.submit(('narrations', options['link'], options.get('notes', ''), msg['message_id'], None, None,
                             {**options, 'pedido': text}))
        elif previous and text:
            self.tg.react(msg['message_id'], '✍')
            self.submit(('prompt', previous['link'], previous.get('notes', ''), {**previous, 'pedido': text},
                         msg['message_id']))
        elif text:
            self.tg.send_text(PROMPTS, "Mande o <b>link do produto</b> (pode escrever uma observação junto e mandar "
                                       "prints do anúncio e das avaliações antes), ou responda uma mensagem minha "
                                       "para ajustar.", reply_to=msg['message_id'])

    def _download_prints(self, prints: Optional[List[str]]) -> List[str]:
        paths = []
        for file_id in (prints or [])[:6]:
            try:
                paths.append(str(self.tg.download(file_id, BASE / 'downloads' / 'prints')))
            except Exception as e:
                logger.warning(f"Print do anúncio não baixou: {e}")
        return paths

    def _album_prints(self, prints: Optional[List[str]], album: Optional[str]) -> List[str]:
        if album:   # fotos do mesmo álbum que chegaram depois da que tinha o link
            time.sleep(4)
            prints = (prints or []) + [p[2] for p in self.prompt_prints if p[1] == album]
            self.prompt_prints = [p for p in self.prompt_prints if p[1] != album]
        return prints or []

    @staticmethod
    def _narration_markup(msg_id: int, chosen: int = 0, count: int = 4) -> str:
        return keyboard([(f"{'✅ ' if i == chosen else ''}{i}", f"nv:{msg_id}.{i}") for i in range(1, count + 1)],
                        [('🔄 Outras 4', f"nv:{msg_id}.0")])

    def _read_review_files(self, file_ids: Optional[List[str]], reply_to: Optional[int]) -> List[str]:
        found = []
        for file_id in file_ids or []:
            try:
                found += reviews.parse_file(str(self.tg.download(file_id, BASE / 'downloads' / 'avaliacoes')))
            except Exception as e:
                logger.warning(f"Arquivo de avaliações não leu: {e}")
        if file_ids and not found:
            self.tg.send_text(PROMPTS, "⚠️ Não achei avaliações com texto nesse arquivo (use o JSON ou CSV que a "
                                       "extensão baixa). Sigo sem elas.", reply_to=reply_to)
        return found[:30]

    def job_narrations(self, link: str, notes: str, reply_to: Optional[int], prints: Optional[List[str]] = None,
                       album: Optional[str] = None, previous: Optional[Dict] = None,
                       review_files: Optional[List[str]] = None):
        """
        4 opções de narração para a Juliane escolher. Avaliações: do arquivo da extensão, se ela mandou; senão,
        a leitura anônima na Shopee. Os prints, quando vierem, são lidos como fatos reais.
        """
        reviews_read, source = None, None
        if previous:
            paths, product, comments = previous.get('prints') or [], previous['product'], previous.get('reviews') or []
        else:
            paths = self._download_prints(self._album_prints(prints, album))
            found = self.pipeline.shopee.find_candidates(link)
            if not found:
                self.tg.send_text(PROMPTS, "⚠️ Não achei o produto desse link. Mande o link do anúncio.",
                                  reply_to=reply_to)
                return
            product = found[0]
        # o robô nunca acessa a Shopee: as avaliações vêm do arquivo que ela mandou ou da extensão do Chrome dela
        file_comments = self._read_review_files(review_files, reply_to)
        from_extension = reviews.stored(self.db, product.get('itemId'))
        if file_comments:
            comments, source = file_comments, 'arquivo'
        elif len(from_extension) >= len((previous or {}).get('reviews') or []) and (from_extension or not previous):
            comments, source = from_extension, 'extensao'
        else:
            comments, source = previous['reviews'], previous.get('fonte', 'extensao')
        reviews_read = len(comments)
        try:
            data = prompts.narrations(product, notes, paths, (previous or {}).get('pedido', ''),
                                      (previous or {}).get('opcoes'), comments)
        except Exception as e:
            logger.exception("Narrações falharam")
            self.tg.send_text(PROMPTS, f"⚠️ Não consegui criar as narrações: {html.escape(str(e)[:200])}",
                              reply_to=reply_to)
            return
        msg_id = self.tg.send_text(PROMPTS, prompts.render_narrations(product, data, link, reviews_read, source),
                                   reply_to=reply_to)
        self.tg.edit_markup(msg_id, self._narration_markup(msg_id, count=len(data['opcoes'])))
        self.db.set_meta(f"narr:{msg_id}", json.dumps({
            'link': link, 'notes': notes, 'product': product, 'prints': paths, 'opcoes': data['opcoes'],
            'beneficios': data.get('beneficios') or [], 'reviews': comments, 'fonte': source}, default=str))

    def job_extension(self, thread: Optional[int]):
        """/extensao: manda o .zip da extensão já configurado com o endereço do VPS e a chave."""
        key = os.getenv('AVALIACOES_CHAVE')
        if not key:
            self.tg.send_text(thread, "⚠️ Falta a chave das avaliações no VPS: rode o comando de atualização de novo.")
            return
        url = os.getenv('AVALIACOES_URL')
        if not url:
            try:   # IP público do VPS (só para montar o endereço; não toca na Shopee)
                ip = requests.get('https://api.ipify.org', timeout=15).text.strip()
            except requests.RequestException as e:
                self.tg.send_text(thread, f"⚠️ Não descobri o IP do VPS ({e.__class__.__name__}). Coloque "
                                          "AVALIACOES_URL=http://SEU_IP:8787/avaliacoes no .env.")
                return
            url = f"http://{ip}:{reviews.PORT}/avaliacoes"
        self.tg.send_document(thread, 'afilidash-avaliacoes.zip', reviews.extension_zip(url, key), (
            "🧩 <b>Extensão AfiliDash Avaliações</b>\n"
            "1. Baixe e descompacte este .zip no computador.\n"
            "2. No Chrome: <code>chrome://extensions</code> → ligue o <b>Modo do desenvolvedor</b> → "
            "<b>Carregar sem compactação</b> → escolha a pasta <b>afilidash-avaliacoes</b>.\n"
            "3. Pronto: ao abrir um produto na Shopee e rolar até as avaliações, ela manda para o robô o que a "
            "página já mostrou (o número verde no ícone = avaliações guardadas; ! vermelho = não chegou).\n\n"
            "Ela não faz pedidos à Shopee. O arquivo tem a chave do robô: não compartilhe."))

    def on_narration_button(self, cb: Dict, raw: str):
        msg_id, _, n = raw.partition('.')
        state = json.loads(self.db.get_meta(f"narr:{msg_id}", 'null')) if msg_id.isdigit() else None
        if not state or not n.isdigit():
            self.tg.answer_callback(cb['id'], 'Essas opções expiraram: mande o link de novo')
            return
        n = int(n)
        if n == 0:
            self.tg.answer_callback(cb['id'], 'Criando outras 4 opções…')
            self.submit(('narrations', state['link'], state.get('notes', ''), int(msg_id), None, None, state))
            return
        if n > len(state['opcoes']):
            self.tg.answer_callback(cb['id'], 'Opção não encontrada')
            return
        self.tg.answer_callback(cb['id'], f'Montando o prompt com a narração {n}…')
        self.tg.edit_markup(int(msg_id), self._narration_markup(int(msg_id), n, len(state['opcoes'])))
        self.submit(('prompt_narr', int(msg_id), state['opcoes'][n - 1], int(msg_id)))

    def job_prompt_narration(self, narr_msg: int, narration: str, reply_to: Optional[int]):
        """Prompt completo com a narração escolhida (ou escrita por ela com "minha:")."""
        state = json.loads(self.db.get_meta(f"narr:{narr_msg}", 'null'))
        if not state:
            self.tg.send_text(PROMPTS, "⚠️ Essas opções expiraram: mande o link de novo.", reply_to=reply_to)
            return
        prints = [p for p in state.get('prints') or [] if Path(p).exists()]
        try:
            data = prompts.build_with_narration(state['product'], narration, state.get('notes', ''), prints,
                                                state.get('beneficios'))
        except Exception as e:
            logger.exception("Prompt falhou")
            self.tg.send_text(PROMPTS, f"⚠️ Não consegui criar o prompt: {html.escape(str(e)[:200])}",
                              reply_to=reply_to)
            return
        self._send_prompt(state['product'], data, state['link'], state.get('notes', ''), reply_to)

    def _send_prompt(self, product: Dict, data: Dict, link: str, notes: str, reply_to: Optional[int]):
        info_id = self.tg.send_text(PROMPTS, prompts.render(product, data, link), reply_to=reply_to)
        prompt_id = self.tg.send_text(PROMPTS, prompts.prompt_only(data))   # sozinho: copiar = só o prompt
        state = json.dumps({'link': link, 'notes': notes, 'prompt': data['prompt']})
        for msg_id in (info_id, prompt_id):   # responder qualquer uma das duas ajusta o prompt
            self.db.set_meta(f"prompt:{msg_id}", state)

    def job_prompt(self, link: str, notes: str, previous: Optional[Dict], reply_to: Optional[int],
                   prints: Optional[List[str]] = None, album: Optional[str] = None):
        paths = self._download_prints(self._album_prints(prints, album))
        found = self.pipeline.shopee.find_candidates(link)
        if not found:
            self.tg.send_text(PROMPTS, "⚠️ Não achei o produto desse link. Mande o link do anúncio.", reply_to=reply_to)
            return
        product = found[0]
        try:
            data = prompts.build(product, notes, previous, (previous or {}).get('pedido', ''), paths)
        except Exception as e:
            logger.exception("Prompt falhou")
            self.tg.send_text(PROMPTS, f"⚠️ Não consegui criar o prompt: {html.escape(str(e)[:200])}", reply_to=reply_to)
            return
        self._send_prompt(product, data, link, notes, reply_to)

    def job_ideas(self, thread: Optional[int], daily: bool = False, only: Optional[str] = None):
        """A lista de ideias; `daily`: a do dia (só marca o dia como feito quando a lista sai; senão tenta de novo)."""
        today = scheduler.now().date().isoformat()
        try:
            self._ideas(thread, only, daily)
        except Exception as e:
            logger.exception("Ideias falharam")
            tries = json.loads(self.db.get_meta('ideias_tentativas', '{}'))
            again = daily and tries.get(today, 0) < IDEAS_TRIES
            self.tg.send_text(thread, f"⚠️ Não consegui montar as ideias agora ({html.escape(str(e)[:150])})."
                              + (f" Tento de novo em {IDEAS_RETRY_MINUTES} min." if again else
                                 " Mande /sugestoes para tentar de novo."))
            return
        if daily:
            self.db.set_meta('ideias_ok_dia', today)

    def _ideas(self, thread: Optional[int], only=None, daily: bool = False):
        """
        A lista do dia (ideas.FOCUS): 🔥 mais buscados + beleza/cabelo + Natal + moda/pet (teste) + 🌱 oportunidades.
        `only`: só uma parte. Nada já postado/agendado nem sugerido nos últimos ideas.REPEAT_DAYS dias.
        """
        today = scheduler.now().date()
        self.trend.cache.clear()
        shopee = sales_trend.RecordingClient(self.pipeline.shopee, self.trend)   # toda busca alimenta o histórico
        active = self.db.with_status('editado', 'agendando', 'agendado', 'enviando', 'na_lia', 'avisado', 'postado')
        used = {p['product_key'] for p in active}
        used_types = {ideas.similar_key(p['product_name']) for p in active}
        for p in active:
            used |= {f"{x['shopId']}:{x['itemId']}" for x in p['products'] or []}
        cutoff = (today - timedelta(days=ideas.REPEAT_DAYS)).isoformat()
        suggested = {k: d for k, d in json.loads(self.db.get_meta('ideias_sugeridas', '{}')).items() if d > cutoff}
        types = {k: d for k, d in json.loads(self.db.get_meta('ideias_tipos', '{}')).items() if d > cutoff}

        def skip_key(p: Dict) -> bool:
            key = f"{p['shopId']}:{p['itemId']}"
            return key in used or key in suggested

        def skip_type(p: Dict) -> bool:
            kind = ideas.similar_key(p.get('productName', ''))
            return kind in types or kind in used_types

        sections, hot_missing, hot_day = [], 0, None
        only = {only} if isinstance(only, str) else set(only or []) or None   # uma ou várias seções

        def want(key: str) -> bool:
            return only is None or key in only

        if want('alta'):
            hot = []
            try:
                terms, hot_day = ideas.trending_terms(today)
                if terms:
                    hot, hot_missing = ideas.trending(shopee, terms, lambda p: skip_key(p) or skip_type(p))
            except Exception as e:
                logger.warning(f"Buscas em alta falharam: {e}")
            sections.append(('alta', '🔥 Mais buscados', hot))
        if want('agora') and sales_trend.DATAFEED_URL:   # 📈 o que mais vendeu nos últimos dias
            taken = {f"{p['shopId']}:{p['itemId']}" for _, _, items in sections for p in items}
            try:
                now_selling = ideas.rising_now(shopee, lambda p: skip_key(p) or f"{p['shopId']}:{p['itemId']}" in taken,
                                               skip_type, ideas.RISING_COUNT or (5 if only else 0))
            except Exception as e:
                logger.warning(f"Vendendo agora falhou: {e}")
                now_selling = []
            if now_selling or (only and 'agora' in only):
                sections.append(('agora', '📈 Em alta (datafeed: o que mais cresceu nos últimos dias)', now_selling))
        taken = {f"{p['shopId']}:{p['itemId']}" for _, _, items in sections for p in items}
        if only is None or only - {'alta', 'oportunidades', 'agora'}:
            sections += ideas.focus(shopee, today, lambda p: skip_key(p) or
                                    f"{p['shopId']}:{p['itemId']}" in taken, skip_type, only)
        if want('oportunidades'):   # 🌱 teste: sinais de pouca concorrência
            taken = {f"{p['shopId']}:{p['itemId']}" for _, _, items in sections for p in items}
            try:
                opp = ideas.opportunities(shopee, today,
                                          lambda p: skip_key(p) or f"{p['shopId']}:{p['itemId']}" in taken, skip_type)
            except Exception as e:
                logger.warning(f"Oportunidades falharam: {e}")
                opp = []
            sections.append(('oportunidades', '🌱 Oportunidades (teste: poucas vendas ainda / comissão extra)', opp))
        found = [p for _, _, items in sections for p in items]
        if not found:
            raise RuntimeError("nenhum produto passou nas regras (a Shopee respondeu?)")
        heading = ('📅 Lista do dia' if daily else '🔎 Seu pedido: ' + ' + '.join(t.split(' (')[0] for _, t, _ in sections)
                   if only else '🔎 Seu pedido: lista toda')
        for message in ideas.render_sections(sections, today, hot_missing, hot_day, ideas.TRENDING_MAX, heading):
            self.tg.send_text(thread, message)
        for p in found:
            suggested[f"{p['shopId']}:{p['itemId']}"] = today.isoformat()
            types[ideas.similar_key(p['productName'])] = today.isoformat()
        self.db.set_meta('ideias_sugeridas', json.dumps(suggested))
        self.db.set_meta('ideias_tipos', json.dumps(types))
        try:   # os links da LiA não podem derrubar a lista, que já saiu
            self.send_idea_links(thread, ideas.section_rows(sections), today)
        except Exception as e:
            logger.exception("Links das ideias falharam")
            self.tg.send_text(thread, f"⚠️ A lista saiu, mas os links para a LiA falharam ({html.escape(str(e)[:120])}). "
                                      "Mande /linksideias para tentar de novo.")

    # ---------- ⚡ Oferta Relâmpago (extensão do Chrome ou prints; o robô nunca abre a Shopee) ----------

    def flash_tick(self):
        """Produtos da Oferta Relâmpago chegaram pela extensão: espera 1 min sem novidade e monta a lista."""
        if self.flash_prints and time.time() - self.flash_prints[-1]['at'] > 15:   # prints: junta e monta uma lista
            prints, self.flash_prints = self.flash_prints, []
            self.submit(('flash', prints[0]['thread'], [], 'prints', [p['file_id'] for p in prints]))
        if self.db.get_meta('relampago_fila', '[]') not in ('', '[]'):   # fila da versão antiga (antes de 08/12)
            items = json.loads(self.db.get_meta('relampago_fila') or '[]')
            self.db.set_meta('relampago_fila', '[]')
            self.submit(('flash', IDEIAS, items, 'extensão'))
        got = float(self.db.get_meta('paginas_recebido', '0') or 0)
        if got and time.time() - got > PAGE_WAIT_SECONDS and self.db.get_meta('paginas_fila', '{}') not in ('', '{}'):
            queue = json.loads(self.db.get_meta('paginas_fila') or '{}')   # uma lista por página visitada
            self.db.set_meta('paginas_fila', '{}')
            self.db.set_meta('paginas_recebido', '0')
            for page, items in queue.items():
                self.submit(('flash', IDEIAS, items, 'extensão', None, page))

    def on_flash_print(self, msg: Dict, thread: Optional[int]):
        """Prints da tela de Oferta Relâmpago com a legenda /relampago (um álbum vale como um pedido só)."""
        file_id = msg['photo'][-1]['file_id'] if msg.get('photo') else msg['document']['file_id']
        if msg.get('media_group_id'):
            self.flash_albums.add(msg['media_group_id'])   # as outras fotos do álbum vêm sem legenda
        self.tg.react(msg['message_id'], '👌')
        self.flash_prints.append({'file_id': file_id, 'thread': thread or IDEIAS, 'at': time.time()})

    FLASH_SCHEMA = {'type': 'object', 'properties': {'produtos': {'type': 'array', 'items': {
        'type': 'object', 'properties': {'nome': {'type': 'string'}, 'horario': {'type': 'string'}},
        'required': ['nome', 'horario'], 'additionalProperties': False}}},
        'required': ['produtos'], 'additionalProperties': False}

    def flash_from_print(self, file_id: str) -> List[Dict]:
        """Lê os nomes dos produtos no print (IA) e acha cada um na API de afiliados."""
        from ai_client import ask_json
        from product_matcher import _image_block, _jpeg_b64
        from PIL import Image
        path = self.tg.download(file_id, BASE / 'downloads' / 'relampago')
        prompt = ("Este é um print da tela de Oferta Relâmpago da Shopee. Liste cada produto que aparece, com o NOME "
                  "como está escrito (completo, sem inventar) e o horário da oferta se aparecer (ex.: '14:00 - 16:00'; "
                  "vazio se não aparecer). Ignore banners e propagandas.")
        data = ask_json([_image_block(_jpeg_b64(Image.open(path), 1280)), {'type': 'text', 'text': prompt}],
                        self.FLASH_SCHEMA, name='relampago')
        out = []
        for p in data.get('produtos', [])[:30]:
            name = (p.get('nome') or '').strip()
            if len(name) < 8:
                continue
            try:
                found = self.pipeline.shopee.search(name, limit=10)
            except Exception as e:
                logger.warning(f"Relâmpago: busca '{name[:40]}' falhou ({e})")
                continue
            words = set(ideas._plain(name))
            best = max(found, key=lambda n: len(words & set(ideas._plain(n.get('productName', '')))), default=None)
            if best and len(words & set(ideas._plain(best.get('productName', '')))) >= max(3, len(words) // 2):
                out.append({**best, 'horario': p.get('horario', '')})
        return out

    def job_flash(self, thread: Optional[int], items: List[Dict], source: str, file_ids=None,
                  page: str = 'Oferta Relâmpago'):
        """
        Confere pela API os produtos de uma página (Oferta Relâmpago, Ofertas Exclusivas, busca...) e manda a lista em
        💡 Ideias com o nome da página, com os links da LiA. Os já mandados hoje (de qualquer página) não voltam.
        """
        flash = page == 'Oferta Relâmpago'
        icon = '⚡' if flash else '🛍️'
        target = thread or IDEIAS
        products = []
        today = scheduler.now().date()
        saved = json.loads(self.db.get_meta('relampago_enviados', '{}') or '{}')
        sent_today = set(saved.get('keys', [])) if saved.get('dia') == today.isoformat() else set()
        repeated = 0
        try:
            if file_ids:
                seen = set()
                for fid in ([file_ids] if isinstance(file_ids, str) else file_ids):
                    for p in self.flash_from_print(fid):
                        if f"{p['shopId']}:{p['itemId']}" in sent_today:
                            repeated += 1
                        elif f"{p['shopId']}:{p['itemId']}" not in seen:
                            seen.add(f"{p['shopId']}:{p['itemId']}")
                            products.append(p)
            else:
                seen = set(sent_today)   # já mandados hoje: nem consulta de novo
                todo = []
                for it in items:
                    key = f"{it['shopId']}:{it['itemId']}"
                    if key in seen:
                        repeated += key in sent_today
                        continue
                    seen.add(key)
                    todo.append(it)
                if len(todo) > 15:   # avisa logo: a conferência de muitos produtos leva alguns minutos
                    self.tg.send_text(target, f"{icon} Recebi {len(todo)} produto(s) de <b>{html.escape(page)}</b>. "
                                              "Conferindo comissão e nota… (cerca de 1 min a cada 100)")

                def lookup(it):
                    for attempt in range(3):
                        try:
                            return it, self.pipeline.shopee.product_by_ids(it['shopId'], it['itemId'])
                        except ShopeeUnavailable as e:   # limite de chamadas: espera um pouco e tenta de novo
                            time.sleep(3 * (attempt + 1))
                            err = e
                        except Exception as e:
                            err = e
                            break
                    logger.warning(f"Página {page}: produto {it['shopId']}:{it['itemId']} falhou ({err})")
                    return it, None

                # várias consultas ao mesmo tempo (antes era uma por vez: 200 produtos levavam vários minutos)
                with ThreadPoolExecutor(max_workers=PAGE_WORKERS) as pool:
                    for it, p in pool.map(lookup, todo):
                        if p:
                            fim = int(it.get('fim') or 0)
                            products.append({**p, 'horario': datetime.fromtimestamp(fim, scheduler.TZ).strftime(
                                'até %H:%M') if fim > 1e9 else ''})
        except Exception as e:
            logger.exception("Oferta Relâmpago falhou")
            self.tg.send_text(target, f"⚠️ Não consegui montar a lista de {html.escape(page)} ({html.escape(str(e)[:150])}).")
            return
        ok = [p for p in products if float(p.get('ratingStar') or 0) >= ideas.MIN_RATING
              and commission_value(p) >= ideas.IDEAS_MIN_COMMISSION
              and not ideas.BLOCKED.search(p.get('productName', ''))
              and not ideas.FORBIDDEN.search(p.get('productName', ''))]
        ok.sort(key=lambda p: commission_value(p) * (1 + (ideas.month_sales(p) or 0) / 1000), reverse=True)
        # sem limite de quantidade (antes: 20 por lista); os já mandados hoje não voltam
        for p in ok:
            p['tema'] = page + (f" · {p['horario']}" if p.get('horario') else '')
        rep = f" ({repeated} já tinham saído hoje e não repeti)" if repeated else ''
        if not ok:
            self.tg.send_text(target, f"{icon} Recebi {len(products)} produto(s) novo(s) de {html.escape(page)} ({source}){rep}, mas "
                                      f"nenhum passou nas regras (comissão ≥ {ideas._brl(ideas.IDEAS_MIN_COMMISSION)}, nota ≥ {ideas.MIN_RATING}, "
                                      "sem suplementos)." if products else
                              f"{icon} Os {repeated} produto(s) de {html.escape(page)} ({source}) que chegaram já tinham saído "
                              "hoje: não repeti.")
            return
        sent_today |= {f"{p['shopId']}:{p['itemId']}" for p in ok}
        self.db.set_meta('relampago_enviados', json.dumps({'dia': today.isoformat(), 'keys': sorted(sent_today)}))
        if repeated:
            self.tg.send_text(target, f"{icon} {len(ok)} produto(s) novo(s) de {html.escape(page)}{rep}.")
        title = f"⚡ Oferta Relâmpago agora ({source})" if flash else f"🛍️ {page}"
        sections = [('relampago' if flash else 'pagina', title, ok)]
        for message in ideas.render_sections(sections, today, heading=f"{icon} {page}"):
            self.tg.send_text(target, message)
        if flash:
            self.tg.send_text(target, "<i>Na narração e na capa, não fale do preço da oferta: ele vale só por algumas horas "
                                      "e o vídeo fica no ar por meses.</i>")
        try:
            self.send_idea_links(target, ideas.section_rows(sections), today)
        except Exception as e:
            logger.exception("Links da Oferta Relâmpago falharam")
            self.tg.send_text(target, f"⚠️ A lista saiu, mas os links para a LiA falharam ({html.escape(str(e)[:120])}).")

    # ---------- Prioridade (campanha da agência, ex.: UNO HUB, 18/12) ----------

    @staticmethod
    def _brand_key(text: str) -> str:
        """Nome comparável: sem acento, minúsculo, letras dobradas viram uma ("Beauty Collor" = "Beauty Color")."""
        t = unicodedata.normalize('NFKD', text or '').encode('ascii', 'ignore').decode().lower()
        t = re.sub(r'[^a-z0-9]+', ' ', t)
        return re.sub(r'(.)\1+', r'\1', t).strip()

    def priority_info(self) -> Dict:
        try:
            return json.loads(self.db.get_meta('prioridade', '{}') or '{}')
        except ValueError:
            return {}

    def brand_match(self, brands: List[str], *texts: str) -> Optional[str]:
        text = f" {self._brand_key(' '.join(t or '' for t in texts))} "
        return next((b for b in brands if self._brand_key(b) and f" {self._brand_key(b)} " in text), None)

    def is_priority(self, post: Dict) -> bool:
        brands = self.priority_info().get('marcas') or []
        if not brands or not post:
            return False
        p = (post.get('products') or [{}])[0] or {}
        return bool(self.brand_match(brands, post.get('product_name', ''), p.get('productName', ''),
                                     p.get('shopName', '')))

    def on_priority_command(self, thread: Optional[int], command: str):
        """
        /prioridade Lumiss, Principia, Beauty Collor — marcas da campanha: o robô manda em 💡 Ideias a lista dos
        produtos delas com os links para a LiA, e os vídeos delas passam na frente na ⏰ Agenda.
        /prioridade mostra a campanha atual; /prioridade fim desliga.
        """
        target = thread or IDEIAS
        parts = command.split(None, 1)
        arg = parts[1].strip() if len(parts) > 1 else ''
        info = self.priority_info()
        if arg.lower() in ('fim', 'parar', 'desligar', 'limpar', 'nenhuma'):
            self.db.set_meta('prioridade', '{}')
            self.tg.send_text(target, "🧡 Prioridade desligada: a Agenda volta a seguir só a ordem de aprovação.")
            return
        if not arg:
            if info.get('marcas'):
                self.tg.send_text(target, f"🧡 Prioridade desde {info.get('desde', '?')}: <b>"
                                          f"{html.escape(', '.join(info['marcas']))}</b>.\nOs vídeos dessas marcas passam na "
                                          "frente na Agenda. <code>/prioridade novas marcas</code> troca; "
                                          "<code>/prioridade fim</code> desliga.")
            else:
                self.tg.send_text(target, "🧡 Sem prioridade ligada. Use <code>/prioridade Lumiss, Principia, Beauty "
                                          "Collor</code> (marcas separadas por vírgula).")
            return
        brands = [b.strip() for b in re.split(r'[,;\n]', arg) if b.strip()][:10]
        self.db.set_meta('prioridade', json.dumps({'marcas': brands, 'desde': scheduler.now().strftime('%d/%m')},
                                                  ensure_ascii=False))
        self.tg.send_text(target, f"🧡 Prioridade ligada: <b>{html.escape(', '.join(brands))}</b>. Procurando os produtos "
                                  "pela API (sem abrir a Shopee)… Os vídeos dessas marcas que você aprovar passam na "
                                  "frente na ⏰ Agenda.")
        self.submit(('priority', target, brands))

    def job_priority(self, thread: Optional[int], brands: List[str]):
        """Produtos das marcas da prioridade pela busca da API; a lista vai pelo mesmo caminho das páginas da extensão."""
        moved = 0
        for post in sorted((p for p in self.db.with_status('agendado') if p['scheduled_at'] and self.is_priority(p)),
                           key=lambda p: p['scheduled_at']):
            moved += bool(self.bring_forward(post['id']))
        if moved:
            self.tg.send_text(AGENDA, f"🧡 {moved} vídeo(s) da prioridade passaram na frente na Agenda.")
        for brand in brands:
            found = {}
            for kw in dict.fromkeys([brand, re.sub(r'(.)\1+', r'\1', brand)]):
                for sort in (2, 5, None):   # mais vendidos, maior comissão, relevância
                    try:
                        nodes = self.pipeline.shopee.search(kw, limit=50, sort_type=sort)
                    except Exception as e:
                        logger.warning(f"Prioridade {brand}: busca falhou ({e})")
                        time.sleep(3)
                        continue
                    for n in nodes:
                        if self.brand_match([brand], n.get('shopName', ''), n.get('productName', '')):
                            found[f"{n['shopId']}:{n['itemId']}"] = {'shopId': n['shopId'], 'itemId': n['itemId']}
            if not found:
                self.tg.send_text(thread, f"🧡 Não achei produtos de <b>{html.escape(brand)}</b> pela busca da API. "
                                          "Abra a loja no Chrome com a extensão (ela manda a lista da página) ou mande os "
                                          "links dos produtos em 📥 Envios.")
                continue
            self.job_flash(thread, list(found.values()), 'prioridade', page=f"Prioridade {brand}")

    def bring_forward(self, post_id: int) -> Optional[datetime]:
        """
        Vídeo da prioridade: troca de horário com o primeiro vídeo comum da Agenda que sairia antes dele (só os dois
        mudam; a regra do mesmo produto continua valendo). Devolve o novo horário, ou None se não precisou/não deu.
        """
        post = self.db.get_post(post_id)
        if not post or post['status'] != 'agendado' or not post['scheduled_at'] or self.lia_when != 'agenda':
            return None
        mine = datetime.fromisoformat(post['scheduled_at'])
        now = scheduler.now()
        since = (now - timedelta(days=2)).isoformat()
        posted = [p for p in self.db.with_status('postado') if p['posted_at'] and p['posted_at'] >= since]
        everyone = ([(datetime.fromisoformat(p['scheduled_at']), p['product_key'], p['id'])
                     for p in self.db.scheduled() if p['scheduled_at']]
                    + [(datetime.fromisoformat(p['posted_at']), p['product_key'], -1) for p in posted])
        cands = sorted((p for p in self.db.with_status('agendado')
                        if p['id'] != post_id and p['scheduled_at'] and not self.is_priority(p)
                        and now + scheduler.MIN_LEAD < datetime.fromisoformat(p['scheduled_at']) < mine),
                       key=lambda p: p['scheduled_at'])
        for other in cands:
            theirs = datetime.fromisoformat(other['scheduled_at'])
            base = [(w, k) for w, k, i in everyone if i not in (post_id, other['id'])]
            if not (scheduler.same_product_ok(post['product_key'], theirs, base)
                    and scheduler.same_product_ok(other['product_key'], mine, base + [(theirs, post['product_key'])])):
                continue
            for p, when in ((post, theirs), (other, mine)):
                self.db.update_post(p['id'], scheduled_at=when.isoformat())
                self.resubid(self.db.get_post(p['id']))
                p = self.db.get_post(p['id'])
                if len(p['agenda_msgs']) > 2:
                    self.tg.edit_text(p['agenda_msgs'][2], f"⏰ <b>{fmt_when(p['scheduled_at'])}</b>\n\n{post_text(p)}",
                                      markup=self.agenda_markup(p['id']))
            self.agenda_last = ''
            return theirs
        return None

    def send_idea_links(self, thread: Optional[int], rows: List[Dict], today: date):
        """
        Os links de afiliado das ideias do dia (sub_id LIA-<data>-<produto>, para ver as vendas dos vídeos feitos no
        app da LiA): arquivo CSV e mensagens com os links um por linha, em lotes de 20.
        """
        if not rows:
            return
        tag = prefixo(today).split('-', 1)[1]          # "27Out26-"

        def make_link(r):
            if r.get('link') and r.get('sub_id'):
                return
            r['sub_id'] = f"LIA-{tag}{re.sub(r'[^A-Za-z0-9]', '', ideas.short_name(r['produto']))[:20] or 'Produto'}"
            shop_id, item_id = r['link_produto'].rstrip('/').split('/')[-2:]
            for attempt in range(3):
                try:
                    r['link'] = self.pipeline.shopee.affiliate_link({'shopId': shop_id, 'itemId': item_id}, r['sub_id'])
                    return
                except ShopeeUnavailable as e:
                    time.sleep(3 * (attempt + 1))
                    err = e
                except Exception as e:
                    err = e
                    break
            logger.warning(f"Link de afiliado da ideia {r['n']} falhou: {err}")
            r['link'], r['sub_id'] = r['link_produto'], ''

        with ThreadPoolExecutor(max_workers=PAGE_WORKERS) as pool:   # vários links ao mesmo tempo
            list(pool.map(make_link, rows))
        self.db.set_meta('ideias_links', json.dumps({'dia': today.isoformat(), 'rows': rows}))
        exported = json.loads(self.db.get_meta('ideias_exportadas', '{}'))
        for r in rows:
            exported[r['link_produto']] = scheduler.now().date().isoformat()
        cutoff = (scheduler.now().date() - timedelta(days=ideas.REPEAT_DAYS)).isoformat()
        self.db.set_meta('ideias_exportadas', json.dumps({k: d for k, d in exported.items() if d > cutoff}))
        for text in ideas.export_texts(rows, today):   # só as mensagens para copiar (o CSV não é mais usado)
            self.tg.send_text(thread, text)

    def on_idea_links_command(self, thread: Optional[int], arg: str = ''):
        """
        /linksideias: links da última lista · /linksideias 25/10: as ideias daquele dia · /linksideias 40: 40 ideias
        dos últimos dias que ainda não saíram em links (as mais recentes primeiro), para o limite diário do app da LiA.
        """
        today = scheduler.now().date()
        arg = arg.strip()
        if not arg:
            saved = json.loads(self.db.get_meta('ideias_links', 'null') or 'null')
            if not saved:
                self.tg.send_text(thread, "Ainda não há lista de ideias. Mande /sugestoes para buscar agora.")
                return
            self.send_idea_links(thread, saved['rows'], date.fromisoformat(saved['dia']))
            return
        suggested = json.loads(self.db.get_meta('ideias_sugeridas', '{}'))   # "loja:item" -> dia sugerido
        active = self.db.with_status('editado', 'agendando', 'agendado', 'enviando', 'na_lia', 'avisado', 'postado')
        used = {p['product_key'] for p in active}
        if re.fullmatch(r'\d{1,2}/\d{1,2}', arg):
            d, m = (int(x) for x in arg.split('/'))
            day = date(today.year - (1 if m > today.month else 0), m, d)
            keys = [k for k, when in suggested.items() if when == day.isoformat()]
            wanted, label = len(keys), f"de {day:%d/%m}"
        elif arg.isdigit():
            exported = json.loads(self.db.get_meta('ideias_exportadas', '{}'))
            keys = sorted((k for k in suggested if k not in used and
                           f"https://shopee.com.br/product/{k.replace(':', '/')}" not in exported),
                          key=lambda k: suggested[k], reverse=True)
            wanted, label = min(int(arg), 60), "dos últimos dias que ainda não tinham saído"
        else:
            self.tg.send_text(thread, "Use /linksideias (última lista), /linksideias 25/10 (um dia) ou "
                                      "/linksideias 40 (40 ideias novas dos últimos dias).")
            return
        if not keys:
            self.tg.send_text(thread, f"Não achei ideias {label}. (O robô guarda as sugestões dos últimos "
                                      f"{ideas.REPEAT_DAYS} dias.)")
            return
        self.tg.send_text(thread, f"🔎 Conferindo {min(len(keys), wanted)} ideia(s) {label} na Shopee (anúncio ativo e "
                                  "comissão)… um instante.")
        rows = []
        for key in keys:
            if len(rows) >= wanted:
                break
            shop_id, item_id = key.split(':')
            try:
                p = self.pipeline.shopee.product_by_ids(int(shop_id), int(item_id))
            except Exception as e:
                logger.warning(f"Ideia {key} não carregou: {e}")
                continue
            if key in used or not ideas.still_good(p):
                continue
            rows.append(ideas.row_for(p, f"Ideia de {date.fromisoformat(suggested[key]):%d/%m}", len(rows) + 1))
        if not rows:
            self.tg.send_text(thread, f"As ideias {label} já foram usadas ou saíram do ar.")
            return
        self.send_idea_links(thread, rows, today)

    def insights_reminder(self):
        """
        A cada 3 dias (dias 1, 4, 7, 10… do mês, às INSIGHTS_HORA), cobra em 📊 Relatório os prints dos Insights do
        Shopee Vídeo para mandar ao Claude (acompanhar a volta da entrega depois das violações).
        """
        current = scheduler.now()
        hour, minute = (int(x) for x in os.getenv('INSIGHTS_HORA', '18:15').split(':'))
        today = current.date().isoformat()
        # pausado a pedido da Juliane enquanto a conta principal está banida (até 29/12/2026)
        if today < os.getenv('INSIGHTS_PAUSA_ATE', '2026-12-29'):
            return
        if current.day % 3 != 1 or (current.hour, current.minute) < (hour, minute) \
                or self.db.get_meta('lembrete_insights') == today:
            return
        self.db.set_meta('lembrete_insights', today)
        msg_id = self.tg.send_text(
            RELATORIO or POSTADOS,
            "📲 <b>Hora dos Insights do Shopee Vídeo!</b>\n\nNo app da Shopee → Insights → <b>Shopee Video</b>, "
            "tire os prints de <b>Últimos 7 dias</b> e de <b>Personalizado</b> (desde o dia 1º):\n"
            "• Métricas Principais e Tendência de Vendas\n• Performance do Produto e Desempenho do Conteúdo\n"
            "• Audiência: idade, gênero, localização e <b>atividade</b>\n\n"
            "Mande para o Claude na conversa do robô, para acompanharmos a volta da entrega.")
        self.tg.pin(msg_id)

    def daily_datafeed(self):
        """Uma vez por dia (a partir das 5h), baixa o datafeed da Shopee para o histórico de vendas do mês."""
        if not sales_trend.DATAFEED_URL:
            return
        current = scheduler.now()
        today = current.date().isoformat()
        if current.hour < 5 or self.db.get_meta('datafeed_dia') == today:
            return
        last = float(self.db.get_meta('datafeed_tentativa', '0') or 0)
        if time.time() - last < 3600:
            return
        self.db.set_meta('datafeed_tentativa', str(time.time()))
        self.submit(('datafeed', None))

    def on_datafeed_file(self, msg: Dict, thread: Optional[int]):
        """O datafeed mandado como arquivo com a legenda /datafeed (o Telegram só deixa o robô baixar até 20 MB)."""
        doc = msg['document']
        target = thread or IDEIAS
        if int(doc.get('file_size') or 0) > 20 * 1024 * 1024:
            self.tg.send_text(target, "⚠️ Esse arquivo passa de 20 MB, o limite que o Telegram deixa um robô baixar. "
                                      "Compacte o CSV em .zip (no Windows: botão direito → Compactar para arquivo "
                                      "ZIP) e mande o .zip com a legenda /datafeed. Ou use o link "
                                      "(SHOPEE_DATAFEED_URL no .env).", reply_to=msg['message_id'])
            return
        self.tg.react(msg['message_id'], '👌')
        self.submit(('datafeed', target, doc['file_id']))

    def job_datafeed(self, thread: Optional[int], file_id: Optional[str] = None):
        try:
            source = sales_trend.DATAFEED_URL
            if file_id:
                source = str(self.tg.download(file_id, BASE / 'downloads' / 'datafeed'))
            info = sales_trend.import_datafeed(self.db, source, today=scheduler.now().date())
            if file_id:
                try:
                    os.remove(source)
                except OSError:
                    pass
        except Exception as e:
            logger.warning(f"Datafeed falhou: {e}")
            if 'não traz quantas unidades' in str(e):   # não adianta baixar de novo hoje (20 MB à toa)
                self.db.set_meta('datafeed_dia', scheduler.now().date().isoformat())
            if thread:
                self.tg.send_text(thread, f"⚠️ Não consegui baixar/ler o datafeed: {html.escape(str(e)[:300])}")
            return
        self.db.set_meta('datafeed_dia', scheduler.now().date().isoformat())
        logger.info(f"Datafeed: {info}")
        if thread:
            days = self.db.conn.execute("SELECT COUNT(DISTINCT day) FROM sales_hist").fetchone()[0]
            if info.get('metrica') == 'like':
                what = (f"{info['gravados']} das suas categorias com {sales_trend.DATAFEED_MIN_LIKES}+ curtidas "
                        "guardados (este datafeed não traz vendas: o robô acompanha as curtidas; curtidas "
                        "crescendo rápido = produto em alta)")
            else:
                what = f"{info['gravados']} com {sales_trend.DATAFEED_MIN_SALES}+ vendas guardados no histórico"
            self.tg.send_text(thread, f"📈 Datafeed lido: {info['linhas']} produtos, {what}. {days} dia(s) de "
                                      f"histórico: a seção 📈 Em alta aparece nas ideias a partir de "
                                      f"{sales_trend.MIN_SPAN_DAYS} dias.")

    def daily_ideas(self):
        """No horário IDEIAS_HORA, a lista do dia vai sozinha para 💡 Ideias (uma vez por dia)."""
        if not IDEIAS:
            return
        current = scheduler.now()
        hour, minute = (int(x) for x in IDEAS_TIME.split(':'))
        today = current.date().isoformat()
        if (current.hour, current.minute) < (hour, minute) or self.db.get_meta('ideias_ok_dia') == today:
            return
        # o dia só fica "feito" quando a lista sai; se falhar (ou o robô reiniciar no meio), tenta de novo
        tries = json.loads(self.db.get_meta('ideias_tentativas', '{}'))
        last = float(self.db.get_meta('ideias_ultima_tentativa', '0') or 0)
        if tries.get(today, 0) > IDEAS_TRIES or time.time() - last < IDEAS_RETRY_MINUTES * 60:
            return
        self.db.set_meta('ideias_tentativas', json.dumps({today: tries.get(today, 0) + 1}))
        self.db.set_meta('ideias_ultima_tentativa', str(time.time()))
        self.submit(('ideas', IDEIAS, True))

    def watch_sales(self):
        """A cada SALES_WATCH_MINUTES, confere as vendas das últimas 48 h e avisa as novas em 📊 Relatório."""
        if not SALES_WATCH or time.time() - self.sales_checked < SALES_WATCH_MINUTES * 60:
            return
        self.sales_checked = time.time()
        self.submit(('sales_watch',))

    def job_sales_watch(self):
        end = scheduler.now()
        try:
            items = conversions.fetch(self.pipeline.shopee, end - timedelta(hours=48), end)
        except Exception as e:
            logger.warning(f"Aviso de vendas: consulta falhou ({e})")
            return
        seen = json.loads(self.db.get_meta('vendas_vistas', 'null') or 'null')
        keys = {f"{i['order_id']}:{i['item']}:{i['sub_id']}": i for i in items if i['status'] != 'cancelado'}
        if seen is None:   # primeira vez: o que já existia não vira aviso
            self.db.set_meta('vendas_vistas', json.dumps(list(keys)))
            logger.info(f"Aviso de vendas ligado ({len(keys)} venda(s) das últimas 48 h marcadas como vistas)")
            return
        new = [i for k, i in keys.items() if k not in set(seen)]
        if new:
            posts = conversions.with_known_subs(self.posts_by_sub(), new)
            if SALES_WATCH == 'videos':
                new = conversions.from_videos(new, posts) if not conversions.has_channel(items) else \
                    [i for i in conversions.from_videos(items, posts) if i in new]
            if new:
                self.tg.send_text(RELATORIO or POSTADOS, conversions.new_sales_text(new, posts, self.posts_by_item()))
        self.db.set_meta('vendas_vistas', json.dumps((seen + [k for k in keys if k not in set(seen)])[-3000:]))

    def daily_report(self):
        """No horário RELATORIO_HORA, o relatório do dia vai sozinho para 📊 Relatório (uma vez por dia)."""
        current = scheduler.now()
        hour, minute = (int(x) for x in REPORT_TIME.split(':'))
        today = current.date().isoformat()
        if (current.hour, current.minute) < (hour, minute) or self.db.get_meta('relatorio_dia') == today:
            return
        self.db.set_meta('relatorio_dia', today)
        self.submit(('report', RELATORIO or POSTADOS, current.date()))

    # ---------- Loop ----------

    def worker(self, jobs: queue.Queue):
        while True:
            job = jobs.get()
            me = threading.get_ident()
            self.running[me] = (job[0], time.time())
            try:
                if job[0] == 'video':
                    self.job_video(*job[1:])
                elif job[0] == 'deliver':
                    self.deliver_to_editados(*job[1:])
                elif job[0] == 'headline':
                    self.job_headline(*job[1:])
                elif job[0] == 'approve':
                    self.job_approve(*job[1:])
                elif job[0] == 'variations':
                    self.job_variations(*job[1:])
                elif job[0] == 'lia':
                    self.job_lia(*job[1:])
                elif job[0] == 'lia_check':
                    self.job_lia_check()
                elif job[0] == 'lia_retro':
                    self.job_lia_retro(*job[1:])
                elif job[0] == 'use_identical':
                    self.job_use_identical(*job[1:])
                elif job[0] == 'replan':
                    self.job_replan(*job[1:])
                elif job[0] == 'priority':
                    self.job_priority(*job[1:])
                elif job[0] == 'validate_agenda':
                    self.job_validate_agenda(*job[1:])
                elif job[0] == 'resubid_agenda':
                    self.job_resubid_agenda()
                elif job[0] == 'replace_link':
                    self.job_replace_link(*job[1:])
                elif job[0] == 'soldout':
                    self.job_sold_out(*job[1:])
                elif job[0] == 'caption':
                    self.job_caption(*job[1:])
                elif job[0] == 'switch':
                    self.job_switch(*job[1:])
                elif job[0] == 'report':
                    self.tg.send_text(job[1], self.report_text(job[2]))
                elif job[0] == 'prompt':
                    self.job_prompt(*job[1:])
                elif job[0] == 'idea_links':
                    self.on_idea_links_command(*job[1:])
                elif job[0] == 'tidy':
                    self.job_tidy(*job[1:])
                elif job[0] == 'clean_agenda':
                    self.job_clean_agenda(*job[1:])
                elif job[0] == 'back':
                    self.back_to_editados(self.db.get_post(job[1]))
                elif job[0] == 'extension':
                    self.job_extension(*job[1:])
                elif job[0] == 'narrations':
                    self.job_narrations(*job[1:])
                elif job[0] == 'prompt_narr':
                    self.job_prompt_narration(*job[1:])
                elif job[0] == 'pack_alts':
                    self.job_pack_alternatives(*job[1:])
                elif job[0] == 'pack':
                    self.job_pack(*job[1:])
                elif job[0] == 'flash':
                    self.job_flash(*job[1:])
                elif job[0] == 'datafeed':
                    self.job_datafeed(*job[1:])
                elif job[0] == 'ideas':
                    self.job_ideas(*job[1:])
                elif job[0] == 'panel':
                    self.job_panel(*job[1:])
                elif job[0] == 'study':
                    self.job_study(*job[1:])
                elif job[0] == 'winners':
                    self.job_winners(*job[1:])
                elif job[0] == 'sales_watch':
                    self.job_sales_watch()
                elif job[0] == 'sales':
                    self.job_sales(*job[1:])
            except Exception:
                logger.exception(f"Falha no job {job[0]}")
            finally:
                self.running.pop(me, None)
                if job[0] in ('approve', 'use_identical'):
                    self.approving.discard(job[1])

    def handle(self, update: Dict):
        if 'callback_query' in update:
            self.on_callback(update['callback_query'])
            return
        msg = update.get('message')
        if not msg:
            return
        if msg.get('chat', {}).get('id') != self.tg.chat_id:
            self.on_external(msg)
            return
        thread = msg.get('message_thread_id')
        command = (msg.get('text') or '').strip()
        caption = (msg.get('caption') or '').strip().lower()
        is_image = msg.get('photo') or msg.get('document', {}).get('mime_type', '').startswith('image/')
        if is_image and (caption.startswith('/relampago') or caption.startswith('/relâmpago')
                         or (msg.get('media_group_id') and msg['media_group_id'] in self.flash_albums)):
            self.on_flash_print(msg, thread)
            return
        if msg.get('document') and (msg.get('caption') or '').strip().lower().startswith('/datafeed'):
            self.on_datafeed_file(msg, thread)
            return
        if command.lower().startswith('/relatorio'):
            self.on_report_command(thread, command)
            return
        if command.lower().startswith('/sugestoes') or command.lower().startswith('/sugestões'):
            target = thread or IDEIAS
            raw = (command.split(maxsplit=1)[1].strip().lower() if ' ' in command else '')
            names = {'buscados': 'alta', 'maisbuscados': 'alta', 'roupas': 'moda', 'feminina': 'moda',
                     'tapetes': 'tapete', 'tapetehigienico': 'tapete', 'oportunidade': 'oportunidades',
                     'teste': 'oportunidades', 'vendendo': 'agora', 'tendencia': 'agora', 'tendência': 'agora',
                     'datafeed': 'agora', 'cabelo': 'beleza', 'escova': 'beleza', 'natalino': 'natal',
                     'decoracao': 'casa', 'decoração': 'casa', 'móveis': 'moveis', 'movel': 'moveis',
                     'móvel': 'moveis', 'eletrodomesticos': 'eletro', 'eletrodomésticos': 'eletro',
                     'eletros': 'eletro'}
            valid = ('alta', 'agora', 'casa', 'moveis', 'eletro', 'beleza', 'natal', 'moda', 'pet', 'tapete',
                     'oportunidades')
            words = [w for w in re.split(r'[\s,;+]+', raw.replace('mais buscados', 'alta')
                                         .replace('tapete higiênico', 'tapete')) if w and w not in ('e', 'de')]
            parts = list(dict.fromkeys(names.get(w, w) for w in words))
            wrong = [w for w in parts if w not in valid]
            if wrong:
                self.tg.send_text(target, f"Não conheço: {html.escape(', '.join(wrong))}. Use /sugestoes (a lista toda) "
                                          "ou uma ou mais partes: alta · agora · casa · moveis · eletro · beleza · "
                                          "natal · moda · pet · tapete · oportunidades (ex.: /sugestoes moveis eletro)")
                return
            label = {'alta': 'mais buscados', 'agora': 'em alta (datafeed)', 'casa': 'casa e decoração',
                     'moveis': 'móveis', 'eletro': 'eletrodomésticos', 'beleza': 'beleza e cabelo',
                     'natal': 'Natal', 'moda': 'moda feminina', 'pet': 'pet', 'tapete': 'tapete higiênico',
                     'oportunidades': 'oportunidades (teste)'}
            what = ' + '.join(label[p] for p in parts) if parts else 'a lista toda'
            self.tg.send_text(target, f"💡 Buscando <b>só {html.escape(what)}</b> na Shopee agora… (1 a 3 minutos)"
                              if parts else "💡 Buscando a lista toda na Shopee agora… (1 a 3 minutos)")
            self.submit(('ideas', target, False, parts or None))
            return
        if command.lower().startswith('/verificarlia'):
            self.tg.send_text(thread or AGENDA, "🔎 Conferindo a conversa com a LiA…")
            self.submit(('lia_retro', thread or AGENDA))
            return
        if command.lower().startswith('/pausar'):
            self.on_pause_command(thread or AGENDA, command)
            return
        if command.lower().startswith('/retomar'):
            self.db.set_meta('pausa_ate', '')
            self.tg.send_text(thread or AGENDA, "▶️ Postagens retomadas. Reorganizando os horários da Agenda…")
            self.submit(('replan', thread or AGENDA))
            return
        if command.lower().startswith('/validaragenda'):
            self.tg.send_text(thread or AGENDA, "🔎 Validando os posts da Agenda (produto × vídeo)… pode levar alguns minutos.")
            self.submit(('validate_agenda', thread or AGENDA))
            return
        if command.lower().startswith('/extensao') or command.lower().startswith('/extensão'):
            self.submit(('extension', thread or PROMPTS))
            return
        if command.lower().startswith('/datafeed'):
            if not sales_trend.DATAFEED_URL:
                self.tg.send_text(thread or IDEIAS, "O link do datafeed não está configurado (SHOPEE_DATAFEED_URL no "
                                                    ".env do VPS; não mande o link aqui). Outra opção: mande o arquivo "
                                                    "do datafeed compactado em .zip aqui, com a legenda /datafeed.")
                return
            self.tg.send_text(thread or IDEIAS, "📈 Baixando o datafeed da Shopee… (pode levar alguns minutos)")
            self.submit(('datafeed', thread or IDEIAS))
            return
        if command.lower().startswith('/comandosideias'):
            self.refresh_ideas_help(repost=True)
            return
        if command.lower().startswith('/linksideias'):
            self.submit(('idea_links', thread or IDEIAS, command.split(maxsplit=1)[1] if ' ' in command else ''))
            return
        if command.lower().startswith('/limparagenda'):
            self.tg.send_text(thread or AGENDA, "🧹 Limpando a Agenda…")
            self.submit(('clean_agenda', thread or AGENDA))
            return
        if command.lower().startswith('/reorganizar'):
            self.tg.send_text(thread or AGENDA, "🗓️ Reorganizando a Agenda nos lotes…")
            self.submit(('replan', thread or AGENDA))
            return
        if command.lower().startswith('/agenda'):
            self.refresh_agenda_summary(repost=True)
            return
        if command.lower().startswith('/estudo') or command.lower().startswith('/levantamento'):
            arg = command.split()[1] if len(command.split()) > 1 else str(STUDY_DAYS)
            days = int(arg) if arg.isdigit() and 1 <= int(arg) <= 90 else STUDY_DAYS
            self.tg.send_text(thread or RELATORIO, f"📈 Montando o levantamento do Shopee Vídeo ({days} dias)…")
            self.submit(('study', thread or RELATORIO, days))
            return
        if command.lower().startswith('/painel'):
            self.tg.send_text(thread or RELATORIO, "📊 Montando o painel do Shopee Vídeo…")
            self.submit(('panel', thread or RELATORIO))
            return
        if command.lower().startswith('/packs'):
            self.on_packs_command(thread)
            return
        if command.lower().startswith('/retidos'):
            self.on_held_command(thread)
            return
        if command.lower().startswith('/prioridade'):
            self.on_priority_command(thread, command)
            return
        if command.lower().startswith('/fila'):
            self.tg.send_text(thread or RELATORIO, self.queue_text())
            return
        if command.lower().startswith('/posteitudo'):
            self.on_post_all_command(thread)
            return
        if re.match(r'/(contas|conta|removerconta)\b', command.lower()):
            self.on_accounts_command(thread, command)
            return
        if command.lower().startswith('/refazer'):
            self.on_redo_command(thread, command)
            return
        if command.lower().startswith('/postei'):
            self.on_posted_command(thread, command)
            return
        if command.lower().startswith('/historico') or command.lower().startswith('/histórico'):
            self.tg.send_text(thread or RELATORIO, estudo.history_text(self.db))
            return
        if command.lower().startswith('/nota'):
            text = command.split(maxsplit=1)[1].strip() if ' ' in command else ''
            if not text:
                self.tg.send_text(thread or RELATORIO, "Escreva o marco depois do comando, ex.: /nota levei punição "
                                                       "no vídeo da toalha (produto diferente do anúncio)")
                return
            kind = 'punicao' if re.search(r'puni|banid|irrelevante|remov', text, re.IGNORECASE) else 'nota'
            estudo.add(self.db, kind, text, scheduler.now().date().isoformat())
            self.tg.react(msg['message_id'], '✍')
            return
        if command.lower().startswith('/vencedores'):
            arg = command.split()[1] if len(command.split()) > 1 else '7'
            days = int(arg) if arg.isdigit() and 1 <= int(arg) <= 60 else 7
            self.tg.send_text(thread or RELATORIO, f"🏆 Buscando os vencedores do Shopee Vídeo ({days} dias)…")
            self.submit(('winners', thread or RELATORIO, days))
            return
        if command.lower().startswith('/vendas'):
            self.on_sales_command(thread, command)
            return
        if thread == PROMPTS and PROMPTS and not msg.get('from', {}).get('is_bot'):
            self.on_prompts(msg)
            return
        if thread == PACK and PACK and not msg.get('from', {}).get('is_bot'):
            self.on_pack(msg)
            return
        if thread == ENVIOS:
            self.on_envios(msg)
        elif thread == EDITADOS and msg.get('reply_to_message') and not msg.get('from', {}).get('is_bot') \
                and msg['reply_to_message'].get('message_id') != msg.get('message_thread_id'):
            self.on_editados_reply(msg)
        elif thread == EDITADOS and not msg.get('from', {}).get('is_bot') and (
                msg.get('photo') or msg.get('document', {}).get('mime_type', '').startswith('image/')):
            # print solto (sem responder): o robô não sabe de qual vídeo é
            self.tg.react(msg['message_id'], '🤔')
            self.tg.send_text(EDITADOS, "🖼️ Não sei de qual vídeo é este print. Segure a mensagem <b>🖼️ Responda esta "
                                        "mensagem com o print das variações</b> do vídeo certo, toque em "
                                        "<b>Responder</b> e mande o print ali.", reply_to=msg['message_id'])

    # ---------- Central Post TikTok (tópico Brutos) ----------

    def on_external(self, msg: Dict):
        """Grupo de fora: só o tópico registrado com /brutos interessa; o robô não fala nada lá."""
        chat_id = msg['chat']['id']
        thread = msg.get('message_thread_id')
        text = (msg.get('text') or '').strip().lower()
        if text.startswith('/brutos'):
            self.db.set_meta('fonte_chat', str(chat_id))
            self.db.set_meta('fonte_topico', str(thread or ''))
            nome = html.escape(msg['chat'].get('title', 'grupo'))
            self.tg.send_text(ENVIOS, f"🔗 Conectado: vídeos novos do tópico em <b>{nome}</b> serão copiados para cá.")
            logger.info(f"Fonte de vídeos registrada: chat {chat_id}, tópico {thread}")
            return

        if str(chat_id) != self.db.get_meta('fonte_chat') or str(thread or '') != self.db.get_meta('fonte_topico'):
            return
        file_id = (msg.get('video') or {}).get('file_id')
        if not file_id and msg.get('document', {}).get('mime_type', '').startswith('video/'):
            file_id = msg['document']['file_id']
        if not file_id:
            return
        copied = self.tg.copy(ENVIOS, chat_id, msg['message_id'])
        self.on_envios({'message_id': copied, 'video': {'file_id': file_id},
                        'caption': msg.get('caption') or ''})

    def recover_lia(self):
        """Envio à LiA interrompido por reinício: não reenvia sozinho (pode ter chegado lá)."""
        for post in self.db.scheduled():
            if post['status'] != 'enviando':
                continue
            self.db.update_post(post['id'], status='avisado')
            msg_id = self.tg.send_text(
                AGENDA, f"⚠️ O robô reiniciou enquanto enviava <b>{html.escape(post['product_name'])}</b> à LiA. "
                        "Confira na conversa com ela; se não chegou, toque 📤 Enviar à LiA.",
                reply_to=post['agenda_msgs'][-1] if post['agenda_msgs'] else None,
                markup=self.agenda_markup(post['id']))
            self.db.update_post(post['id'], agenda_msgs=post['agenda_msgs'] + [msg_id])

    @staticmethod
    def ideas_help_text() -> str:
        """Mensagem fixada no topo de 💡 Ideias: os comandos para puxar ideias e links."""
        return (
            "📌 <b>Comandos das Ideias</b> (mande aqui mesmo)\n\n"
            f"🕢 A lista do dia chega sozinha às <b>{IDEAS_TIME}</b>.\n\n"
            "<b>💡 Pedir ideias agora</b>\n"
            "• /sugestoes: a lista toda\n"
            "• Vários de uma vez: /sugestoes moveis eletro (só esses vêm)\n"
            "• /sugestoes alta: 🔥 os mais buscados\n"
            "• /sugestoes agora: 📈 em alta no datafeed (o que mais cresceu nos últimos dias)\n"
            "• /sugestoes casa: 🏠 casa e decoração\n"
            "• /sugestoes moveis: 🪑 móveis\n"
            "• /sugestoes eletro: 🔌 eletrodomésticos\n"
            "• /sugestoes beleza: 💇 beleza e cabelo\n"
            "• /sugestoes natal: 🎄 Natal\n"
            "• /sugestoes moda: 👗 moda feminina\n"
            "• /sugestoes pet: 🐾 pet\n"
            "• /sugestoes tapete: 🐾 só tapete higiênico\n"
            "• /sugestoes oportunidades: 🌱 poucas vendas ainda / comissão extra\n\n"
            "<b>⚡ Oferta Relâmpago</b>\n"
            "• No computador: abra a página de Oferta Relâmpago da Shopee com a extensão AfiliDash ligada\n"
            "• No celular: mande aqui os prints da tela de Oferta Relâmpago com a legenda /relampago\n\n"
            "<b>🔗 Links para o app da LiA</b> (lotes de até 20, um link por linha)\n"
            "• /linksideias: os links da última lista\n"
            "• /linksideias 25/10: as ideias de um dia\n"
            "• /linksideias 40: 40 ideias novas dos últimos dias\n\n"
            "<b>📈 Vendas do mês</b>\n"
            "• Cada ideia mostra <b>≈ X/mês</b> quando o robô já tem histórico (ideal 1.000+/mês; novo, 500+)\n"
            "• /datafeed: baixa agora o datafeed da Shopee (o automático é todo dia de manhã)\n"
            "• Antes de gravar: produto → vídeos → <b>Em destaque</b>. Se os 6 primeiros têm menos visualizações "
            "que o seu melhor vídeo, entre na disputa com várias versões\n\n"
            "<b>🏆 O que já vende</b>\n"
            "• /vencedores: o vídeo para fixar e de quais fazer mais versões (/vencedores 30 = 30 dias)\n"
            "• /vendas: vendas do Shopee Vídeo (/vendas hoje, /vendas 30)\n\n"
            "<i>Se a Shopee estiver fora do ar, o robô avisa e tenta de novo sozinho. "
            "Esta mensagem volta para cá com /comandosideias.</i>")

    def refresh_ideas_help(self, repost: bool = False):
        """Mantém a mensagem de comandos fixada no topo de 💡 Ideias (edita se mudou; refaz se foi apagada)."""
        if not IDEIAS:
            return
        text = self.ideas_help_text()
        msg_id = int(self.db.get_meta('ideias_ajuda_msg', '0') or 0)
        if msg_id and not repost:
            if self.db.get_meta('ideias_ajuda_texto') == text:
                return
            if self.tg.edit_text(msg_id, text):
                self.db.set_meta('ideias_ajuda_texto', text)
                return
        if msg_id and repost:
            self.tg.delete([msg_id])
        msg_id = self.tg.send_text(IDEIAS, text)
        self.tg.pin(msg_id)
        self.db.set_meta('ideias_ajuda_msg', str(msg_id))
        self.db.set_meta('ideias_ajuda_texto', text)

    def register_commands(self):
        """Menu do / : no grupo do robô, os comandos dele; nos outros grupos, só o /brutos."""
        self.tg.set_commands([
            ('relatorio', 'Resumo de hoje (ou /relatorio 10/10 para outro dia)'),
            ('painel', 'Painel da operação no Shopee Vídeo (sai sozinho todo dia às 8h)'),
            ('estudo', 'Levantamento do Shopee Vídeo agora (o automático vem a cada 3 dias)'),
            ('montar', '📦 Pack: monta agora os vídeos recebidos (senão monta sozinho em 90 s)'),
            ('fila', 'Mostra o que o robô está fazendo e o que está na fila'),
            ('packs', 'Packs dos últimos 15 dias: produto e onde está cada vídeo (o que ficou sem criar)'),
            ('retidos', 'Prévia dos vídeos retidos pelo erro 429 da OpenAI, com botão para reprocessar na ordem'),
            ('prioridade', 'Campanha: /prioridade Lumiss, Principia — lista os produtos e passa na frente na Agenda'),
            ('posteitudo', 'Marca de uma vez como postados os vídeos da Agenda (pede confirmação)'),
            ('contas', 'Contas do Shopee Vídeo e em qual celular cada uma usa a LiA'),
            ('conta', 'Guarda/atualiza uma conta: /conta usuario | aparelho | observação'),
            ('refazer', 'Refaz os vídeos que deram erro (conexão/erro inesperado) nas últimas 48 h'),
            ('postei', 'Registra vídeos postados fora do robô, ex.: /postei 12 04/11'),
            ('historico', 'Histórico da conta no Shopee Vídeo (marcos, punições, levantamentos)'),
            ('nota', 'Guarda um marco no histórico, ex.: /nota levei punição no vídeo X'),
            ('vencedores', 'Vídeos que mais vendem: qual fixar e de quais fazer mais versões'),
            ('vendas', 'Vendas do Shopee Vídeo: 7 dias (/vendas hoje, /vendas 30, /vendas todas)'),
            ('sugestoes', 'Ideias agora (ou só uma parte: /sugestoes moveis, eletro, casa, beleza, natal, moda, pet)'),
            ('verificarlia', 'Confere na LiA se algum vídeo ficou sem publicar'),
            ('pausar', 'Pausa as postagens (ex.: /pausar 25/10 18:30, ou até /retomar)'),
            ('retomar', 'Retoma as postagens e refaz os horários da Agenda'),
            ('validaragenda', 'Valida produto × vídeo de todos os posts da Agenda'),
            ('agenda', 'Resumo da Agenda em ordem de horário (o que precisa de você)'),
            ('reorganizar', 'Refaz os horários da Agenda e limpa as mensagens dos vídeos já postados'),
            ('limparagenda', 'Tira da Agenda as mensagens de vídeos já postados/descartados'),
            ('datafeed', 'Baixa agora o datafeed da Shopee (histórico das vendas do mês)'),
            ('comandosideias', 'Fixa de novo em 💡 Ideias a mensagem com os comandos das ideias'),
            ('linksideias', 'Links das ideias para o app da LiA: /linksideias, /linksideias 25/10 ou /linksideias 40'),
            ('cookies', 'Login da Shopee: mande junto o arquivo exportado (em Envios)'),
            ('extensao', 'Extensão do Chrome que manda as avaliações dos produtos para os prompts'),
        ], {'type': 'chat', 'chat_id': self.tg.chat_id})
        self.tg.set_commands([
            ('brutos', 'Conecta este tópico: vídeos novos vão para Envios'),
        ], {'type': 'all_group_chats'})

    def resume_after_restart(self):
        """Retoma o que estava em andamento quando o robô foi reiniciado (ex.: por uma atualização)."""
        self.pending = json.loads(self.db.get_meta('videos_sem_link', '[]'))
        jobs = self.db.video_jobs()
        for j in jobs:
            self.submit(('video', j['msg_id'], j['file_id'], j['link'], j['text'], bool(j['trust'])))
        for rec in self.pack_history():   # pack que estava na fila (ou montando) quando o robô reiniciou
            if rec.get('status') in ('na fila', 'montando') and not any(v.get('path') for v in rec.get('videos', [])):
                self.submit(('pack', rec['estado']))
        stuck = self.db.with_status('agendando')
        for post in stuck:
            self.submit(('approve', post['id']))
        if jobs or stuck:
            logger.info(f"Retomando depois do reinício: {len(jobs)} vídeo(s) na fila, {len(stuck)} agendamento(s)")

    def run(self):
        self.register_commands()
        try:
            self.refresh_ideas_help()
        except Exception as e:
            logger.warning(f"Não fixei os comandos em Ideias: {e}")
        if PACK and self.db.get_meta('pack_ajuda') != '3':
            try:
                self.tg.pin(self.tg.send_text(PACK, (
                    "📦 <b>Pack de vídeos</b>\n\n1. Encaminhe para cá o <b>link do produto</b> do pack. Eu procuro o "
                    "<b>mesmo produto em outras lojas</b> (conferido pelas fotos) e mostro as comissões: você toca na "
                    "loja que quer divulgar.\n"
                    "2. Encaminhe os <b>vídeos</b> (~8 s) e as <b>vinhetas</b> (~4 s) desse produto, em qualquer "
                    "ordem. As imagens podem vir junto: eu ignoro.\n3. Eu junto cada vídeo com a vinheta de "
                    "<b>outro</b> vídeo (sorteio), alternando a vinheta antes e depois, para os seus ficarem "
                    "diferentes dos de quem comprou o mesmo pack.\n4. Cada vídeo montado passa pela conferência com "
                    "o anúncio e chega em ✅ Editados, como os do 📥 Envios.\n\nMonto sozinho 90 s depois do último "
                    "vídeo, ou na hora com /montar. Um produto por vez: mande o próximo link depois.\n\n"
                    "Na mensagem \"Montei X vídeo(s)\" vai o nome do produto. Para conferir se todos os vídeos "
                    "dos packs chegaram em Editados (e montar de novo o que sumiu): /packs")))
                self.db.set_meta('pack_ajuda', '3')
            except Exception as e:
                logger.warning(f"Não fixei a ajuda do Pack: {e}")
        self.resume_after_restart()
        self.submit(('resubid_agenda',))
        if self.db.get_meta('agenda_lotes') != '3':   # uma vez: a agenda passa para os horários da audiência (20/dia)
            self.db.set_meta('agenda_lotes', '3')
            self.submit(('replan', AGENDA))
        grade = ','.join(f'{h}:{n}' for h, n in scheduler.SLOTS)
        if self.db.get_meta('agenda_grade') != grade:   # grade nova (22/12: 30/dia): avisa, sem mexer no que já está agendado
            antiga = self.db.get_meta('agenda_grade') or scheduler.OLD_DEFAULT_SLOTS
            self.db.set_meta('agenda_grade', grade)
            agendados = len([p for p in self.db.scheduled() if p['scheduled_at']])
            self.tg.send_text(AGENDA, f"🗓️ <b>Grade da Agenda atualizada</b>\nAntes: {html.escape(antiga)}\nAgora: "
                                      f"{', '.join(f'{h}h:{n}' for h, n in scheduler.SLOTS)} · "
                                      f"<b>{scheduler.POSTS_PER_DAY} por dia</b>\nOs {agendados} vídeo(s) já agendados "
                                      "continuam nos horários deles (nada foi reagendado). A grade nova vale para os que "
                                      "você aprovar a partir de agora; /reorganizar redistribui todos, se quiser.")
        if self.lia and self.db.get_meta('lia_retro_feito') != '2':   # uma vez: acerta os vídeos antigos
            self.db.set_meta('lia_retro_feito', '2')
            self.submit(('lia_retro',))
        self.recover_lia()
        if os.getenv('AVALIACOES_CHAVE'):
            try:
                reviews.serve(self.db, os.environ['AVALIACOES_CHAVE'])
            except OSError as e:
                logger.error(f"Não consegui abrir a porta das avaliações ({reviews.PORT}): {e}")
        for name, jobs in self.queues.items():
            for _ in range(VIDEO_WORKERS if name == 'video' else 1):
                threading.Thread(target=self.worker, args=(jobs,), daemon=True).start()
        logger.info(f"LiA: {'ligada (' + self.lia_when + ')' if self.lia else 'desligada'}")
        offset = int(self.db.get_meta('offset', '0'))
        logger.info("Robô do Shopee Video ligado")
        while True:
            try:
                for update in self.tg.get_updates(offset, timeout=20):
                    offset = update['update_id'] + 1
                    self.db.set_meta('offset', str(offset))
                    try:
                        self.handle(update)
                    except Exception:
                        logger.exception("Falha ao tratar update")
                self.tick()
                self.refresh_pending()
                self.refresh_agenda_summary()
                self.daily_report()
                self.watch_sales()
                self.daily_winners()
                self.periodic_study()
                self.daily_panel()
                self.daily_ideas()
                self.daily_datafeed()
                self.insights_reminder()
                if self.lia and time.time() - self.lia_checked > LIA_CHECK_SECONDS:
                    self.lia_checked = time.time()
                    self.submit(('lia_check',))
            except requests.RequestException as e:
                logger.warning(f"Telegram sem resposta ({e.__class__.__name__}); tentando de novo")
                time.sleep(5)
            except Exception:
                logger.exception("Falha no loop principal")
                time.sleep(5)


if __name__ == '__main__':
    Bot().run()
