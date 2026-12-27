# -*- coding: utf-8 -*-
"""
Cliente do obs-websocket v5 (porta 4455) para o Deck Web.
Usa o wsclient próprio (stdlib). Protocolo:
  Hello (op 0) -> Identify (op 1) -> Identified (op 2)
  Request (op 6) -> RequestResponse (op 7); Event (op 5).

Também tenta descobrir a senha do websocket no arquivo de config
do próprio OBS, para o usuário não precisar digitá-la.
"""
import base64
import hashlib
import json
import os
import threading
import time
import uuid

from wsclient import WSClient, WSError

# Assinaturas de eventos: tudo o que importa + medidores de volume (alto volume)
_EVENT_SUBS = 0xFFFF | (1 << 16)  # inclui InputVolumeMeters


def _auth_string(password, salt, challenge):
    secret = base64.b64encode(
        hashlib.sha256((password + salt).encode("utf-8")).digest()).decode()
    return base64.b64encode(
        hashlib.sha256((secret + challenge).encode("utf-8")).digest()).decode()


def descobrir_senha_obs():
    """Procura a senha do obs-websocket na config do OBS. Retorna (senha, porta)
    ou (None, None). Caminhos conhecidos do Windows; em outros sistemas tenta
    os equivalentes só para não quebrar."""
    candidatos = []
    appdata = os.environ.get("APPDATA")
    if appdata:
        candidatos.append(os.path.join(
            appdata, "obs-studio", "plugin_config", "obs-websocket", "config.json"))
        candidatos.append(os.path.join(
            appdata, "obs-studio", "plugin_config", "obs-websocket", "config.json".replace("/", os.sep)))
    home = os.path.expanduser("~")
    candidatos.append(os.path.join(
        home, ".config", "obs-studio", "plugin_config", "obs-websocket", "config.json"))
    for caminho in candidatos:
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            senha = cfg.get("server_password") or None
            porta = cfg.get("server_port") or None
            if senha:
                return senha, porta
            if porta:
                return None, porta
        except Exception:
            continue
    return None, None


class OBSClient:
    """Mantém a conexão com o OBS e expõe chamadas simples e thread-safe."""

    def __init__(self, on_event=None):
        self.ws = None
        self.connected = False
        self.auth_needed = False
        self.last_error = ""
        self._pending = {}
        self._lock = threading.Lock()
        self._reader = None
        self._on_event = on_event or (lambda et, data: None)
        self._stop = False

    # ------------------------------------------------------------ conexão
    def connect(self, host, port, password=""):
        self.close()
        self.auth_needed = False
        ws = WSClient(host, port, timeout=5.0)
        try:
            hello = json.loads(ws.recv())
            if hello.get("op") != 0:
                raise WSError("Hello inesperado do OBS")
            d = hello.get("d", {})
            identify = {"rpcVersion": 1, "eventSubscriptions": _EVENT_SUBS}
            auth = d.get("authentication")
            if auth:
                if not password:
                    self.auth_needed = True
                    ws.close()
                    raise WSError("o OBS pede senha do websocket")
                identify["authentication"] = _auth_string(
                    password, auth.get("salt", ""), auth.get("challenge", ""))
            ws.send(json.dumps({"op": 1, "d": identify}))
            identified = json.loads(ws.recv())
            if identified.get("op") != 2:
                raise WSError("identificação recusada pelo OBS (senha errada?)")
        except Exception:
            try:
                ws.close()
            except Exception:
                pass
            raise
        self.ws = ws
        self.connected = True
        self.last_error = ""
        self._stop = False
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _read_loop(self):
        try:
            while not self._stop:
                msg = json.loads(self.ws.recv())
                op = msg.get("op")
                d = msg.get("d", {})
                if op == 7:  # resposta de request
                    rid = d.get("requestId")
                    with self._lock:
                        slot = self._pending.pop(rid, None)
                    if slot:
                        slot["data"] = d
                        slot["event"].set()
                elif op == 5:  # evento
                    try:
                        self._on_event(d.get("eventType", ""), d.get("eventData", {}))
                    except Exception:
                        pass
        except Exception as exc:
            self.last_error = str(exc)
        finally:
            self.connected = False

    def close(self):
        self._stop = True
        if self.ws:
            self.ws.close()
            self.ws = None
        self.connected = False

    # ------------------------------------------------------------ requests
    def request(self, rtype, rdata=None, timeout=6.0):
        if not self.connected or not self.ws:
            raise WSError("OBS não conectado")
        rid = uuid.uuid4().hex
        slot = {"event": threading.Event(), "data": None}
        with self._lock:
            self._pending[rid] = slot
        self.ws.send(json.dumps({
            "op": 6,
            "d": {"requestType": rtype, "requestId": rid, "requestData": rdata or {}},
        }))
        if not slot["event"].wait(timeout):
            with self._lock:
                self._pending.pop(rid, None)
            raise WSError("timeout esperando resposta de %s" % rtype)
        d = slot["data"] or {}
        status = d.get("requestStatus", {})
        if not status.get("result"):
            raise WSError("%s falhou (%s): %s" % (
                rtype, status.get("code"), status.get("comment", "")))
        return d.get("responseData", {})

    # ------------------------------------------------------------ atalhos
    def get_scenes(self):
        data = self.request("GetSceneList")
        scenes = [s["sceneName"] for s in data.get("scenes", [])]
        scenes.reverse()  # o OBS lista de baixo para cima
        return scenes, data.get("currentProgramSceneName", "")

    def get_inputs(self):
        data = self.request("GetInputList")
        return data.get("inputs", [])

    def get_stream_status(self):
        return self.request("GetStreamStatus")

    def start_stream(self):
        return self.request("StartStream")

    def stop_stream(self):
        return self.request("StopStream")

    def set_scene(self, name):
        return self.request("SetCurrentProgramScene", {"sceneName": name})

    def get_input_mute(self, name):
        return bool(self.request("GetInputMute", {"inputName": name}).get("inputMuted"))

    def set_input_mute(self, name, muted):
        return self.request("SetInputMute", {"inputName": name, "inputMuted": bool(muted)})

    def toggle_input_mute(self, name):
        data = self.request("ToggleInputMute", {"inputName": name})
        return bool(data.get("inputMuted"))

    def set_input_volume_db(self, name, db):
        return self.request("SetInputVolume", {"inputName": name, "inputVolumeDb": float(db)})

    def get_input_volume(self, name):
        return self.request("GetInputVolume", {"inputName": name})

    def get_scene_items(self, scene):
        data = self.request("GetSceneItemList", {"sceneName": scene})
        return data.get("sceneItems", [])

    def set_scene_item_enabled(self, scene, item_id, enabled):
        return self.request("SetSceneItemEnabled", {
            "sceneName": scene, "sceneItemId": item_id, "sceneItemEnabled": bool(enabled)})

    def save_replay_buffer(self):
        return self.request("SaveReplayBuffer")


