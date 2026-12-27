# -*- coding: utf-8 -*-
"""
Deck Web — agente local.

Serve o painel (PWA) na rede local, faz a ponte com o OBS
(obs-websocket v5), controla mídia/volume do Windows e toca a
soundboard. (O Loki saiu do Deck por decisão de projeto em 2026-12-26:
o deck é só OBS/Twitch + Spotify. O módulo loki.py ficou no repo,
sem uso.)

Segurança:
- o painel só obedece a aparelhos PAREADOS (código de 6 dígitos de
  uso único, válido por 5 min, com limite de tentativas);
- o token do aparelho fica guardado como hash SHA-256 em
  aparelhos.json; dá pra listar e revogar a qualquer momento;
- a página /parear (QR + código) só abre no próprio PC (localhost);
- nada disso abre porta no roteador: é só rede local.

Uso: python agent.py   (ou pelo "Iniciar Deck Web.bat")
"""
import hashlib
import json
import math
import os
import re
import secrets
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config as cfgmod
import mediawin
import qr
import spotify as spotifymod
import twitch as twitchmod
from obs import OBSManager

BASE_DIR = cfgmod.BASE_DIR
PANEL_DIR = os.path.join(BASE_DIR, "panel")
DEVICES_PATH = os.path.join(BASE_DIR, "aparelhos.json")

CFG = cfgmod.carregar()
PORT = int(CFG.get("porta", 8765))

