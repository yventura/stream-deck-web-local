# -*- coding: utf-8 -*-
"""
Deck Web — integração com a Twitch (título e categoria da live).

O obs-websocket não altera título/categoria: quem faz isso é a API
da Twitch (Helix). Este módulo usa só a biblioteca padrão
(urllib) e as credenciais que o usuário colocar no config.json do PC
(seção "twitch") — NUNCA no código:

    "twitch": {
        "client_id": "...",       # Client ID do app dele na Twitch
        "token": "...",           # OAuth com escopo channel:manage:broadcast
        "broadcaster_id": "...",  # ID numérico do canal (ou…)
        "login": "seu-login"     # …o login, que o agente resolve pro ID
    }

Sem credencial completa, `conectada` é False e nada é enviado: o
painel avisa "Twitch não conectada — ver TUTORIAL" em vez de fingir.

Os últimos título/categoria salvos com sucesso ficam num arquivo
local (twitch_estado.json) pra o estado do painel não ficar vazio
quando a leitura da API falhar.
"""
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

API_BASE_PADRAO = "https://api.twitch.tv/helix"
CACHE_SEG = 30  # a leitura do canal é cacheada (o painel consulta a cada 1,5 s)
BUSCA_CACHE_SEG = 60   # mesmo termo de busca de categoria não repete a chamada
BUSCA_CACHE_MAX = 32   # termos diferentes guardados no cache de busca


class TwitchErro(Exception):
    pass


def _limpar_token(token):
    t = (token or "").strip()
    # Aceita a URL inteira colada da barra de endereços do navegador
    # (http://localhost/#access_token=XXX&scope=...): extrai só o token.
    if "access_token=" in t:
        t = t.split("access_token=", 1)[1]
        t = t.split("&")[0].split("#")[0].strip()
    if t.lower().startswith("bearer "):
        t = t[7:].strip()
    if t.lower().startswith("oauth:"):
        t = t[6:].strip()
    return t