class OBSManager:
    """Reconecta sozinho, mantém o estado consolidado e aplica a regra
    de ouro do projeto: a fonte do Discord começa BLOQUEADA (mutada)."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.client = OBSClient(on_event=self._handle_event)
        self.state = {
            "conectado": False,
            "senha_pendente": False,
            "erro": "",
            "live": False,
            "live_ms": 0,
            "cena_atual": "",
            "cenas": [],
            "inputs": {},   # nome -> {muted, volume_db, nivel_db, kind}
            "camera_ligada": None,
            "camera_item": None,  # (cena, sceneItemId)
        }
        self._lock = threading.Lock()
        self._thread = None
        self._running = False
        self._discord_enforced = False

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        self.client.close()

    def _loop(self):
        while self._running:
            if not self.client.connected:
                self._discord_enforced = False
                try:
                    self._connect_once()
                    self._refresh_all()
                except Exception as exc:
                    with self._lock:
                        self.state["conectado"] = False
                        self.state["senha_pendente"] = self.client.auth_needed
                        self.state["erro"] = str(exc)
                    time.sleep(5)
                    continue
            else:
                try:
                    st = self.client.get_stream_status()
                    with self._lock:
                        self.state["live"] = bool(st.get("outputActive"))
                        self.state["live_ms"] = int(st.get("outputDuration", 0))
                except Exception:
                    pass
            time.sleep(2)

    def _connect_once(self):
        obs = self.cfg.get("obs", {})
        host = obs.get("host", "127.0.0.1")
        port = int(obs.get("porta", 4455))
        senha = obs.get("senha") or ""
        if not senha:
            achada, porta_cfg = descobrir_senha_obs()
            if porta_cfg:
                port = int(porta_cfg)
            if achada:
                senha = achada
        self.client.connect(host, port, senha)
        with self._lock:
            self.state["conectado"] = True
            self.state["senha_pendente"] = False
            self.state["erro"] = ""

    def _refresh_all(self):
        scenes, current = self.client.get_scenes()
        inputs = {}
        for inp in self.client.get_inputs():
            name = inp.get("inputName", "")
            info = {"kind": inp.get("inputKind", "")}
            try:
                info["muted"] = self.client.get_input_mute(name)
            except Exception:
                info["muted"] = None
            try:
                vol = self.client.get_input_volume(name)
                info["volume_db"] = vol.get("inputVolumeDb")
            except Exception:
                info["volume_db"] = None
            info["nivel_db"] = -60.0
            inputs[name] = info
        with self._lock:
            self.state["cenas"] = scenes
            self.state["cena_atual"] = current
            self.state["inputs"] = inputs
        self._descobrir_camera()
        # Regra do projeto: Discord começa bloqueado nesta conexão.
        if not self._discord_enforced:
            nome_discord = self.cfg.get("fontes", {}).get("discord", "Bate Papo")
            if nome_discord in inputs:
                try:
                    self.client.set_input_mute(nome_discord, True)
                    with self._lock:
                        self.state["inputs"][nome_discord]["muted"] = True
                except Exception:
                    pass
            self._discord_enforced = True

    # ------------------------------------------------------------ câmera
    def _descobrir_camera(self):
        cfg_cam = self.cfg.get("fontes", {}).get("camera") or ""
        with self._lock:
            inputs = dict(self.state["inputs"])
            cena = self.state["cena_atual"]
        alvo = None
        if cfg_cam and cfg_cam in inputs:
            alvo = cfg_cam
        else:
            for name, info in inputs.items():
                kind = (info.get("kind") or "").lower()
                low = name.lower()
                if "dshow" in kind or "video" in kind or "cam" in low or "webcam" in low:
                    alvo = name
                    break
        if not alvo or not cena:
            return
        try:
            for item in self.client.get_scene_items(cena):
                if item.get("sourceName") == alvo:
                    with self._lock:
                        self.state["camera_item"] = (cena, item.get("sceneItemId"))
                        self.state["camera_ligada"] = bool(item.get("sceneItemEnabled"))
                    return
        except Exception:
            pass

    def toggle_camera(self):
        with self._lock:
            item = self.state["camera_item"]
            ligada = self.state["camera_ligada"]
        if not item:
            self._descobrir_camera()
            with self._lock:
                item = self.state["camera_item"]
                ligada = self.state["camera_ligada"]
        if not item:
            raise WSError("câmera não encontrada na cena atual do OBS")
        cena, item_id = item
        novo = not bool(ligada)
        self.client.set_scene_item_enabled(cena, item_id, novo)
        with self._lock:
            self.state["camera_ligada"] = novo
        return novo

    # ------------------------------------------------------------ eventos
    def _handle_event(self, etype, data):
        with self._lock:
            st = self.state
            if etype == "CurrentProgramSceneChanged":
                st["cena_atual"] = data.get("sceneName", st["cena_atual"])
            elif etype == "StreamStateChanged":
                st["live"] = bool(data.get("outputActive"))
                if not st["live"]:
                    st["live_ms"] = 0
            elif etype == "InputMuteStateChanged":
                name = data.get("inputName")
                if name in st["inputs"]:
                    st["inputs"][name]["muted"] = bool(data.get("inputMuted"))
            elif etype == "InputVolumeChanged":
                name = data.get("inputName")
                if name in st["inputs"]:
                    st["inputs"][name]["volume_db"] = data.get("inputVolumeDb")
            elif etype == "InputVolumeMeters":
                for inp in data.get("inputs", []):
                    name = inp.get("inputName")
                    levels = inp.get("inputLevelsMul") or []
                    if name in st["inputs"] and levels and levels[0]:
                        mul = levels[0][1] if len(levels[0]) > 1 else 0.0
                        import math
                        st["inputs"][name]["nivel_db"] = (
                            20 * math.log10(mul) if mul > 0.0001 else -60.0)
            elif etype in ("SceneListChanged", "InputCreated", "InputRemoved",
                           "SceneCreated", "SceneRemoved"):
                threading.Thread(target=self._safe_refresh, daemon=True).start()
            elif etype == "SceneItemEnableStateChanged":
                item = st.get("camera_item")
                if item and data.get("sceneName") == item[0] and \
                        data.get("sceneItemId") == item[1]:
                    st["camera_ligada"] = bool(data.get("sceneItemEnabled"))

    def _safe_refresh(self):
        try:
            self._refresh_all()
        except Exception:
            pass

    def registrar_mute(self, nome, mutado):
        """Atualiza o cache local com o resultado de um toggle/set —
        não depende só do evento do OBS chegar."""
        with self._lock:
            if nome in self.state["inputs"]:
                self.state["inputs"][nome]["muted"] = bool(mutado)

    # ------------------------------------------------------------ nomes úteis
    def nome_microfone(self):
        cfg_mic = self.cfg.get("fontes", {}).get("microfone") or ""
        with self._lock:
            inputs = dict(self.state["inputs"])
        if cfg_mic and cfg_mic in inputs:
            return cfg_mic
        for name, info in inputs.items():
            kind = (info.get("kind") or "").lower()
            if "input_capture" in kind or "mic" in name.lower() or "microfone" in name.lower():
                return name
        return None

    def snapshot(self):
        with self._lock:
            import copy
            return copy.deepcopy(self.state)
