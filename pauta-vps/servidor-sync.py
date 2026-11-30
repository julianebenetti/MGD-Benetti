#!/usr/bin/env python3
"""
Servidor de sincronização da agenda (Minha Pauta). Guarda o estado da agenda num arquivo, para o celular, o tablet e o notebook mostrarem o mesmo.
Só biblioteca padrão. Escuta apenas em 127.0.0.1: o nginx (com a senha da agenda) é quem fica na frente.

  GET  /estado  -> {"versao": N, "estado": {...} | null, "atualizado": "..."}
  PUT  /estado  -> corpo {"versao_base": N, "estado": {...}}; grava se versao_base == versão atual (senão 409 com o estado atual)
"""
import json, os, tempfile, threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DIR = Path(os.environ.get("PAUTA_DADOS", "/opt/minha-pauta-dados"))
PORTA = int(os.environ.get("PAUTA_PORTA", "8791"))
MAX_BYTES = 2 * 1024 * 1024
ARQ = DIR / "estado.json"
TRAVA = threading.Lock()


def ler():
    try:
        d = json.loads(ARQ.read_text(encoding="utf-8"))
        if isinstance(d, dict) and "versao" in d:
            return d
    except (OSError, ValueError):
        pass
    return {"versao": 0, "estado": None, "atualizado": None}


def gravar(d):
    DIR.mkdir(parents=True, exist_ok=True)
    if ARQ.exists():  # guarda as 10 últimas versões, para poder voltar atrás
        try:
            (DIR / f"estado.json.bak{d['versao'] % 10}").write_bytes(ARQ.read_bytes())
        except OSError:
            pass
    fd, tmp = tempfile.mkstemp(dir=DIR, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(tmp, ARQ)


def estado_valido(e):
    return isinstance(e, dict) and isinstance(e.get("acts"), list) and isinstance(e.get("done"), dict)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, codigo, obj):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.split("?")[0].rstrip("/").endswith("/estado") or self.path.split("?")[0] == "/estado":
            return self._json(200, ler())
        if self.path.split("?")[0] == "/saude":
            return self._json(200, {"ok": True})
        self._json(404, {"erro": "não encontrado"})

    def do_PUT(self):
        if not (self.path.split("?")[0].rstrip("/").endswith("/estado")):
            return self._json(404, {"erro": "não encontrado"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if n <= 0 or n > MAX_BYTES:
            return self._json(413, {"erro": "corpo vazio ou grande demais"})
        try:
            corpo = json.loads(self.rfile.read(n).decode("utf-8"))
            base, estado = corpo["versao_base"], corpo["estado"]
            assert isinstance(base, int)
        except Exception:
            return self._json(400, {"erro": "corpo inválido"})
        if not estado_valido(estado):
            return self._json(400, {"erro": "estado inválido"})
        with TRAVA:
            atual = ler()
            if base != atual["versao"]:
                return self._json(409, atual)
            novo = {"versao": atual["versao"] + 1, "estado": estado, "atualizado": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            gravar(novo)
        self._json(200, {"versao": novo["versao"], "atualizado": novo["atualizado"]})


if __name__ == "__main__":
    DIR.mkdir(parents=True, exist_ok=True)
    print(f"Sincronização da agenda em http://127.0.0.1:{PORTA} · dados em {DIR}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORTA), H).serve_forever()