class TwitchClient:
    def __init__(self, cfg, base_dir):
        self.cfg = (cfg or {}).get("twitch", {}) or {}
        self.base = (self.cfg.get("api_base") or API_BASE_PADRAO).rstrip("/")
        self.client_id = (self.cfg.get("client_id") or "").strip()
        self.token = _limpar_token(self.cfg.get("token", ""))
        self.broadcaster_id = str(self.cfg.get("broadcaster_id") or "").strip()
        self.login = (self.cfg.get("login") or "").strip().lstrip("@").lower()
        self._estado_path = os.path.join(base_dir, "twitch_estado.json")
        self._lock = threading.RLock()
        self._cache = None        # {"titulo":..., "categoria":...}
        self._cache_em = 0.0
        self._erro = ""
        self._busca_cache = {}    # termo minusculo -> (quando, [resultados])
        self.buscas_api = 0       # chamadas REAIS à busca (observabilidade/teste)

    # ---------------------------------------------------------- config
    def configurada(self):
        return bool(self.client_id and self.token
                    and (self.broadcaster_id or self.login))

    # ---------------------------------------------------------- HTTP
    def _req(self, metodo, caminho, params=None, corpo=None):
        url = self.base + caminho
        if params:
            url += "?" + urllib.parse.urlencode(params)
        dados = None
        headers = {
            "Client-Id": self.client_id,
            "Authorization": "Bearer " + self.token,
        }
        if corpo is not None:
            dados = json.dumps(corpo).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=dados, headers=headers,
                                     method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                bruto = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detalhe = ""
            try:
                detalhe = exc.read().decode("utf-8")[:200]
            except Exception:
                pass
            raise TwitchErro("a Twitch respondeu %d %s" % (exc.code, detalhe))
        except Exception as exc:
            raise TwitchErro("não consegui falar com a Twitch: %s" % exc)
        if not bruto:
            return {}
        try:
            return json.loads(bruto)
        except Exception:
            return {}

    # ---------------------------------------------------------- ids
    def _broadcaster_id(self):
        if self.broadcaster_id:
            return self.broadcaster_id
        dados = self._req("GET", "/users", {"login": self.login})
        lista = dados.get("data") or []
        if not lista:
            raise TwitchErro("login '%s' não encontrado na Twitch" % self.login)
        self.broadcaster_id = str(lista[0].get("id") or "")
        return self.broadcaster_id

    def _resolver_categoria(self, nome):
        """Nome da categoria → (game_id, nome_oficial). Tenta a busca
        exata de jogos primeiro; se não achar, busca nas categorias e
        prefere a correspondência exata (sem diferenciar maiúsculas)."""
        nome = (nome or "").strip()
        if not nome:
            return "", ""
        dados = self._req("GET", "/games", {"name": nome})
        lista = dados.get("data") or []
        if lista:
            return str(lista[0].get("id") or ""), lista[0].get("name") or nome
        dados = self._req("GET", "/search/categories", {"query": nome})
        lista = dados.get("data") or []
        if not lista:
            raise TwitchErro("categoria '%s' não encontrada na Twitch" % nome)
        for item in lista:
            if (item.get("name") or "").lower() == nome.lower():
                return str(item.get("id") or ""), item.get("name") or nome
        return str(lista[0].get("id") or ""), lista[0].get("name") or nome

    def buscar_categorias(self, termo):
        """Categorias que EXISTEM na Twitch pro termo digitado
        (GET /helix/search/categories, até 10): [{"id":..., "nome":...}].
        Levanta TwitchErro sem credencial ou se a API falhar — nunca
        inventa categoria. Cache de BUSCA_CACHE_SEG segundos por termo:
        digitar/apagar/voltar no mesmo termo não repete a chamada."""
        termo = (termo or "").strip()
        if not self.configurada():
            raise TwitchErro("Twitch não conectada — ver TUTORIAL "
                             "(preencha a seção twitch no config.json do PC)")
        if not termo:
            return []
        chave = termo.lower()
        with self._lock:
            item = self._busca_cache.get(chave)
            if item and time.time() - item[0] < BUSCA_CACHE_SEG:
                return [dict(r) for r in item[1]]
        self.buscas_api += 1
        dados = self._req("GET", "/search/categories",
                          {"query": termo, "first": 10})
        out = []
        for item in dados.get("data") or []:
            nome = item.get("name") or ""
            gid = str(item.get("id") or "")
            if nome and gid:
                out.append({"id": gid, "nome": nome})
        with self._lock:
            if len(self._busca_cache) >= BUSCA_CACHE_MAX:
                self._busca_cache.clear()
            self._busca_cache[chave] = (time.time(), out)
        return [dict(r) for r in out]

    # ---------------------------------------------------------- leitura
    def _ler_local(self):
        try:
            with open(self._estado_path, "r", encoding="utf-8") as f:
                d = json.load(f)
            return {"titulo": d.get("titulo", ""), "categoria": d.get("categoria", "")}
        except Exception:
            return {"titulo": "", "categoria": ""}

    def _salvar_local(self, titulo, categoria):
        try:
            with open(self._estado_path, "w", encoding="utf-8") as f:
                json.dump({"titulo": titulo, "categoria": categoria},
                          f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def _ler_canal(self):
        dados = self._req("GET", "/channels",
                          {"broadcaster_id": self._broadcaster_id()})
        lista = dados.get("data") or []
        if not lista:
            raise TwitchErro("a Twitch não devolveu os dados do canal")
        item = lista[0]
        return {"titulo": item.get("title", "") or "",
                "categoria": item.get("game_name", "") or ""}

    def estado(self):
        """{conectada, titulo, categoria, erro} — leitura da API com
        cache; sem credencial ou com a API falhando, cai pros últimos
        valores salvos localmente."""
        if not self.configurada():
            local = self._ler_local()
            return {"conectada": False, "titulo": local["titulo"],
                    "categoria": local["categoria"], "erro": ""}
        with self._lock:
            if self._cache is not None and time.time() - self._cache_em < CACHE_SEG:
                return {"conectada": True, "titulo": self._cache["titulo"],
                        "categoria": self._cache["categoria"], "erro": ""}
            try:
                atual = self._ler_canal()
            except TwitchErro as exc:
                self._erro = str(exc)
                local = self._ler_local()
                return {"conectada": False, "titulo": local["titulo"],
                        "categoria": local["categoria"], "erro": self._erro}
            self._cache = atual
            self._cache_em = time.time()
            self._erro = ""
            self._salvar_local(atual["titulo"], atual["categoria"])
            return {"conectada": True, "titulo": atual["titulo"],
                    "categoria": atual["categoria"], "erro": ""}

    # ---------------------------------------------------------- escrita
    def atualizar(self, titulo, categoria, categoria_id=""):
        """PATCH /helix/channels com title + game_id. Com categoria_id
        (escolhida da lista de sugestões do painel), usa o id direto;
        sem ele, resolve o game_id pelo nome digitado.
        Retorna (titulo, categoria_oficial). Levanta TwitchErro."""
        titulo = (titulo or "").strip()
        categoria = (categoria or "").strip()
        categoria_id = str(categoria_id or "").strip()
        if not titulo:
            raise TwitchErro("o título não pode ficar vazio")
        if len(titulo) > 140:
            raise TwitchErro("o título passou de 140 caracteres (limite da Twitch)")
        if categoria_id:
            # id vindo da busca oficial: vai direto pro PATCH (que
            # valida o id de verdade e devolve erro se não existir)
            game_id, nome_oficial = categoria_id, categoria
        elif categoria:
            game_id, nome_oficial = self._resolver_categoria(categoria)
        else:
            game_id, nome_oficial = "", ""
        corpo = {"title": titulo}
        if game_id:
            corpo["game_id"] = game_id
        self._req("PATCH", "/channels",
                  {"broadcaster_id": self._broadcaster_id()}, corpo)
        with self._lock:
            self._cache = {"titulo": titulo, "categoria": nome_oficial or categoria}
            self._cache_em = time.time()
        self._salvar_local(titulo, nome_oficial or categoria)
        return titulo, (nome_oficial or categoria)
