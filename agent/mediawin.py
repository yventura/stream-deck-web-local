# -*- coding: utf-8 -*-
"""
Controle LOCAL do PC (Windows) para o Deck Web — sem API do Spotify:
- teclas de mídia do Windows (play/pause, próxima, anterior) via keybd_event;
- volume do sistema via IAudioEndpointVolume (COM/ctypes), com
  alternativa pelas teclas de volume se o COM falhar;
- "tocando agora": via SMTC (System Media Transport Controls) se os
  bindings WinRT estiverem instalados; senão, lê o título da janela do
  Spotify desktop ("Artista - Música") via user32/ctypes; sem nenhum
  dos dois, devolve None e o painel degrada com elegância;
- estado REAL de reprodução (tocando/pausado) e do aleatório: via UI
  Automation (acessibilidade) na janela do Spotify — o botão de
  play/pause dele se chama "Pausar" enquanto toca e "Reproduzir"
  quando está pausado, e o botão de aleatório expõe o estado
  liga/desliga (propriedade Toggle). Sem janela (Spotify na BANDEJA)
  ou sem árvore de acessibilidade, o estado volta None — o painel
  mostra "indisponível" em vez de fingir um estado;
- soundboard: toca arquivos locais (.wav via winsound; .mp3/.ogg via MCI).

Fora do Windows tudo vira no-op com mensagem clara — o resto do agente
(OBS, pareamento, painel) continua funcionando.
"""
import os
import sys
import threading

IS_WINDOWS = sys.platform.startswith("win")

_VK = {
    "play_pause": 0xB3,
    "next": 0xB0,
    "prev": 0xB1,
    "stop": 0xB2,
    "vol_up": 0xAF,
    "vol_down": 0xAE,
    "vol_mute": 0xAD,
}


def _press(vk):
    import ctypes
    ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
    ctypes.windll.user32.keybd_event(vk, 0, 2, 0)


def media_key(action):
    """action: play_pause | next | prev"""
    if not IS_WINDOWS:
        return False, "controle de mídia só funciona no Windows"
    try:
        _press(_VK[action])
        return True, ""
    except Exception as exc:
        return False, str(exc)


# ------------------------------------------------------ volume do sistema
def _make_guid(text):
    import ctypes

    class GUID(ctypes.Structure):
        _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort),
                    ("Data3", ctypes.c_ushort), ("Data4", ctypes.c_ubyte * 8)]
    g = GUID()
    ctypes.windll.ole32.CLSIDFromString(text, ctypes.byref(g))
    return g


def _vt_fn(ptr, index, restype, *argtypes):
    """Pega a função `index` da vtable COM do objeto e a devolve já com
    o ponteiro do objeto ligado como primeiro argumento."""
    import ctypes
    vtable = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0]
    addr = ctypes.cast(vtable, ctypes.POINTER(ctypes.c_void_p))[index]
    proto = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)
    fn = proto(addr)

    def call(*args):
        return fn(ptr, *args)
    return call


class _EndpointVolume:
    """IAudioEndpointVolume via ctypes/COM, sem dependências."""

    def __init__(self):
        import ctypes
        from ctypes import POINTER, byref, c_void_p, c_int, c_ulong
        ole32 = ctypes.windll.ole32
        ole32.CoInitialize(None)
        clsid = _make_guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
        iid_enum = _make_guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
        iid_vol = _make_guid("{5CDF2C82-841E-4546-9722-0CF74078229A}")
        enumerator = c_void_p()
        hr = ole32.CoCreateInstance(
            byref(clsid), None, 1, byref(iid_enum), byref(enumerator))
        if hr != 0:
            raise RuntimeError("CoCreateInstance falhou: 0x%x" % (hr & 0xFFFFFFFF))
        device = c_void_p()
        # IMMDeviceEnumerator::GetDefaultAudioEndpoint = vtable[4]
        get_default = _vt_fn(enumerator, 4, ctypes.c_long,
                             c_int, c_int, POINTER(c_void_p))
        hr = get_default(0, 0, byref(device))  # eRender, eConsole
        if hr != 0:
            raise RuntimeError("GetDefaultAudioEndpoint falhou")
        volume = c_void_p()
        # IMMDevice::Activate = vtable[3]
        activate = _vt_fn(device, 3, ctypes.c_long,
                          POINTER(type(iid_vol)), c_ulong, c_void_p,
                          POINTER(c_void_p))
        hr = activate(byref(iid_vol), 1, None, byref(volume))
        if hr != 0:
            raise RuntimeError("Activate(IAudioEndpointVolume) falhou")
        self._volume = volume

    def get_scalar(self):
        # IAudioEndpointVolume::GetMasterVolumeLevelScalar = vtable[9]
        import ctypes
        from ctypes import byref, c_float
        val = c_float(0.0)
        get = _vt_fn(self._volume, 9, ctypes.c_long,
                     ctypes.POINTER(c_float))
        hr = get(byref(val))
        if hr != 0:
            raise RuntimeError("GetMasterVolumeLevelScalar falhou")
        return float(val.value)

    def set_scalar(self, value):
        # IAudioEndpointVolume::SetMasterVolumeLevelScalar = vtable[7]
        import ctypes
        from ctypes import c_float, c_void_p
        setv = _vt_fn(self._volume, 7, ctypes.c_long, c_float, c_void_p)
        hr = setv(c_float(max(0.0, min(1.0, value))), None)
        if hr != 0:
            raise RuntimeError("SetMasterVolumeLevelScalar falhou")


