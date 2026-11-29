"""Bot do Telegram: vídeo (ou fotos) -> sugere texto -> devolve a capa no padrão 'Achei na Shopee'.

Entrada:
  - vídeo: o fundo é um frame do vídeo (botão "Outro frame" troca)
  - fotos (várias na mesma mensagem): a PRIMEIRA é o fundo; as demais são prints da Shopee (contexto)
Para escrever o texto você mesma: mande 3 linhas (faixa / gancho / complemento).
Qualquer outra mensagem de texto vira correção sobre o produto e gera novas sugestões.

Funciona em conversa privada OU em grupo com tópicos (fórum): responde sempre no mesmo tópico em que a
mensagem chegou. Se CAPA_THREAD_ID estiver definido, só atua nesse tópico (ignora os demais).
"""
import logging, os, subprocess, sys, tempfile, time
from pathlib import Path
import requests
from PIL import Image
import cover, headlines

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}"
ALLOWED = {int(x) for x in os.environ.get("ALLOWED_CHAT_IDS", "").split(",") if x.strip()}
ONLY_THREAD = int(os.environ["CAPA_THREAD_ID"]) if os.environ.get("CAPA_THREAD_ID", "").strip() else None
COVER_SCRIPT = os.environ.get("CAPA_COVER_SCRIPT", "/opt/central-post/scripts/make_cover.py")  # gerador oficial da Central Post
log = logging.getLogger("capa-bot")
sessions: dict[int, dict] = {}   # (chat, tópico) -> {bg, frames, context, options, caption, work}
pending: dict[int, dict] = {}    # (chat, tópico) -> álbum de fotos sendo recebido


def call(method, **kw):
    r = requests.post(f"{API}/{method}", timeout=70, **kw)
    r.raise_for_status()
    return r.json()["result"]


def thread_of(m):
    """Id do tópico (só em grupos-fórum; o tópico 'General' e chats comuns não têm)."""
    return m.get("message_thread_id") if m.get("is_topic_message") else None


def say(ctx, text, **kw):
    """ctx = (chat_id, tópico|None)"""
    chat, th = ctx
    extra = {"message_thread_id": th} if th else {}
    return call("sendMessage", json={"chat_id": chat, "text": text, **extra, **kw})


def download(file_id: str, dest: Path):
    info = call("getFile", json={"file_id": file_id})
    dest.write_bytes(requests.get(f"https://api.telegram.org/file/bot{TOKEN}/{info['file_path']}", timeout=300).content)


def keyboard(s, with_frame):
    kb = [[{"text": f"{o['badge']} · {o['linha3']} · {o['linha4']}"[:60], "callback_data": f"h{i}"}]
          for i, o in enumerate(s["options"])]
    row = [{"text": "🔄 Outras opções", "callback_data": "more"}]
    if with_frame:
        row.append({"text": "🖼 Outro frame", "callback_data": "frame"})
    return {"inline_keyboard": kb + [row]}


def offer(chat, with_frame, correcao=""):
    s = sessions[chat]
    try:
        data = headlines.suggest(s["images_for_ai"], s.get("caption", ""), correcao)
    except Exception as e:
        log.warning("sugestão automática falhou: %s", type(e).__name__)
        s["options"] = []
        extra = {"reply_markup": {"inline_keyboard": [[{"text": "🖼 Outro frame", "callback_data": "frame"}]]}} if with_frame else {}
        return say(chat, "Não consegui sugerir o texto automaticamente. Mande 3 linhas com o seu texto:\n"
                         "1ª faixa (nome do produto)\n2ª gancho\n3ª complemento", **extra)
    s["options"] = data["opcoes"]
    if data.get("inconsistente"):
        say(chat, f"⚠️ As imagens não parecem ser do mesmo produto: {data.get('aviso', '')}\n"
                  "Se quiser, me diga qual é o produto certo que eu ajusto.")
    lines = "\n".join(f"{i + 1}. {o['badge']} → {o['linha3']} / {o['linha4']}" for i, o in enumerate(s["options"]))
    say(chat, f"Produto: {data.get('produto', '?')}\n\n{lines}\n\nEscolha uma opção, ou mande 3 linhas "
              "(faixa / gancho / complemento) com o seu texto.", reply_markup=keyboard(s, with_frame))


def on_video(msg):
    chat = (msg["chat"]["id"], thread_of(msg))
    v = msg.get("video") or msg.get("document")
    if v.get("file_size", 0) > 20 * 1024 * 1024:
        return say(chat, "Esse vídeo passa de 20 MB (limite do Telegram para bots). Mande uma versão menor.")
    say(chat, "Recebi! Lendo o vídeo... ⏳")
    work = Path(tempfile.mkdtemp(prefix="capa_"))
    video = work / "video.mp4"
    download(v["file_id"], video)
    frames = cover.extract_frames(video)
    sessions[chat] = {"work": work, "frames": frames, "frame_i": 1, "bg": frames[1],
                      "images_for_ai": frames[:3], "caption": msg.get("caption", "")}
    offer(chat, with_frame=True)


def flush_album(chat):
    a = pending.pop(chat)
    work = Path(tempfile.mkdtemp(prefix="capa_"))
    paths = []
    for i, fid in enumerate(a["file_ids"]):
        p = work / f"img{i}.jpg"
        download(fid, p)
        paths.append(p)
    sessions[chat] = {"work": work, "bg": paths[0], "images_for_ai": paths, "caption": a["caption"]}
    say(chat, f"Recebi {len(paths)} imagem(ns): a primeira é o fundo. Montando o texto... ⏳")
    offer(chat, with_frame=False)


