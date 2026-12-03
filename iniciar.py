#!/usr/bin/env python3
"""Inicia o Unichat em http://localhost:8000 com o Client ID do Google já aplicado.

Uso:
    python3 iniciar.py                     # pergunta o Client ID na primeira vez e lembra
    python3 iniciar.py --client-id XXXX.apps.googleusercontent.com
    python3 iniciar.py --porta 8000
    python3 iniciar.py --sem-google        # só login com usuário e senha

Deixe este arquivo na mesma pasta do personas.html.
No Google Cloud, autorize exatamente a origem http://localhost:PORTA
(a mesma porta que você usar aqui).
"""
import argparse, json, re, sys, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
HTML = AQUI / "personas.html"
SALVO = AQUI / "google_client_id.txt"
FBFILE = AQUI / "firebase_config.json"  # config do Firebase (login sem senha), opcional

ap = argparse.ArgumentParser()
ap.add_argument("--client-id")
ap.add_argument("--porta", type=int, default=8000)
ap.add_argument("--sem-google", action="store_true")
a = ap.parse_args()

if not HTML.exists():
    sys.exit(f"Não achei {HTML.name} na mesma pasta do script.")

cid = ""
if not a.sem_google:
    cid = (a.client_id or (SALVO.read_text().strip() if SALVO.exists() else "")).strip()
    if not cid:
        cid = input("Cole o Client ID do Google (Enter para pular): ").strip()
    if cid:
        if not cid.endswith(".apps.googleusercontent.com"):
            sys.exit("Esse Client ID não parece válido (deve terminar em .apps.googleusercontent.com).")
        SALVO.write_text(cid)

fbcfg = ""
if FBFILE.exists():
    try:
        fbcfg = json.dumps(json.loads(FBFILE.read_text(encoding='utf-8')))
    except ValueError:
        sys.exit('firebase_config.json não é um JSON válido.')


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] not in ("/", "/personas.html", "/index.html"):
            self.send_error(404)
            return
        s = HTML.read_text(encoding="utf-8")
        s = re.sub(r"const GOOGLE_CLIENT_ID='[^']*';", lambda m: f"const GOOGLE_CLIENT_ID='{cid}';", s, count=1)
        if fbcfg:
            s = s.replace('const FIREBASE_CONFIG=null;', f'const FIREBASE_CONFIG={fbcfg};', 1)
        b = s.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        # necessário para o popup/botão do Google funcionar
        self.send_header("Cross-Origin-Opener-Policy", "same-origin-allow-popups")
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *x):
        pass


url = f"http://localhost:{a.porta}"
try:
    srv = ThreadingHTTPServer(("127.0.0.1", a.porta), H)
except OSError:
    sys.exit(f"A porta {a.porta} está ocupada. Tente --porta 8001 (e autorize essa origem no Google).")
print(f"Unichat rodando em {url}  (Ctrl+C para parar)")
print("Google:", "ativado" if cid else "desativado")
print("Link por e-mail (Firebase):", "ativado" if fbcfg else "desativado")
webbrowser.open(url)
try:
    srv.serve_forever()
except KeyboardInterrupt:
    print("\nEncerrado.")