_endpoint = None
_endpoint_lock = threading.Lock()


def _get_endpoint():
    global _endpoint
    with _endpoint_lock:
        if _endpoint is None:
            _endpoint = _EndpointVolume()
        return _endpoint


def get_system_volume():
    """0-100 ou None se indisponível."""
    if not IS_WINDOWS:
        return None
    try:
        return round(_get_endpoint().get_scalar() * 100)
    except Exception:
        return None


def set_system_volume(pct):
    if not IS_WINDOWS:
        return False, "volume do sistema só no Windows"
    try:
        _get_endpoint().set_scalar(pct / 100.0)
        return True, ""
    except Exception:
        # alternativa: teclas de volume (passos de ~2)
        try:
            atual = 50
            passos = max(1, abs(int(pct) - atual) // 2)
            vk = _VK["vol_up"] if pct > atual else _VK["vol_down"]
            for _ in range(passos):
                _press(vk)
            return True, "ajustado pelas teclas de volume"
        except Exception as exc:
            return False, str(exc)


# ------------------------------------------------------------ tocando agora
def now_playing():
    """SMTC/WinRT se os bindings existirem; senão, o título da janela do
    Spotify desktop. Sem nenhum dos dois, devolve None (degrada)."""
    if not IS_WINDOWS:
        return None
    try:
        faixa = _now_playing_winrt()
        if faixa:
            return faixa
    except Exception:
        pass
    try:
        return _now_playing_titulo_janela()
    except Exception:
        return None


def _janela_spotify():
    """(hwnd, título) da janela principal do Spotify desktop, via
    EnumWindows: enumera as janelas visíveis e fica com a do processo
    Spotify.exe. (None, None) quando não há janela — ex.: o Spotify
    fechado na bandeja (ícones ocultos) não tem janela nenhuma."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    kernel32.OpenProcess.restype = ctypes.c_void_p
    achado = []

    def _callback(hwnd, _lparam):
        if achado:
            return False
        if not user32.IsWindowVisible(hwnd):
            return True
        tam = user32.GetWindowTextLengthW(hwnd)
        if tam <= 0:
            return True
        buf = ctypes.create_unicode_buffer(tam + 1)
        user32.GetWindowTextW(hwnd, buf, tam + 1)
        titulo = buf.value
        if not titulo:
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        # PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        proc = kernel32.OpenProcess(0x1000, False, pid.value)
        if not proc:
            return True
        try:
            nome_buf = ctypes.create_unicode_buffer(1024)
            n = wintypes.DWORD(1024)
            if kernel32.QueryFullProcessImageNameW(
                    proc, 0, nome_buf, ctypes.byref(n)):
                exe = nome_buf.value.replace("/", "\\").rsplit("\\", 1)[-1].lower()
                if exe == "spotify.exe":
                    achado.append((hwnd, titulo))
                    return False
        finally:
            kernel32.CloseHandle(proc)
        return True

    enum_proc = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(_callback)
    user32.EnumWindows(enum_proc, 0)
    return achado[0] if achado else (None, None)


def _titulo_janela_spotify():
    """Título da janela principal do Spotify desktop (ou None)."""
    return _janela_spotify()[1]


_TITULOS_SEM_FAIXA = {"spotify", "spotify premium", "spotify free"}


def _faixa_do_titulo(titulo):
    """Com uma faixa carregada, o título da janela do Spotify desktop é
    "Artista - Música". Tocando ou pausado o título é o mesmo, então
    "tocando" volta None — não dá pra inferir por essa rota (quem sabe
    o estado de verdade é a rota de acessibilidade, abaixo)."""
    if not titulo:
        return None
    texto = titulo.strip()
    if not texto or texto.lower() in _TITULOS_SEM_FAIXA:
        return None
    if " - " in texto:
        artista, nome = texto.split(" - ", 1)
        if nome.strip():
            return {"titulo": nome.strip(), "artista": artista.strip(),
                    "tocando": None}
    return {"titulo": texto, "artista": "", "tocando": None}


def _now_playing_titulo_janela():
    return _faixa_do_titulo(_titulo_janela_spotify())


def _now_playing_winrt():
    # Requer o pacote "winrt" (bindings do Windows Runtime). É opcional:
    # se não estiver instalado, o painel mostra só os controles.
    import asyncio
    from winrt.windows.media.control import \
        GlobalSystemMediaTransportControlsSessionManager as SMTC

    async def _get():
        manager = await SMTC.request_async()
        session = manager.get_current_session()
        if session is None:
            return None
        props = await session.try_get_media_properties_async()
        info = session.get_playback_info()
        status = str(info.playback_status) if info else ""
        return {
            "titulo": props.title or "",
            "artista": props.artist or "",
            "tocando": "Playing" in status or "4" in status,
        }

    return asyncio.run(_get())


# ------------------------------------- estado real via acessibilidade (UIA)
# O Spotify desktop expõe os botões de transporte na árvore de
# acessibilidade (UI Automation): o botão de play/pause chama "Pausar"
# enquanto a música toca e "Reproduzir" quando está pausada; o botão de
# aleatório é alternável e expõe o estado na propriedade Toggle
# (UIA_ToggleToggleStatePropertyId = 30086). É a única rota 100% local
# que enxerga esses estados: o título da janela não distingue tocando
# de pausado, e com o Spotify na BANDEJA não há janela pra ler.
# Tudo aqui é best-effort com cache curto: qualquer falha devolve None
# nos campos e o painel degrada com honestidade, sem inventar estado.

_UA_CACHE_SEG = 1.0
_uia_lock = threading.Lock()
_uia_cache = {"em": 0.0, "valor": None}

_NOMES_PAUSAR = {"pausar", "pause"}
_NOMES_TOCAR = {"reproduzir", "play", "tocar"}
_TRECHO_ALEATORIO = ("aleat", "shuffle", "embaralh")
_TRECHO_REPETIR = ("repet", "repeat")  # o botão de repetir TAMBÉM é toggle: não confundir
_PROP_TOGGLE_STATE = 30086             # UIA_ToggleToggleStatePropertyId
_TIPO_BOTAO = 50000                    # UIA_ButtonControlTypeId
_PADRAO_TOGGLE = 10015                 # TogglePatternId
_LIMITE_ELEMENTOS = 2000               # trava de sanidade pra varredura da árvore


def _variant_struct():
    import ctypes

    class _Union(ctypes.Union):
        _fields_ = [("lVal", ctypes.c_long), ("pDispVal", ctypes.c_void_p)]

    class VARIANT(ctypes.Structure):
        _fields_ = [("vt", ctypes.c_ushort),
                    ("wReserved1", ctypes.c_ushort),
                    ("wReserved2", ctypes.c_ushort),
                    ("wReserved3", ctypes.c_ushort),
                    ("u", _Union)]
    return VARIANT


def _com_release(ptr):
    """IUnknown::Release (vtable[2]) — libera o objeto COM/UIA."""
    import ctypes
    if ptr:
        try:
            _vt_fn(ptr, 2, ctypes.c_ulong)()
        except Exception:
            pass


def _uia_criar_automacao():
    """Cria o objeto CUIAutomation. Devolve o ponteiro (quem chamou libera)."""
    import ctypes
    from ctypes import POINTER, byref, c_void_p
    ole32 = ctypes.windll.ole32
    ole32.CoInitialize(None)
    clsid = _make_guid("{FF48DBA4-60EF-4201-AA87-54103EEF594E}")  # CUIAutomation
    iid = _make_guid("{30CBE57D-D9D0-452A-AB13-7AC5AC4825EE}")    # IUIAutomation
    obj = c_void_p()
    hr = ole32.CoCreateInstance(byref(clsid), None, 1, byref(iid), byref(obj))
    if hr != 0 or not obj:
        raise RuntimeError("CUIAutomation indisponível (hr=0x%x)" % (hr & 0xFFFFFFFF))
    return obj


def _uia_elemento_da_janela(automacao, hwnd):
    """IUIAutomation::ElementFromHandle (vtable[5])."""
    import ctypes
    from ctypes import POINTER, byref, c_void_p
    el = c_void_p()
    fn = _vt_fn(automacao, 5, ctypes.c_long,
                c_void_p, POINTER(c_void_p))
    hr = fn(c_void_p(hwnd), byref(el))
    if hr != 0 or not el:
        raise RuntimeError("ElementFromHandle falhou (hr=0x%x)" % (hr & 0xFFFFFFFF))
    return el


def _uia_condicao_verdadeira(automacao):
    """IUIAutomation::CreateTrueCondition (vtable[17])."""
    import ctypes
    from ctypes import POINTER, byref, c_void_p
    cond = c_void_p()
    fn = _vt_fn(automacao, 17, ctypes.c_long, POINTER(c_void_p))
    hr = fn(byref(cond))
    if hr != 0 or not cond:
        raise RuntimeError("CreateTrueCondition falhou")
    return cond


def _uia_nome(el):
    """IUIAutomationElement::get_CurrentName (vtable[23]) → str ("" se vazio)."""
    import ctypes
    from ctypes import byref, c_void_p
    oleaut = ctypes.windll.oleaut32
    bstr = c_void_p()
    fn = _vt_fn(el, 23, ctypes.c_long, ctypes.POINTER(c_void_p))
    hr = fn(byref(bstr))
    if hr != 0 or not bstr:
        return ""
    try:
        return ctypes.wstring_at(bstr.value) or ""
    finally:
        oleaut.SysFreeString(bstr)


def _uia_tipo_controle(el):
    """IUIAutomationElement::get_CurrentControlType (vtable[21])."""
    import ctypes
    from ctypes import byref, c_int
    val = c_int(0)
    fn = _vt_fn(el, 21, ctypes.c_long, POINTER(c_int))
    if fn(byref(val)) != 0:
        return None
    return val.value


def _uia_toggle_state(el):
    """Estado do Toggle pela propriedade 30086 (GetCurrentPropertyValue,
    vtable[10]): 0=desligado, 1=ligado, 2=indeterminado. None se o
    elemento não expõe a propriedade (não é alternável)."""
    import ctypes
    from ctypes import byref
    VARIANT = _variant_struct()
    var = VARIANT()
    fn = _vt_fn(el, 10, ctypes.c_long, ctypes.c_int,
                ctypes.POINTER(VARIANT))
    hr = fn(_PROP_TOGGLE_STATE, byref(var))
    if hr != 0 or var.vt != 3:  # VT_I4
        return None
    return var.u.lVal


def _uia_varrer_botoes(automacao, raiz):
    """Acha os botões de transporte na árvore do Spotify.
    Devolve {"tocando": bool|None, "aleatorio": bool|None,
             "el_aleatorio": ptr|None} — quem chamou libera el_aleatorio
    (e os demais ponteiros) quando não precisar mais."""
    import ctypes
    from ctypes import POINTER, byref, c_void_p
    out = {"tocando": None, "aleatorio": None, "el_aleatorio": None}
    cond = _uia_condicao_verdadeira(automacao)
    arr = c_void_p()
    try:
        # IUIAutomationElement::FindAll (vtable[6]), escopo Descendants=4
        fn = _vt_fn(raiz, 6, ctypes.c_long, ctypes.c_int, c_void_p,
                    POINTER(c_void_p))
        hr = fn(4, cond, byref(arr))
        if hr != 0 or not arr:
            return out
        try:
            # IUIAutomationElementArray::get_Length (vtable[3])
            total = ctypes.c_int(0)
            fn_len = _vt_fn(arr, 3, ctypes.c_long, POINTER(ctypes.c_int))
            if fn_len(byref(total)) != 0:
                return out
            # IUIAutomationElementArray::GetElement (vtable[4])
            fn_get = _vt_fn(arr, 4, ctypes.c_long, ctypes.c_int,
                            POINTER(c_void_p))
            for i in range(min(total.value, _LIMITE_ELEMENTOS)):
                el = c_void_p()
                if fn_get(i, byref(el)) != 0 or not el:
                    continue
                try:
                    if _uia_tipo_controle(el) != _TIPO_BOTAO:
                        continue
                    nome = _uia_nome(el).strip().lower()
                    if not nome:
                        continue
                    if out["tocando"] is None:
                        if nome in _NOMES_PAUSAR:
                            out["tocando"] = True
                            continue
                        if nome in _NOMES_TOCAR:
                            out["tocando"] = False
                            continue
                    if out["el_aleatorio"] is None:
                        if (any(t in nome for t in _TRECHO_ALEATORIO)
                                and not any(t in nome for t in _TRECHO_REPETIR)):
                            estado = _uia_toggle_state(el)
                            if estado is not None:
                                out["aleatorio"] = estado != 0
                                out["el_aleatorio"] = el
                                el = None  # posse transferida pro chamador
                finally:
                    _com_release(el)
                if out["tocando"] is not None and out["el_aleatorio"] is not None:
                    break
        finally:
            _com_release(arr)
    finally:
        _com_release(cond)
    return out


def _uia_ler(hwnd):
    """Leitura crua (sem cache) dos estados na janela do Spotify."""
    automacao = _uia_criar_automacao()
    try:
        raiz = _uia_elemento_da_janela(automacao, hwnd)
        try:
            achados = _uia_varrer_botoes(automacao, raiz)
            _com_release(achados.get("el_aleatorio"))
            return {"tocando": achados["tocando"],
                    "aleatorio": achados["aleatorio"]}
        finally:
            _com_release(raiz)
    finally:
        _com_release(automacao)


def _uia_estado(hwnd):
    """Leitura com cache curto (o painel consulta o estado a cada 1,5 s;
    a varredura da árvore não precisa rodar em toda consulta)."""
    if not hwnd:
        return None
    import time as _time
    agora = _time.monotonic()
    with _uia_lock:
        if agora - _uia_cache["em"] < _UA_CACHE_SEG:
            return _uia_cache["valor"]
    try:
        valor = _uia_ler(hwnd)
    except Exception:
        valor = None
    with _uia_lock:
        _uia_cache["em"] = agora
        _uia_cache["valor"] = valor
    return valor


def _uia_invalidar_cache():
    with _uia_lock:
        _uia_cache["em"] = 0.0
        _uia_cache["valor"] = None


def toggle_shuffle():
    """Alterna o aleatório CLICANDO no botão real do Spotify via
    TogglePattern. Retorna (ok, erro, novo_estado|None).
    Sem janela (bandeja) ou sem o padrão no elemento: ok=False com o
    motivo — NUNCA finge que alternou."""
    if not IS_WINDOWS:
        return False, "aleatório indisponível: só funciona no Windows", None
    hwnd, _titulo = _janela_spotify()
    if not hwnd:
        return (False,
                "aleatório indisponível: o Spotify está sem janela "
                "(na bandeja não dá pra alternar pelo controle local)",
                None)
    automacao = None
    raiz = None
    try:
        automacao = _uia_criar_automacao()
        raiz = _uia_elemento_da_janela(automacao, hwnd)
        achados = _uia_varrer_botoes(automacao, raiz)
        el = achados.get("el_aleatorio")
        if not el:
            return (False,
                    "aleatório indisponível: não achei o botão de "
                    "aleatório na janela do Spotify", None)
        try:
            import ctypes
            from ctypes import POINTER, byref, c_void_p
            iid_toggle = _make_guid("{3076BC0D-5316-434A-806B-C9B4ECFD60A1}")
            padrao = c_void_p()
            # GetCurrentPatternAs (vtable[14])
            fn = _vt_fn(el, 14, ctypes.c_long, ctypes.c_int,
                        POINTER(type(iid_toggle)), POINTER(c_void_p))
            hr = fn(_PADRAO_TOGGLE, byref(iid_toggle), byref(padrao))
            if hr != 0 or not padrao:
                return (False,
                        "aleatório indisponível: o botão não expõe o "
                        "padrão de alternar (Toggle)", None)
            try:
                # ITogglePattern::Toggle (vtable[3])
                fn_t = _vt_fn(padrao, 3, ctypes.c_long)
                if fn_t() != 0:
                    return False, "o Spotify recusou alternar o aleatório", None
            finally:
                _com_release(padrao)
        finally:
            _com_release(el)
    except Exception as exc:
        return False, "aleatório indisponível: %s" % exc, None
    finally:
        _com_release(raiz)
        _com_release(automacao)
    # confere o estado novo depois do clique (sem confiar no cache)
    import time as _time
    _time.sleep(0.35)
    _uia_invalidar_cache()
    novo = _uia_estado(hwnd)
    return True, "", (novo or {}).get("aleatorio")


# ------------------------------------------------------- Spotify aberto?
def spotify_aberto():
    """True se o app do Spotify desktop está aberto (processo rodando)."""
    if not IS_WINDOWS:
        return False
    try:
        return _spotify_processo_rodando()
    except Exception:
        return False


def _spotify_processo_rodando():
    import ctypes
    from ctypes import wintypes

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_void_p),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", wintypes.LONG),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", ctypes.c_wchar * 260),
        ]

    kernel32 = ctypes.windll.kernel32
    kernel32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snap = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)  # SNAPPROCESS
    if not snap or snap == ctypes.c_void_p(-1).value:
        return False
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            if entry.szExeFile.lower() == "spotify.exe":
                return True
            ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
        return False
    finally:
        kernel32.CloseHandle(snap)


# ------------------------------------------------------------ abrir URI
def abrir_uri(uri):
    """Abre uma URI no app associado do Windows (ex.: spotify:playlist:…,
    que o Spotify desktop assume e carrega)."""
    if not IS_WINDOWS:
        return False, "abrir playlist só funciona no Windows"
    try:
        os.startfile(uri)  # URI vem do config.json local, escrito pelo usuário
        return True, ""
    except Exception as exc:
        return False, str(exc)


# ---------------------------------------------------------- estado geral
def spotify_estado():
    """Retrato completo e HONESTO do Spotify pro estado do painel:
    {"aberto", "faixa", "tocando", "aleatorio", "na_bandeja"}.
    - aberto: o processo Spotify.exe está rodando (mesmo na bandeja);
    - faixa: {"titulo", "artista", "tocando"} ou None;
    - tocando: True/False quando alguma rota sabe o estado de verdade
      (acessibilidade ou SMTC); None = ninguém sabe — o painel mostra
      "Pause/Play" em vez de chutar;
    - aleatorio: True/False via acessibilidade; None = não deu pra ler;
    - na_bandeja: rodando mas SEM janela (fechado pros ícones ocultos) —
      nesse caso faixa/tocando/aleatorio voltam None porque não existe
      rota local que enxergue o Spotify sem janela (ver NOTAS.md)."""
    vazio = {"aberto": False, "faixa": None, "tocando": None,
             "aleatorio": None, "na_bandeja": False}
    if not IS_WINDOWS:
        return dict(vazio)
    try:
        aberto = spotify_aberto()
    except Exception:
        aberto = False
    hwnd, titulo = (None, None)
    try:
        hwnd, titulo = _janela_spotify()
    except Exception:
        pass
    faixa = None
    try:
        faixa = _now_playing_winrt()
    except Exception:
        faixa = None
    if not faixa:
        faixa = _faixa_do_titulo(titulo)
    uia = None
    if hwnd:
        try:
            uia = _uia_estado(hwnd)
        except Exception:
            uia = None
    tocando = None
    if faixa and faixa.get("tocando") is not None:
        tocando = faixa["tocando"]
    if uia and uia.get("tocando") is not None:
        tocando = uia["tocando"]  # acessibilidade é a fonte mais direta
    return {
        "aberto": bool(aberto),
        "faixa": faixa,
        "tocando": tocando,
        "aleatorio": (uia or {}).get("aleatorio"),
        "na_bandeja": bool(aberto and not hwnd),
    }


# --------------------------------------------------------------- soundboard
_mci_alias = "deckweb_som"


def listar_sons(pasta):
    if not pasta or not os.path.isdir(pasta):
        return []
    exts = (".mp3", ".wav", ".ogg", ".m4a")
    return sorted(f for f in os.listdir(pasta) if f.lower().endswith(exts))


def tocar_som(pasta, nome):
    caminho = os.path.join(pasta, nome)
    if not os.path.isfile(caminho):
        return False, "arquivo não encontrado"
    if not IS_WINDOWS:
        return False, "soundboard toca no PC com Windows"
    try:
        if nome.lower().endswith(".wav"):
            import winsound
            winsound.PlaySound(caminho, winsound.SND_FILENAME | winsound.SND_ASYNC)
            return True, ""
        import ctypes
        mci = ctypes.windll.winmm.mciSendStringW
        mci('close %s' % _mci_alias, None, 0, 0)
        r = mci('open "%s" type mpegvideo alias %s' % (caminho, _mci_alias), None, 0, 0)
        if r != 0:
            return False, "MCI não abriu o arquivo (erro %d)" % r
        r = mci('play %s' % _mci_alias, None, 0, 0)
        if r != 0:
            return False, "MCI não tocou o arquivo (erro %d)" % r
        return True, ""
    except Exception as exc:
        return False, str(exc)