def on_photo(msg):
    chat = (msg["chat"]["id"], thread_of(msg))
    a = pending.setdefault(chat, {"file_ids": [], "caption": "", "ts": 0})
    a["file_ids"].append(msg["photo"][-1]["file_id"])   # maior resolução
    a["caption"] = a["caption"] or msg.get("caption", "")
    a["ts"] = time.time()


def make_cover(chat, o):
    s = sessions.get(chat)
    if not s:
        return say(chat, "Me mande um vídeo ou as fotos do produto primeiro 🙂")
    out = s["work"] / "capa.png"
    done = False
    if os.path.exists(COVER_SCRIPT):
        try:
            bg = s["work"] / "fundo.jpg"
            cover.cover_fit(Image.open(s["bg"])).save(bg, quality=95)
            subprocess.run([sys.executable, COVER_SCRIPT, "--bg", str(bg), "--badge", o["badge"],
                            "--line3", o["linha3"], "--line4", o["linha4"], "--out", str(out)],
                           check=True, capture_output=True, timeout=60)
            done = out.exists()
        except Exception as e:
            log.warning("gerador oficial falhou (%s), usando o interno", type(e).__name__)
    if not done:
        cover.compose(Image.open(s["bg"]), o["badge"], o["linha3"], o["linha4"]).save(out)
    with open(out, "rb") as f:
        data = {"chat_id": chat[0], "caption": f"{o['badge']} · {o['linha3']} · {o['linha4']}"}
        if chat[1]:
            data["message_thread_id"] = chat[1]
        call("sendDocument", data=data, files={"document": f})


def on_callback(cb):
    chat = (cb["message"]["chat"]["id"], thread_of(cb["message"]))
    call("answerCallbackQuery", json={"callback_query_id": cb["id"]})
    s = sessions.get(chat)
    if not s:
        return say(chat, "Me mande um vídeo ou as fotos do produto primeiro 🙂")
    d = cb["data"]
    if d == "more":
        return offer(chat, with_frame="frames" in s)
    if d == "frame":
        s["frame_i"] = (s["frame_i"] + 1) % len(s["frames"])
        s["bg"] = s["frames"][s["frame_i"]]
        return say(chat, f"Fundo trocado para o frame {s['frame_i'] + 1}/{len(s['frames'])}. "
                         "Escolha o texto de novo para gerar.", reply_markup=keyboard(s, True))
    if not s.get("options"):
        return say(chat, "Mande as 3 linhas com o seu texto (faixa / gancho / complemento).")
    make_cover(chat, s["options"][int(d[1:])])


def on_text(msg):
    chat, text = (msg["chat"]["id"], thread_of(msg)), msg["text"].strip()
    cmd = text.split()[0].split("@")[0].lower()
    if cmd in ("/start", "/id"):
        return say(chat, "Oi! Me mande o vídeo do Reels (ou as fotos do produto: a 1ª é o fundo, as outras são "
                         f"prints da Shopee) que eu monto a capa.\n(chat id: {chat[0]} · tópico: {chat[1] or 'nenhum'})")
    if chat not in sessions:
        return say(chat, "Me mande um vídeo ou as fotos do produto primeiro 🙂")
    parts = [p.strip() for p in text.splitlines() if p.strip()]
    if len(parts) == 3:                                   # texto próprio: faixa / gancho / complemento
        return make_cover(chat, {"badge": parts[0], "linha3": parts[1], "linha4": parts[2]})
    say(chat, "Entendi, ajustando as sugestões... ⏳")      # correção sobre o produto
    offer(chat, with_frame="frames" in sessions[chat], correcao=text)


def handle(u):
    m = u.get("message") or (u.get("callback_query") or {}).get("message")
    if not m:
        return
    chat = m["chat"]["id"]
    log.info("recebido: chat=%s tópico=%s é_tópico=%s tipo=%s", chat, m.get("message_thread_id"),
             m.get("is_topic_message"), "vídeo" if m.get("video") else "foto" if m.get("photo") else "texto" if m.get("text") else "outro")
    if (m.get("text") or "").split("@")[0].strip().lower() == "/id":     # descobrir ids: sempre responde
        return on_text(m)
    if ALLOWED and chat not in ALLOWED:
        return log.warning("chat não autorizado: %s", chat)
    if ONLY_THREAD and thread_of(m) != ONLY_THREAD:
        return                                                          # outro tópico: não é comigo
    if (m.get("from") or {}).get("is_bot"):
        return
    if "callback_query" in u:
        return on_callback(u["callback_query"])
    msg = u["message"]
    if msg.get("video") or (msg.get("document") or {}).get("mime_type", "").startswith("video/"):
        on_video(msg)
    elif msg.get("photo"):
        on_photo(msg)
    elif msg.get("text"):
        on_text(msg)


def main():
    logging.basicConfig(level=logging.INFO)
    offset = None
    while True:
        try:
            for u in call("getUpdates", json={"offset": offset, "timeout": 3,
                                              "allowed_updates": ["message", "callback_query"]}):
                offset = u["update_id"] + 1
                try:
                    handle(u)
                except Exception:
                    log.exception("erro processando update")
                    m = u.get("message") or u["callback_query"]["message"]
                    say((m["chat"]["id"], thread_of(m)), "Deu erro ao processar 😕 Tente de novo.")
            for chat in [c for c, a in pending.items() if time.time() - a["ts"] > 2]:  # álbum completo
                try:
                    flush_album(chat)
                except Exception:
                    log.exception("erro no álbum")
                    pending.pop(chat, None)
                    say(chat, "Deu erro ao processar as fotos 😕 Tente de novo.")
        except requests.RequestException as e:
            r = getattr(e, "response", None)   # não imprime a URL (ela contém o token do bot)
            log.warning("erro com o Telegram: %s %s", type(e).__name__,
                        f"{r.status_code} {r.text[:300]}" if r is not None else "")
            time.sleep(5)


if __name__ == "__main__":
    main()
