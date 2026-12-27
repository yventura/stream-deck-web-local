# -*- coding: utf-8 -*-
"""
Seção do Loki Bot — propositalmente ISOLADA e best-effort.

Os comandos do Loki são enviados como mensagem para um webhook do
Discord (URL configurada em config.json, fora do código). Se a URL
estiver vazia ou o envio falhar, só esta seção falha — todo o resto
do Deck Web continua funcionando.

ATENÇÃO: este pedaço precisa de teste ao vivo (o webhook
precisa apontar para um canal que o Loki esteja lendo, no formato
que o bot entende).
"""
import json
import urllib.request


def enviar_comando(webhook_url, mensagem, timeout=5.0):
    """POSTa a mensagem no webhook. Retorna (ok, erro)."""
    if not webhook_url:
        return False, "webhook do Loki não configurado (config.json)"
    corpo = json.dumps({
        "content": mensagem,
        "username": "Deck Web",
    }).encode("utf-8")
    req = urllib.request.Request(
        webhook_url, data=corpo,
        headers={"Content-Type": "application/json",
                 "User-Agent": "DeckWeb/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status in (200, 204):
                return True, ""
            return False, "webhook respondeu HTTP %d" % resp.status
    except Exception as exc:
        return False, str(exc)
