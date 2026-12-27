# -*- coding: utf-8 -*-
"""
Deck Web — integração com a API Web do Spotify.

Motivo (reclamações reais de uso ao testar ao vivo):
1. tocar numa playlist pelo controle local ABRIA a janela do Spotify
   na cara dele (roubava o foco do jogo). Pela API, o play vai direto
   pro dispositivo ativo, sem abrir janela nenhuma;
2. com o Spotify fechado na BANDEJA (ícones ocultos), o controle local
   não enxerga a faixa (não há janela pra ler o título/UIA). Pela API,
   o estado de reprodução vem da conta — funciona na bandeja.

Desenho espelhado no da Twitch (agent/twitch.py): só biblioteca padrão
(urllib) e credenciais SÓ no config.json do PC, seção "spotify" —
NUNCA no código, nunca pelo chat:

    "spotify": {
        "client_id": "...",      # do app dele em developer.spotify.com
        "client_secret": "...",  # idem — é senha do app
        "access_token": "",      # preenchido pelo fluxo /conectar-spotify
        "refresh_token": "",     # idem (renova o acesso sozinho)
        "redirect_uri": ""       # vazio = http://localhost:<porta>/conectar-spotify
    }

Fluxo de conexão (Authorization Code, igual ao espírito do da Twitch):
o usuário abre http://localhost:<porta>/conectar-spotify/iniciar no PC,
autoriza na página do Spotify e o retorno cai em /conectar-spotify,
que troca o código por tokens e salva no config.json. O access_token
expira em ~1h; o refresh_token renova sozinho, sem ele fazer nada.

Escopos: playlist-read-private, playlist-read-collaborative,
user-modify-playback-state, user-read-playback-state.

Limites honestos:
- controlar a reprodução pela API exige Spotify **Premium** (a conta
  precisa ser Premium — a janela do app mostra "Spotify Premium");
- play exige um DISPOSITIVO ATIVO: se o Spotify do PC nunca deu play,
  a API responde 404 e o erro explica o que fazer (dar play uma vez
  no app — depois pode minimizar/fechar pra bandeja que segue ativo
  por um tempo);
- sem credencial/token, `conectada` é False e o agente segue com as
  rotas locais (teclas de mídia/janela) — nada finge que funcionou.
"""
import base64
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

API_BASE_PADRAO = "https://api.spotify.com/v1"
CONTAS_BASE_PADRAO = "https://accounts.spotify.com"
ESCOPOS = ("playlist-read-private playlist-read-collaborative "
           "user-modify-playback-state user-read-playback-state "
           "user-library-read")
# "Músicas Curtidas" NÃO é uma playlist de verdade na API: é a
# coleção de faixas salvas (/me/tracks, escopo user-library-read).
# O deck a expõe como uma playlist sintética, sempre a primeira da
# lista, com id/uri próprios que faixas()/tocar() traduzem.
CURTIDAS_ID = "curtidas"
CURTIDAS_URI = "spotify:collection:curtidas"
CURTIDAS_NOME = "Músicas Curtidas"
CURTIDAS_TOCAR_MAX = 200   # tocar a coleção manda as N mais recentes
ESTADO_CACHE_SEG = 3        # o painel consulta o estado a cada 1,5 s
LISTA_CACHE_SEG = 60        # playlists/faixas mudam pouco: cache maior
LISTA_CACHE_MAX = 8


class SpotifyErro(Exception):
    pass


