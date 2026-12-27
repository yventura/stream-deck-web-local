# -*- coding: utf-8 -*-
"""Configuração do Deck Web: config.json ao lado da pasta do projeto.
Valores padrão sensatos; o arquivo é criado na primeira execução."""
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

PADRAO = {
    # Porta do painel na rede local.
    "porta": 8765,
    # Endereço que o QR de pareamento aponta. Vazio = o agente prefere
    # sozinho o IP do Tailscale (100.64.x.x–100.127.x.x), se houver;
    # senão usa o IP da rede local. Preencha só se quiser forçar outro.
    "endereco_painel": "",
    "obs": {
        "host": "127.0.0.1",
        "porta": 4455,
        # Se vazio, o agente tenta ler a senha do arquivo de config
        # do próprio OBS. Só preencha se a leitura automática falhar.
        "senha": ""
    },
    "fontes": {
        # Nome EXATO da fonte do microfone no OBS (vazio = detectar sozinho).
        "microfone": "",
        # Fonte de áudio do Discord no OBS (neste exemplo: "Bate Papo",
        # que recebe o Voicemeeter). Começa SEMPRE bloqueada (mutada).
        "discord": "Bate Papo",
        # Fonte da câmera (vazio = detectar sozinho).
        "camera": "",
        # Fonte dos sons de alerta (vazio = o botão Alertas vira só local).
        "alertas": ""
    },
    # Twitch (título e categoria da live pelo campinho do painel).
    # Preencha SÓ no config.json do PC, nunca no código — ver TUTORIAL.
    # token = OAuth com escopo channel:manage:broadcast. broadcaster_id
    # pode ficar vazio se o login estiver preenchido (o agente resolve).
    "twitch": {
        "client_id": "",
        "token": "",
        "broadcaster_id": "",
        "login": ""
    },
    # Spotify pela API Web (playlists sem abrir a janela do app e
    # "tocando agora" mesmo com o Spotify na bandeja). client_id e
    # client_secret são do app DELE em developer.spotify.com e vão SÓ
    # aqui, no config.json do PC — nunca no código. access_token,
    # refresh_token e expira_em são preenchidos sozinhos pelo fluxo
    # http://localhost:<porta>/conectar-spotify (ver TUTORIAL).
    # redirect_uri vazio = http://localhost:<porta>/conectar-spotify.
    "spotify": {
        "client_id": "",
        "client_secret": "",
        "access_token": "",
        "refresh_token": "",
        "expira_em": 0,
        "redirect_uri": ""
    },
    # Pasta dos arquivos da soundboard (relativa ao projeto ou absoluta).
    "sons_pasta": "sons",
    # Playlists do Spotify: viram a grade selecionável da aba Spotify.
    # [{"nome": "Treino", "uri": "spotify:playlist:..."}] — o campo "uri"
    # aceita também o link da playlist (open.spotify.com/playlist/...).
    # O config.exemplo.json traz playlists de exemplo neste formato.
    "playlists": []
}


def _merge(base, extra):
    out = dict(base)
    for k, v in (extra or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def carregar():
    cfg = _merge(PADRAO, None)
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = _merge(PADRAO, json.load(f))
        except Exception:
            pass
    else:
        salvar(cfg)
    # resolve a pasta de sons para caminho absoluto
    pasta = cfg.get("sons_pasta", "sons")
    if not os.path.isabs(pasta):
        cfg["sons_pasta"] = os.path.join(BASE_DIR, pasta)
    return cfg


def salvar(cfg):
    gravavel = dict(cfg)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(gravavel, f, indent=2, ensure_ascii=False)