# ------------------------------------------------------------------ pareamento
class Pairing:
    """Código de 6 dígitos rotativo + tokens de aparelhos."""

    def __init__(self):
        self.lock = threading.RLock()  # pair() chama new_code() com o lock segurado
        self.code = None
        self.code_expires = 0.0
        self.code_attempts = 0
        self.devices = self._load()
        self.new_code()

    def _load(self):
        try:
            with open(DEVICES_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def _save(self):
        with open(DEVICES_PATH, "w", encoding="utf-8") as f:
            json.dump(self.devices, f, indent=2, ensure_ascii=False)

    def new_code(self):
        with self.lock:
            self.code = "%06d" % secrets.randbelow(1000000)
            self.code_expires = time.time() + 5 * 60
            self.code_attempts = 0
            return self.code

    def code_valid(self):
        with self.lock:
            return self.code and time.time() < self.code_expires

    def pair(self, code, nome):
        with self.lock:
            if not self.code or time.time() >= self.code_expires:
                return None, "código expirado — gere outro no PC"
            self.code_attempts += 1
            if self.code_attempts > 5:
                self.new_code()
                return None, "muitas tentativas — código novo gerado no PC"
            if not secrets.compare_digest(str(code).strip(), self.code):
                return None, "código errado"
            token = secrets.token_urlsafe(32)
            dev = {
                "id": secrets.token_hex(4),
                "nome": (nome or "Celular").strip()[:40] or "Celular",
                "hash": hashlib.sha256(token.encode()).hexdigest(),
                "criado_em": time.strftime("%Y-%m-%d %H:%M"),
            }
            self.devices.append(dev)
            self._save()
            self.new_code()  # código é de uso único
            return token, ""

    def check(self, token):
        if not token:
            return None
        h = hashlib.sha256(token.encode()).hexdigest()
        for dev in self.devices:
            if secrets.compare_digest(dev["hash"], h):
                return dev
        return None

    def revoke(self, dev_id):
        with self.lock:
            antes = len(self.devices)
            self.devices = [d for d in self.devices if d["id"] != dev_id]
            self._save()
            return len(self.devices) != antes

    def list_public(self):
        return [{"id": d["id"], "nome": d["nome"], "criado_em": d["criado_em"]}
                for d in self.devices]


PAIRING = Pairing()
OBS = OBSManager(CFG)
TWITCH = twitchmod.TwitchClient(CFG, BASE_DIR)
SPOTIFY = spotifymod.SpotifyClient(CFG, salvar=lambda: cfgmod.salvar(CFG))
ALERTAS = {"mutado": False}  # estado local quando não há fonte de alertas no OBS


# ------------------------------------------------------------------ utilidades
def lan_ips():
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ips.append(s.getsockname()[0])
        s.close()
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips and not ip.startswith("127."):
                ips.append(ip)
    except Exception:
        pass
    return ips or ["127.0.0.1"]


def _ip_tailscale(ip):
    # O Tailscale usa a faixa 100.64.0.0/10 nos endereços dos aparelhos.
    try:
        partes = [int(x) for x in ip.split(".")]
        return len(partes) == 4 and partes[0] == 100 and 64 <= partes[1] <= 127
    except Exception:
        return False


def panel_url():
    host = (CFG.get("endereco_painel") or "").strip()
    if not host:
        ips = lan_ips()
        # O celular NÃO está na mesma rede local do PC (o PC fica
        # atrás do Omada e o celular entra pelo Tailscale): o QR tem que
        # apontar pro IP do Tailscale, não pro IP da rede local.
        host = next((ip for ip in ips if _ip_tailscale(ip)), ips[0])
    return "http://%s:%d/" % (host, PORT)


def _db_para_pct(db):
    if db is None:
        return 0
    # -60 dB -> 0%, 0 dB -> 100% (escala simples e previsível)
    return max(0, min(100, round((db + 60) / 60 * 100)))


def _pct_para_db(pct):
    return max(-60.0, min(0.0, pct / 100.0 * 60 - 60))


_SPOTIFY_LINK_RE = re.compile(
    r"open\.spotify\.com/(?:intl-[a-zA-Z-]+/)?"
    r"(playlist|album|track|artist)/([A-Za-z0-9]+)")


def _spotify_uri(valor):
    """Aceita a URI (spotify:playlist:…) ou o link open.spotify.com e
    devolve a URI. Devolve "" se não reconhecer o valor."""
    v = (valor or "").strip()
    if v.startswith("spotify:"):
        return v
    m = _SPOTIFY_LINK_RE.search(v)
    if m:
        return "spotify:%s:%s" % (m.group(1), m.group(2))
    return ""


def playlists_cfg():
    """Playlists válidas do config: [{"nome": ..., "uri": ...}] —
    entradas sem nome ou sem URI/link reconhecível são ignoradas."""
    out = []
    for item in CFG.get("playlists", []) or []:
        if not isinstance(item, dict):
            continue
        nome = (item.get("nome") or "").strip()
        uri = _spotify_uri(item.get("uri", ""))
        if nome and uri:
            out.append({"nome": nome, "uri": uri})
    return out


def estado_geral():
    snap = OBS.snapshot()
    inputs = snap.get("inputs", {})
    fontes = CFG.get("fontes", {})

    mic_nome = OBS.nome_microfone()
    mic = inputs.get(mic_nome, {}) if mic_nome else {}
    d_nome = fontes.get("discord", "Bate Papo")
    discord = inputs.get(d_nome, {})
    a_nome = fontes.get("alertas") or ""
    alertas_in = inputs.get(a_nome, {}) if a_nome else {}

    sons = mediawin.listar_sons(CFG.get("sons_pasta", ""))
    sp = mediawin.spotify_estado()
    vol = mediawin.get_system_volume()

    # Spotify pela API (quando a conta está conectada): o estado de
    # reprodução vem da CONTA — faixa/tocando/aleatório funcionam até
    # com o Spotify fechado na bandeja, e as playlists são as da
    # biblioteca de verdade. Sem API (ou com ela falhando), vale o
    # retrato local de sempre (janela/UIA/teclas) e a lista do config.
    sp_api = SPOTIFY.estado()
    sp_via_api = bool(sp_api.get("respondeu"))
    if sp_via_api:
        pls_api = []
        try:
            pls_api = [{"id": p["id"], "nome": p["nome"], "uri": p["uri"]}
                       for p in SPOTIFY.playlists()]
        except spotifymod.SpotifyErro:
            pls_api = []
        playlists_estado = pls_api or [
            {"id": "", "nome": p["nome"], "uri": p["uri"]}
            for p in playlists_cfg()]
    else:
        playlists_estado = [
            {"id": "", "nome": p["nome"], "uri": p["uri"]}
            for p in playlists_cfg()]

    return {
        "obs": {
            "conectado": snap["conectado"],
            "senha_pendente": snap["senha_pendente"],
            "erro": snap["erro"],
        },
        "live": {
            "ativa": snap["live"],
            "segundos": int(snap["live_ms"] / 1000) if snap["live"] else 0,
            "cena_atual": snap["cena_atual"],
        },
        "cenas": snap["cenas"],
        "mic": {
            "nome": mic_nome,
            "mutado": mic.get("muted"),
            "volume_pct": _db_para_pct(mic.get("volume_db")),
            "nivel_db": mic.get("nivel_db", -60.0),
        },
        "discord": {
            "nome": d_nome,
            "mutado": discord.get("muted"),
            "volume_pct": _db_para_pct(discord.get("volume_db")),
            "nivel_db": discord.get("nivel_db", -60.0),
        },
        "camera": {"ligada": snap.get("camera_ligada")},
        "alertas": {
            "mutado": (alertas_in.get("muted") if a_nome else ALERTAS["mutado"]),
            "via_obs": bool(a_nome),
        },
        "spotify": {
            "volume": vol,
            "aberto": sp["aberto"],
            # via API, faixa/tocando/aleatorio vêm da conta (bandeja ok);
            # sem API, é o retrato local (None = ninguém sabe, sem chute)
            "faixa": (sp_api["faixa"] if sp_via_api else sp["faixa"]),
            "tocando": (sp_api["tocando"] if sp_via_api else sp["tocando"]),
            "aleatorio": (sp_api["aleatorio"] if sp_via_api
                          else sp["aleatorio"]),
            "na_bandeja": (False if sp_via_api else sp["na_bandeja"]),
            "conectada": SPOTIFY.conectada(),
            "via_api": sp_via_api,
            "playlists": playlists_estado,
        },
        "sons": sons,
        "twitch": TWITCH.estado(),
        "aparelhos": len(PAIRING.devices),
    }


# ------------------------------------------------------------------ comandos
def executar_comando(cmd, args):
    """Lista FECHADA de comandos. Retorna (ok, mensagem)."""
    args = args or {}
    fontes = CFG.get("fontes", {})
    snap = OBS.snapshot()
    inputs = snap.get("inputs", {})

    if cmd == "stream.start":
        OBS.client.start_stream()
        return True, "live iniciada"
    if cmd == "stream.stop":
        OBS.client.stop_stream()
        return True, "live encerrada"
    if cmd == "scene.set":
        nome = args.get("nome", "")
        if nome not in snap["cenas"]:
            return False, "cena não existe no OBS"
        OBS.client.set_scene(nome)
        return True, "cena: %s" % nome
    if cmd == "mic.toggle":
        nome = OBS.nome_microfone()
        if not nome:
            return False, "microfone não encontrado no OBS"
        mut = OBS.client.toggle_input_mute(nome)
        OBS.registrar_mute(nome, mut)
        return True, "microfone %s" % ("mutado" if mut else "ligado")
    if cmd == "mic.volume":
        nome = OBS.nome_microfone()
        if not nome:
            return False, "microfone não encontrado no OBS"
        OBS.client.set_input_volume_db(nome, _pct_para_db(float(args.get("pct", 50))))
        return True, "volume do microfone ajustado"
    if cmd == "discord.toggle":
        nome = fontes.get("discord", "Bate Papo")
        if nome not in inputs:
            return False, "fonte '%s' não encontrada no OBS" % nome
        mut = OBS.client.toggle_input_mute(nome)
        OBS.registrar_mute(nome, mut)
        return True, "áudio do Discord %s" % ("BLOQUEADO na live" if mut else "LIBERADO na live")
    if cmd == "discord.volume":
        nome = fontes.get("discord", "Bate Papo")
        if nome not in inputs:
            return False, "fonte '%s' não encontrada no OBS" % nome
        OBS.client.set_input_volume_db(nome, _pct_para_db(float(args.get("pct", 50))))
        return True, "volume do Discord ajustado"
    if cmd == "camera.toggle":
        ligada = OBS.toggle_camera()
        return True, "câmera %s" % ("ligada" if ligada else "desligada")
    if cmd == "alerts.toggle":
        nome = fontes.get("alertas") or ""
        if nome and nome in inputs:
            mut = OBS.client.toggle_input_mute(nome)
            OBS.registrar_mute(nome, mut)
            return True, "alertas %s" % ("mutados" if mut else "ligados")
        ALERTAS["mutado"] = not ALERTAS["mutado"]
        return True, "alertas %s (só no painel — configure a fonte no config.json)" % (
            "mutados" if ALERTAS["mutado"] else "ligados")
    if cmd == "alert.test":
        if ALERTAS["mutado"]:
            return False, "alertas estão mutados"
        # Sem integração com Streamlabs: o teste toca um som local, se houver.
        pasta = CFG.get("sons_pasta", "")
        for nome in mediawin.listar_sons(pasta):
            if "alerta" in nome.lower():
                ok, err = mediawin.tocar_som(pasta, nome)
                return (True, "alerta de teste tocando") if ok else (False, err)
        return False, "teste de alerta indisponível (sem som 'alerta' na pasta de sons)"
    if cmd == "clip.save":
        OBS.client.save_replay_buffer()
        return True, "clipe salvo (buffer de replay do OBS)"
    if cmd in ("media.playpause", "media.next", "media.prev"):
        acao = {"media.playpause": "play_pause", "media.next": "next",
                "media.prev": "prev"}[cmd]
        ok, err = mediawin.media_key(acao)
        return (True, "Spotify: %s" % acao) if ok else (False, err)
    if cmd == "media.volume":
        ok, err = mediawin.set_system_volume(float(args.get("pct", 50)))
        return (True, "volume do PC ajustado") if ok else (False, err)
    if cmd == "media.playlist":
        pls = playlists_cfg()
        try:
            idx = int(args.get("indice", -1))
        except (TypeError, ValueError):
            idx = -1
        if idx < 0 or idx >= len(pls):
            return False, "playlist inválida — confira o config.json"
        ok, err = mediawin.abrir_uri(pls[idx]["uri"])
        if not ok:
            return False, err

        def _tocar_depois():
            # dá tempo do Spotify carregar a playlist e manda o play
            time.sleep(2.5)
            mediawin.media_key("play_pause")
        threading.Thread(target=_tocar_depois, daemon=True).start()
        return True, "abrindo a playlist %s" % pls[idx]["nome"]
    if cmd == "media.shuffle":
        # Alterna no botão REAL do Spotify via acessibilidade; se não
        # der (sem janela/bandeja, sem o padrão Toggle), devolve o
        # motivo — nunca finge que alternou.
        ok, err, novo = mediawin.toggle_shuffle()
        if not ok:
            return False, err
        if novo is None:
            return True, "aleatório alternado (estado não confirmado)"
        return True, "aleatório %s" % ("ligado" if novo else "desligado")
    if cmd in ("media.like", "media.repeat", "media.queue"):
        return False, "indisponível no controle local do Windows (sem a API do Spotify)"
    if cmd == "sound.play":
        nome = os.path.basename(args.get("nome", ""))
        ok, err = mediawin.tocar_som(CFG.get("sons_pasta", ""), nome)
        return (True, "tocando %s" % nome) if ok else (False, err)
    if cmd == "twitch.buscar":
        # Sugestões de categoria pro painel: só categorias que EXISTEM
        # na Twitch (a busca devolve id + nome oficial).
        if not TWITCH.configurada():
            return False, ("Twitch não conectada — ver TUTORIAL "
                           "(preencha a seção twitch no config.json do PC)")
        try:
            resultados = TWITCH.buscar_categorias(args.get("termo", ""))
        except twitchmod.TwitchErro as exc:
            return False, str(exc)
        return True, {"mensagem": "%d categoria(s) encontrada(s)" % len(resultados),
                      "resultados": resultados}
    if cmd == "twitch.config":
        if not TWITCH.configurada():
            return False, ("Twitch não conectada — ver TUTORIAL "
                           "(preencha a seção twitch no config.json do PC)")
        try:
            titulo, categoria = TWITCH.atualizar(args.get("titulo", ""),
                                                 args.get("categoria", ""),
                                                 args.get("categoria_id", ""))
        except twitchmod.TwitchErro as exc:
            return False, str(exc)
        return True, "Twitch: título e categoria salvos (%s · %s)" % (
            titulo, categoria or "sem categoria")
    if cmd in ("spotify.playlists", "spotify.faixas",
               "spotify.tocar", "spotify.tocar_faixa"):
        # Spotify pela API: playlists/músicas da conta e play DIRETO
        # no dispositivo ativo — sem abrir a janela do Spotify no PC.
        if not SPOTIFY.conectada():
            return False, ("Spotify não conectado — ver TUTORIAL "
                           "(conecte a conta na página /conectar-spotify "
                           "do PC)")
        try:
            if cmd == "spotify.playlists":
                pls = SPOTIFY.playlists()
                return True, {"mensagem": "%d playlist(s) da sua conta"
                              % len(pls), "playlists": pls}
            if cmd == "spotify.faixas":
                faixas = SPOTIFY.faixas(args.get("playlist_id", ""))
                return True, {"mensagem": "%d música(s) na playlist"
                              % len(faixas), "faixas": faixas}
            if cmd == "spotify.tocar":
                SPOTIFY.tocar(args.get("context_uri", ""))
                return True, "tocando a playlist no seu Spotify (sem abrir a janela)"
            SPOTIFY.tocar_faixa(args.get("context_uri", ""),
                                args.get("faixa_uri", ""))
            return True, "tocando a música no seu Spotify (sem abrir a janela)"
        except spotifymod.SpotifyErro as exc:
            return False, str(exc)
    return False, "comando desconhecido"


# ------------------------------------------------------------------ HTTP
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".webmanifest": "application/manifest+json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # silencia o log padrão
        pass

    # ---------- helpers
    def _json(self, obj, status=200):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _is_local(self):
        return self.client_address[0] in ("127.0.0.1", "::1")

    def _device(self):
        token = self.headers.get("X-Deck-Token", "")
        return PAIRING.check(token)

    def _body(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        if n <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:
            return {}

    # ---------- GET
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/parear":
            return self._pagina_parear()
        if path == "/conectar":
            return self._pagina_conectar()
        if path == "/conectar-spotify":
            return self._pagina_conectar_spotify()
        if path == "/conectar-spotify/iniciar":
            return self._iniciar_spotify()
        if path == "/api/state":
            if not self._device():
                return self._json({"erro": "não pareado"}, 401)
            return self._json(estado_geral())
        if path == "/api/devices":
            if not self._device():
                return self._json({"erro": "não pareado"}, 401)
            return self._json({"aparelhos": PAIRING.list_public()})
        return self._static(path)

    def _static(self, path):
        if path in ("/", "/index.html"):
            path = "/index.html"
        nome = os.path.normpath(path).lstrip("/\\")
        alvo = os.path.join(PANEL_DIR, nome)
        if not alvo.startswith(PANEL_DIR) or not os.path.isfile(alvo):
            return self._json({"erro": "não encontrado"}, 404)
        ext = os.path.splitext(alvo)[1].lower()
        with open(alvo, "rb") as f:
            corpo = f.read()
        self.send_response(200)
        self.send_header("Content-Type", CONTENT_TYPES.get(ext, "application/octet-stream"))
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _pagina_parear(self):
        if not self._is_local():
            return self._json({"erro": "a página de pareamento só abre no PC"}, 403)
        url = panel_url()
        try:
            svg = qr.qr_svg(qr.make_qr(url), scale=6, border=4)
        except Exception as exc:
            svg = "<p>QR indisponível: %s</p>" % exc
        codigo = PAIRING.code if PAIRING.code_valid() else PAIRING.new_code()
        aparelhos = "".join(
            '<li>%s <span style="color:#888">(%s)</span> '
            '<form method="post" action="/parear/revogar" style="display:inline">'
            '<input type="hidden" name="id" value="%s">'
            '<button type="submit">revogar</button></form></li>'
            % (d["nome"], d["criado_em"], d["id"]) for d in PAIRING.list_public()
        ) or "<li>Nenhum aparelho pareado ainda.</li>"
        if SPOTIFY.conectada():
            spotify_html = ("✅ Spotify <b>conectado</b> pela API. "
                            '<a href="/conectar-spotify/iniciar">Reconectar</a>')
        elif SPOTIFY.configurada():
            spotify_html = ('<a href="/conectar-spotify/iniciar">'
                            "Conectar o Spotify</a> (abre a autorização "
                            "na sua conta)")
        else:
            spotify_html = ("Spotify não configurado — preencha a seção "
                            "spotify do config.json (ver TUTORIAL).")
        html = """<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Deck Web — Pareamento</title>
<style>body{font-family:'Segoe UI',sans-serif;background:#0a0d0a;color:#eef2e9;
text-align:center;padding:32px} .card{background:#141814;border:1px solid #2a332a;
border-radius:16px;max-width:520px;margin:0 auto;padding:28px}
code{font-size:2.2rem;letter-spacing:.35em;background:#191d18;padding:10px 18px;
border-radius:10px;display:inline-block} svg{background:#fff;border-radius:8px}
ul{text-align:left} button{cursor:pointer} input[type=password]{padding:8px;
border-radius:8px;border:1px solid #2a332a;background:#191d18;color:#eef2e9}
a{color:#4be38a}</style></head><body><div class="card">
<h1>🎛️ Deck Web — parear o celular</h1>
<p>1. No celular, ligue o <b>Tailscale</b> (ou conecte no mesmo Wi-Fi deste PC).<br>
2. Aponte a câmera para o QR (abre o painel):</p>
<div>%s</div>
<p style="font-family:monospace">%s</p>
<p>3. No painel, digite o código de pareamento (vale 5 min, uso único):</p>
<code>%s</code>
<h3>Aparelhos pareados</h3><ul>%s</ul>
<h3>Senha do OBS</h3>
<p style="font-size:.9rem;color:#9aa695">Só preencha se o agente avisar que
não achou a senha sozinho no OBS.</p>
<form method="post" action="/parear/obs-senha">
<input type="password" name="senha" placeholder="senha do obs-websocket">
<button type="submit">Salvar</button></form>
<h3>Spotify (API)</h3>
<p style="font-size:.9rem;color:#9aa695">Com a conta conectada, as playlists
tocam sem abrir a janela do Spotify e o "tocando agora" funciona até com
ele na bandeja. Precisa do client_id/client_secret no config.json antes
(ver TUTORIAL, passo do Spotify).</p>
<p>%s</p>
</div></body></html>""" % (svg, url, codigo, aparelhos, spotify_html)
        corpo = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _pagina_conectar(self):
        if not self._is_local():
            return self._json({"erro": "esta página só abre no PC"}, 403)
        html = """<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Deck Web — conectar a Twitch</title>
<style>body{font-family:'Segoe UI',sans-serif;background:#0a0d0a;color:#eef2e9;
text-align:center;padding:32px} .card{background:#141814;border:1px solid #2a332a;
border-radius:16px;max-width:520px;margin:0 auto;padding:28px}</style></head>
<body><div class="card">
<h1>🎛️ Deck Web — conectar a Twitch</h1>
<p id="msg">Salvando a conexão…</p>
</div>
<script>
const h = new URLSearchParams(location.hash.slice(1));
const token = h.get('access_token');
const erro = h.get('error') || new URLSearchParams(location.search).get('error');
async function go(){
  const el = document.getElementById('msg');
  if(erro){ el.textContent = 'A Twitch recusou a autorização: ' + erro; return; }
  if(!token){ el.textContent = 'Nenhum token veio na URL. Gere o link de autorização de novo.'; return; }
  try{
    const r = await fetch('/conectar/salvar', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({token})});
    const j = await r.json();
    el.textContent = j.ok
      ? '✅ Twitch conectada! Pode fechar esta aba e olhar o painel no celular.'
      : ('Erro ao salvar: ' + (j.erro || 'desconhecido'));
    history.replaceState(null, '', location.pathname);
  }catch(e){ el.textContent = 'Erro ao salvar: ' + e; }
}
go();
</script></body></html>"""
        corpo = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _iniciar_spotify(self):
        if not self._is_local():
            return self._json({"erro": "esta página só abre no PC"}, 403)
        if not SPOTIFY.configurada():
            return self._json(
                {"erro": "Spotify não configurado — preencha client_id e "
                         "client_secret na seção spotify do config.json "
                         "do PC (ver TUTORIAL, passo do Spotify)"}, 400)
        self.send_response(302)
        self.send_header("Location", SPOTIFY.url_autorizacao())
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _pagina_conectar_spotify(self):
        if not self._is_local():
            return self._json({"erro": "esta página só abre no PC"}, 403)
        html = """<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Deck Web — conectar o Spotify</title>
<style>body{font-family:'Segoe UI',sans-serif;background:#0a0d0a;color:#eef2e9;
text-align:center;padding:32px} .card{background:#141814;border:1px solid #2a332a;
border-radius:16px;max-width:520px;margin:0 auto;padding:28px}</style></head>
<body><div class="card">
<h1>🎛️ Deck Web — conectar o Spotify</h1>
<p id="msg">Salvando a conexão…</p>
</div>
<script>
const q = new URLSearchParams(location.search);
const code = q.get('code');
const erro = q.get('error');
async function go(){
  const el = document.getElementById('msg');
  if(erro){ el.textContent = 'O Spotify recusou a autorização: ' + erro; return; }
  if(!code){ el.textContent = 'Nenhum código veio na URL. Comece pela página /conectar-spotify/iniciar.'; return; }
  try{
    const r = await fetch('/conectar-spotify/salvar', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({code})});
    const j = await r.json();
    el.textContent = j.ok
      ? '✅ Spotify conectado! Pode fechar esta aba e olhar o painel no celular.'
      : ('Erro ao salvar: ' + (j.erro || 'desconhecido'));
    history.replaceState(null, '', location.pathname);
  }catch(e){ el.textContent = 'Erro ao salvar: ' + e; }
}
go();
</script></body></html>"""
        corpo = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    # ---------- POST
    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/conectar-spotify/salvar":
            if not self._is_local():
                return self._json({"erro": "só no PC"}, 403)
            dados = self._body()
            code = (dados.get("code") or "").strip()
            if not code:
                return self._json({"erro": "código vazio"}, 400)
            try:
                SPOTIFY.trocar_codigo(code)
            except spotifymod.SpotifyErro as exc:
                return self._json({"erro": str(exc)}, 400)
            return self._json({"ok": True,
                                "conectada": SPOTIFY.conectada()})
        if path == "/conectar/salvar":
            if not self._is_local():
                return self._json({"erro": "só no PC"}, 403)
            dados = self._body()
            token = (dados.get("token") or "").strip()
            if not token:
                return self._json({"erro": "token vazio"}, 400)
            CFG.setdefault("twitch", {})["token"] = token
            cfgmod.salvar(CFG)
            globals()["TWITCH"] = twitchmod.TwitchClient(CFG, BASE_DIR)
            return self._json({"ok": True,
                                "conectada": TWITCH.configurada()})
        if path == "/api/pair":
            dados = self._body()
            token, err = PAIRING.pair(dados.get("codigo", ""), dados.get("nome", ""))
            if token:
                return self._json({"token": token})
            return self._json({"erro": err}, 403)
        if path == "/parear/revogar" or path == "/parear/obs-senha":
            if not self._is_local():
                return self._json({"erro": "só no PC"}, 403)
            n = int(self.headers.get("Content-Length", 0) or 0)
            bruto = self.rfile.read(n).decode("utf-8") if n else ""
            from urllib.parse import parse_qs
            form = {k: v[0] for k, v in parse_qs(bruto).items()}
            if path == "/parear/revogar":
                PAIRING.revoke(form.get("id", ""))
            else:
                CFG.setdefault("obs", {})["senha"] = form.get("senha", "")
                cfgmod.salvar(CFG)
                OBS.client.close()  # força reconexão com a senha nova
            self.send_response(303)
            self.send_header("Location", "/parear")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if not self._device():
            return self._json({"erro": "não pareado"}, 401)
        if path == "/api/cmd":
            dados = self._body()
            try:
                ok, msg = executar_comando(dados.get("cmd", ""), dados.get("args"))
            except Exception as exc:
                ok, msg = False, str(exc)
            resp = {"ok": ok}
            if isinstance(msg, dict):
                # comandos que devolvem dados (ex.: twitch.buscar)
                resp.update(msg)
            else:
                resp["mensagem"] = msg
            return self._json(resp)
        if path == "/api/revoke":
            dados = self._body()
            ok = PAIRING.revoke(dados.get("id", ""))
            return self._json({"ok": ok})
        return self._json({"erro": "não encontrado"}, 404)


# ------------------------------------------------------------------ console
def _console():
    print("\nComandos aqui:  parear | aparelhos | revogar <id> | obs | sair\n")
    while True:
        try:
            linha = input("deck> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not linha:
            continue
        partes = linha.split()
        cmd = partes[0].lower()
        if cmd == "parear":
            codigo = PAIRING.new_code()
            print("Novo código de pareamento (5 min): %s" % codigo)
            print("Painel: %s" % panel_url())
        elif cmd == "aparelhos":
            lista = PAIRING.list_public()
            if not lista:
                print("Nenhum aparelho pareado.")
            for d in lista:
                print(" - %s | %s | desde %s" % (d["id"], d["nome"], d["criado_em"]))
        elif cmd == "revogar" and len(partes) > 1:
            print("Revogado." if PAIRING.revoke(partes[1]) else "ID não encontrado.")
        elif cmd == "obs":
            snap = OBS.snapshot()
            print("OBS conectado:", snap["conectado"], "| erro:", snap["erro"] or "-")
            print("Cenas:", ", ".join(snap["cenas"]) or "-")
            print("Fontes:", ", ".join(snap["inputs"].keys()) or "-")
        elif cmd == "sair":
            os._exit(0)
        else:
            print("Não entendi. Use: parear | aparelhos | revogar <id> | obs | sair")


def main():
    OBS.start()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    url = panel_url()
    print("=" * 62)
    print("  DECK WEB no ar!")
    print("  Painel no celular : %s" % url)
    print("  Página de parear  : http://localhost:%d/parear (abre no PC)" % PORT)
    print("  Código de pareamento (5 min): %s" % PAIRING.code)
    print("=" * 62)
    try:
        matriz = qr.make_qr(url)
        print(qr.qr_terminal(matriz))
    except Exception as exc:
        print("(QR no console indisponível: %s — use a página /parear)" % exc)
    threading.Thread(target=_console, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        OBS.stop()


if __name__ == "__main__":
    main()