class SpotifyClient:
    def __init__(self, cfg, salvar=None):
        # cfg é o config INTEIRO (o mesmo dict que o agente salva):
        # os tokens moram em cfg["spotify"] e são persistidos via salvar()
        self._cfg = cfg if isinstance(cfg, dict) else {}
        self._salvar = salvar
        self._lock = threading.RLock()
        self._estado_cache = None
        self._estado_em = 0.0
        self._playlists_cache = None
        self._playlists_em = 0.0
        self._faixas_cache = {}   # playlist_id -> (quando, [faixas])

    # ---------------------------------------------------------- config
    @property
    def _sec(self):
        sec = self._cfg.get("spotify")
        if not isinstance(sec, dict):
            sec = {}
            self._cfg["spotify"] = sec
        return sec

    @property
    def client_id(self):
        return (self._sec.get("client_id") or "").strip()

    @property
    def client_secret(self):
        return (self._sec.get("client_secret") or "").strip()

    @property
    def api_base(self):
        return (self._sec.get("api_base") or API_BASE_PADRAO).rstrip("/")

    @property
    def contas_base(self):
        return (self._sec.get("contas_base") or CONTAS_BASE_PADRAO).rstrip("/")

    def redirect_uri(self):
        uri = (self._sec.get("redirect_uri") or "").strip()
        if uri:
            return uri
        porta = int(self._cfg.get("porta", 8765) or 8765)
        return "http://localhost:%d/conectar-spotify" % porta

    def configurada(self):
        """Tem o app (client_id + client_secret) cadastrado no config."""
        return bool(self.client_id and self.client_secret)

    def conectada(self):
        """Tem token guardado (a conta autorizou o app alguma vez)."""
        return bool(self.configurada()
                    and (self._sec.get("access_token")
                         or self._sec.get("refresh_token")))

    # ---------------------------------------------------------- OAuth
    def url_autorizacao(self):
        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": self.redirect_uri(),
            "scope": ESCOPOS,
        }
        return self.contas_base + "/authorize?" + urllib.parse.urlencode(params)

    def _post_token(self, form):
        """POST no /api/token das contas (Basic com id:secret)."""
        dados = urllib.parse.urlencode(form).encode("utf-8")
        cred = base64.b64encode(
            ("%s:%s" % (self.client_id, self.client_secret)).encode("utf-8")
        ).decode("ascii")
        req = urllib.request.Request(
            self.contas_base + "/api/token", data=dados, method="POST",
            headers={"Authorization": "Basic " + cred,
                     "Content-Type": "application/x-www-form-urlencoded"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as exc:
            detalhe = ""
            try:
                detalhe = exc.read().decode("utf-8")[:200]
            except Exception:
                pass
            raise SpotifyErro("o Spotify recusou o token (%d) %s"
                              % (exc.code, detalhe))
        except Exception as exc:
            raise SpotifyErro("não consegui falar com o Spotify: %s" % exc)

    def _guardar_tokens(self, dados):
        if dados.get("access_token"):
            self._sec["access_token"] = dados["access_token"]
        if dados.get("refresh_token"):
            self._sec["refresh_token"] = dados["refresh_token"]
        expira = dados.get("expires_in")
        try:
            # renova 60 s antes de expirar de verdade
            self._sec["expira_em"] = time.time() + max(0, int(expira) - 60)
        except (TypeError, ValueError):
            self._sec["expira_em"] = 0
        if self._salvar:
            try:
                self._salvar()
            except Exception:
                pass

    def trocar_codigo(self, code):
        """Troca o código do retorno OAuth pelos tokens e salva."""
        if not self.configurada():
            raise SpotifyErro("Spotify não configurado — preencha "
                              "client_id/client_secret no config.json do PC "
                              "(ver TUTORIAL, passo do Spotify)")
        dados = self._post_token({
            "grant_type": "authorization_code",
            "code": (code or "").strip(),
            "redirect_uri": self.redirect_uri(),
        })
        if not dados.get("access_token"):
            raise SpotifyErro("o Spotify não devolveu o token de acesso")
        self._guardar_tokens(dados)
        with self._lock:
            self._estado_cache = None
        return True

    def _renovar(self):
        refresh = (self._sec.get("refresh_token") or "").strip()
        if not refresh:
            raise SpotifyErro("a conexão com o Spotify expirou — conecte "
                              "de novo pela página /conectar-spotify no PC")
        dados = self._post_token({"grant_type": "refresh_token",
                                  "refresh_token": refresh})
        if not dados.get("access_token"):
            raise SpotifyErro("o Spotify não renovou o token de acesso")
        self._guardar_tokens(dados)

    def _token(self, forcar=False):
        with self._lock:
            token = (self._sec.get("access_token") or "").strip()
            expira = float(self._sec.get("expira_em") or 0)
            if token and not forcar and time.time() < expira:
                return token
            self._renovar()
            return (self._sec.get("access_token") or "").strip()

    # ---------------------------------------------------------- HTTP API
    def _req(self, metodo, caminho, params=None, corpo=None, _retry=True):
        url = self.api_base + caminho
        if params:
            url += "?" + urllib.parse.urlencode(params)
        dados = None
        headers = {"Authorization": "Bearer " + self._token()}
        if corpo is not None:
            dados = json.dumps(corpo).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=dados, headers=headers,
                                     method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                bruto = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            if exc.code == 401 and _retry:
                # token morreu no meio: renova e tenta UMA vez de novo
                self._token(forcar=True)
                return self._req(metodo, caminho, params, corpo, _retry=False)
            detalhe = ""
            try:
                bruto_erro = exc.read().decode("utf-8")
                detalhe = (json.loads(bruto_erro).get("error") or {}).get(
                    "message", "") or bruto_erro[:160]
            except Exception:
                pass
            raise SpotifyErro(self._traduz_erro(exc.code, detalhe))
        except SpotifyErro:
            raise
        except Exception as exc:
            raise SpotifyErro("não consegui falar com o Spotify: %s" % exc)
        if not bruto:
            return {}
        try:
            return json.loads(bruto)
        except Exception:
            return {}

    @staticmethod
    def _traduz_erro(code, detalhe):
        d = (detalhe or "").lower()
        if code == 404 and ("device" in d or "active" in d):
            return ("nenhum dispositivo ativo no Spotify — dê play uma "
                    "vez no Spotify do PC (depois pode minimizar ou "
                    "fechar pra bandeja) e tente de novo")
        if code == 403 and "premium" in d:
            return ("a API do Spotify exige conta Premium pra controlar "
                    "a reprodução")
        if code == 404:
            return "o Spotify não encontrou isso (404) %s" % detalhe
        if code == 429:
            return "o Spotify pediu pra esperar um pouco (muitas chamadas)"
        return "o Spotify respondeu %d %s" % (code, detalhe)

    # ---------------------------------------------------------- leitura
    def playlists(self):
        """Playlists da conta: [{"id", "nome", "uri", "total"}].
        Pagina de 50 em 50. Cache de LISTA_CACHE_SEG segundos."""
        if not self.conectada():
            raise SpotifyErro("Spotify não conectado — ver TUTORIAL "
                              "(conecte a conta na página /conectar-spotify)")
        with self._lock:
            if (self._playlists_cache is not None
                    and time.time() - self._playlists_em < LISTA_CACHE_SEG):
                return [dict(p) for p in self._playlists_cache]
        out = []
        offset = 0
        while True:
            dados = self._req("GET", "/me/playlists",
                              {"limit": 50, "offset": offset})
            itens = dados.get("items") or []
            for item in itens:
                if not item:
                    continue
                out.append({
                    "id": item.get("id") or "",
                    "nome": item.get("name") or "",
                    "uri": item.get("uri") or "",
                    "total": (item.get("tracks") or {}).get("total", 0),
                })
            offset += len(itens)
            if not itens or offset >= int(dados.get("total") or 0):
                break
        entrada = {"id": CURTIDAS_ID, "nome": CURTIDAS_NOME,
                   "uri": CURTIDAS_URI, "total": self._curtidas_total()}
        out = [entrada] + out
        with self._lock:
            self._playlists_cache = out
            self._playlists_em = time.time()
        return [dict(p) for p in out]

    # ------------------------------------------------- músicas curtidas
    def _erro_curtidas(self, exc):
        """403 na coleção = conexão antiga, sem o escopo
        user-library-read: a saída é reconectar a conta."""
        if "403" in str(exc):
            return SpotifyErro(
                "o Spotify ainda não liberou suas músicas curtidas — "
                "reconecte a conta na página /conectar-spotify do PC "
                "pra aprovar o novo acesso e tente de novo")
        return exc

    def _curtidas_total(self):
        """Só o número de curtidas. Se falhar (escopo ausente),
        devolve 0 sem quebrar a lista — as faixas avisam o caminho."""
        try:
            dados = self._req("GET", "/me/tracks", {"limit": 1})
            return int(dados.get("total") or 0)
        except SpotifyErro:
            return 0

    def _curtidas_uris(self, limite):
        """URIs das curtidas, das mais recentes pras mais antigas."""
        uris = []
        offset = 0
        while len(uris) < limite:
            dados = self._req("GET", "/me/tracks",
                              {"limit": 50, "offset": offset})
            itens = dados.get("items") or []
            for item in itens:
                faixa = (item or {}).get("track")
                if faixa and faixa.get("uri"):
                    uris.append(faixa["uri"])
            offset += len(itens)
            if not itens or offset >= int(dados.get("total") or 0):
                break
        return uris[:limite]

    def faixas(self, playlist_id):
        """Músicas de uma playlist: [{"nome", "artista", "uri"}].
        Itens sem faixa (arquivo local/episódio) são pulados."""
        playlist_id = (playlist_id or "").strip()
        if not playlist_id:
            raise SpotifyErro("playlist não informada")
        if not self.conectada():
            raise SpotifyErro("Spotify não conectado — ver TUTORIAL "
                              "(conecte a conta na página /conectar-spotify)")
        with self._lock:
            item = self._faixas_cache.get(playlist_id)
            if item and time.time() - item[0] < LISTA_CACHE_SEG:
                return [dict(f) for f in item[1]]
        out = []
        offset = 0
        while True:
            if playlist_id == CURTIDAS_ID:
                try:
                    dados = self._req("GET", "/me/tracks",
                                      {"limit": 50, "offset": offset})
                except SpotifyErro as exc:
                    raise self._erro_curtidas(exc)
            else:
                dados = self._req("GET", "/playlists/%s/tracks"
                                  % urllib.parse.quote(playlist_id,
                                                       safe=""),
                                  {"limit": 100, "offset": offset})
            itens = dados.get("items") or []
            for item in itens:
                faixa = (item or {}).get("track")
                if not faixa or not faixa.get("uri"):
                    continue
                artistas = ", ".join(
                    a.get("name", "") for a in faixa.get("artists") or []
                    if a.get("name"))
                out.append({"nome": faixa.get("name") or "",
                            "artista": artistas,
                            "uri": faixa["uri"]})
            offset += len(itens)
            if not itens or offset >= int(dados.get("total") or 0):
                break
        with self._lock:
            if len(self._faixas_cache) >= LISTA_CACHE_MAX:
                self._faixas_cache.clear()
            self._faixas_cache[playlist_id] = (time.time(), out)
        return [dict(f) for f in out]

    def estado(self):
        """Estado de reprodução pela API (GET /me/player):
        {conectada, respondeu, faixa, tocando, aleatorio, erro}.
        - faixa: {"titulo", "artista", "tocando"} ou None;
        - respondeu=False: sem token ou a API falhou — o agente cai
          pras rotas locais (janela/teclas) sem fingir nada.
        Funciona com o Spotify na bandeja: quem responde é a conta."""
        if not self.conectada():
            return {"conectada": False, "respondeu": False, "faixa": None,
                    "tocando": None, "aleatorio": None, "erro": ""}
        with self._lock:
            if (self._estado_cache is not None
                    and time.time() - self._estado_em < ESTADO_CACHE_SEG):
                return dict(self._estado_cache)
        try:
            dados = self._req("GET", "/me/player")
        except SpotifyErro as exc:
            return {"conectada": True, "respondeu": False, "faixa": None,
                    "tocando": None, "aleatorio": None, "erro": str(exc)}
        faixa = None
        item = dados.get("item") or {}
        if item.get("name"):
            artistas = ", ".join(
                a.get("name", "") for a in item.get("artists") or []
                if a.get("name"))
            faixa = {"titulo": item["name"], "artista": artistas,
                     "tocando": bool(dados.get("is_playing"))}
        valor = {"conectada": True, "respondeu": True, "faixa": faixa,
                 "tocando": (bool(dados["is_playing"])
                             if "is_playing" in dados else None),
                 "aleatorio": dados.get("shuffle_state"), "erro": ""}
        with self._lock:
            self._estado_cache = valor
            self._estado_em = time.time()
        return dict(valor)

    # ---------------------------------------------------------- escrita
    def tocar(self, context_uri):
        """PUT /me/player/play com o contexto (playlist/álbum/artista).
        NÃO abre janela nenhuma: o play vai pro dispositivo ativo."""
        context_uri = (context_uri or "").strip()
        if not context_uri.startswith("spotify:"):
            raise SpotifyErro("contexto inválido pro Spotify")
        if context_uri == CURTIDAS_URI:
            try:
                uris = self._curtidas_uris(CURTIDAS_TOCAR_MAX)
            except SpotifyErro as exc:
                raise self._erro_curtidas(exc)
            if not uris:
                raise SpotifyErro("você ainda não curtiu nenhuma música")
            self._req("PUT", "/me/player/play", corpo={"uris": uris})
            with self._lock:
                self._estado_cache = None
            return True
        self._req("PUT", "/me/player/play", corpo={"context_uri": context_uri})
        with self._lock:
            self._estado_cache = None  # o próximo estado já reflete o play
        return True

    def tocar_faixa(self, context_uri, faixa_uri):
        """Toca UMA faixa dentro do contexto da playlist (offset por URI)."""
        context_uri = (context_uri or "").strip()
        faixa_uri = (faixa_uri or "").strip()
        if not context_uri.startswith("spotify:") \
                or not faixa_uri.startswith("spotify:track:"):
            raise SpotifyErro("faixa/contexto inválidos pro Spotify")
        if context_uri == CURTIDAS_URI:
            try:
                uris = self._curtidas_uris(CURTIDAS_TOCAR_MAX)
            except SpotifyErro as exc:
                raise self._erro_curtidas(exc)
            if faixa_uri not in uris:
                uris = [faixa_uri] + uris
            self._req("PUT", "/me/player/play",
                      corpo={"uris": uris, "offset": {"uri": faixa_uri}})
            with self._lock:
                self._estado_cache = None
            return True
        self._req("PUT", "/me/player/play",
                  corpo={"context_uri": context_uri,
                         "offset": {"uri": faixa_uri}})
        with self._lock:
            self._estado_cache = None
        return True
