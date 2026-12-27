/* Deck Web — painel real. Fala só com o agente local (mesma origem). */
"use strict";

/* ------------------------------------------------------------------ ícones */
const ICONS = {
  play: '<polygon points="6 4 20 12 6 20" fill="currentColor" stroke="none"/>',
  pause: '<rect x="6" y="4" width="4" height="16" fill="currentColor" stroke="none"/><rect x="14" y="4" width="4" height="16" fill="currentColor" stroke="none"/>',
  stop: '<rect x="6" y="6" width="12" height="12" fill="currentColor" stroke="none"/>',
  mic: '<path d="M12 2a3 3 0 0 1 3 3v6a3 3 0 0 1-6 0V5a3 3 0 0 1 3-3z"/><path d="M5 11a7 7 0 0 0 14 0"/><path d="M12 18v4"/>',
  micOff: '<path d="M12 2a3 3 0 0 1 3 3v6a3 3 0 0 1-6 0V5a3 3 0 0 1 3-3z"/><path d="M5 11a7 7 0 0 0 14 0"/><path d="M12 18v4"/><line x1="3" y1="3" x2="21" y2="21"/>',
  video: '<rect x="2" y="6" width="13" height="12" rx="2"/><polygon points="15 10 22 7 22 17 15 14"/>',
  videoOff: '<rect x="2" y="6" width="13" height="12" rx="2"/><polygon points="15 10 22 7 22 17 15 14"/><line x1="3" y1="3" x2="21" y2="21"/>',
  bell: '<path d="M18 8a6 6 0 1 0-12 0c0 7-3 8-3 8h18s-3-1-3-8"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
  bellOff: '<path d="M18 8a6 6 0 1 0-12 0c0 7-3 8-3 8h18s-3-1-3-8"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/><line x1="3" y1="3" x2="21" y2="21"/>',
  bellRing: '<path d="M18 8a6 6 0 1 0-12 0c0 7-3 8-3 8h18s-3-1-3-8"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/><path d="M2 8c0-2.2.9-4.2 2.3-5.7"/><path d="M22 8c0-2.2-.9-4.2-2.3-5.7"/>',
  scissors: '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><line x1="20" y1="4" x2="8.12" y2="15.88"/><line x1="14.47" y1="14.48" x2="20" y2="20"/><line x1="8.12" y1="8.12" x2="12" y2="12"/>',
  music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  vol: '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/><path d="M18.6 5.4a9 9 0 0 1 0 13.2"/>',
  volX: '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19"/><line x1="22" y1="9" x2="16" y2="15"/><line x1="16" y1="9" x2="22" y2="15"/>',
  next: '<polygon points="5 4 15 12 5 20" fill="currentColor" stroke="none"/><line x1="19" y1="5" x2="19" y2="19"/>',
  prev: '<polygon points="19 4 9 12 19 20" fill="currentColor" stroke="none"/><line x1="5" y1="5" x2="5" y2="19"/>',
  shuffle: '<path d="M2 18h4l10-12h4"/><path d="M2 6h4l2.5 3"/><path d="M12.5 15L16 18h4"/><path d="M17 3l3 3-3 3"/><path d="M17 15l3 3-3 3"/>',
  repeat: '<path d="M17 2l4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/>',
  heart: '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7z"/>',
  list: '<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/>',
  monitor: '<rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/>',
  mega: '<path d="M3 11l18-7-4 16-6-4-3 4v-6z"/><path d="M11 16l-4-1"/>',
  msg: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  hash: '<line x1="4" y1="9" x2="20" y2="9"/><line x1="4" y1="15" x2="20" y2="15"/><line x1="10" y1="3" x2="8" y2="21"/><line x1="16" y1="3" x2="14" y2="21"/>',
  zap: '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10"/>',
  radio: '<circle cx="12" cy="12" r="2"/><path d="M7.5 7.5a6.4 6.4 0 0 0 0 9"/><path d="M16.5 7.5a6.4 6.4 0 0 1 0 9"/><path d="M4.6 4.6a10.5 10.5 0 0 0 0 14.8"/><path d="M19.4 4.6a10.5 10.5 0 0 1 0 14.8"/>'
};
function icon(name) {
  return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (ICONS[name] || ICONS.music) + "</svg>";
}

/* ------------------------------------------------------------------ estado */
const $ = (s) => document.querySelector(s);
let token = localStorage.getItem("deckweb.token") || "";
let S = null;                 // último estado vindo do agente
let S_at = 0;                 // quando ele chegou (ms)
let prevLive = null;
let mode = "full";
let sigScenes = "", sigSons = "", sigPlaylists = "";
const dragging = {};          // faders sendo arrastados

function feedback(texto, cmd) {
  $("#feedback-text").textContent = texto;
  $("#feedback-cmd").textContent = cmd || "";
}

async function api(path, opts) {
  opts = opts || {};
  opts.headers = Object.assign({"Content-Type": "application/json"}, opts.headers || {});
  if (token) opts.headers["X-Deck-Token"] = token;
  const resp = await fetch(path, opts);
  if (resp.status === 401) { showPair(); throw new Error("não pareado"); }
  return resp.json();
}

async function sendCmd(cmd, args) {
  try {
    const r = await api("/api/cmd", {method: "POST", body: JSON.stringify({cmd, args: args || {}})});
    feedback((r.ok ? "" : "⚠ ") + (r.mensagem || ""), cmd);
    refresh();
    return r.ok;
  } catch (e) {
    feedback("⚠ sem conexão com o agente", cmd);
    return false;
  }
}

/* ------------------------------------------------------------------ pareamento */
function showPair() {
  token = "";
  localStorage.removeItem("deckweb.token");
  $("#pair-screen").hidden = false;
}
async function doPair() {
  const codigo = $("#pair-code").value.trim();
  const nome = $("#pair-name").value.trim();
  $("#pair-error").textContent = "";
  try {
    const resp = await fetch("/api/pair", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({codigo, nome})
    });
    const r = await resp.json();
    if (r.token) {
      token = r.token;
      localStorage.setItem("deckweb.token", token);
      $("#pair-screen").hidden = true;
      feedback("Aparelho pareado. Bem-vindo ao deck!");
      refresh();
    } else {
      $("#pair-error").textContent = r.erro || "código inválido";
    }
  } catch (e) {
    $("#pair-error").textContent = "não consegui falar com o agente — confira o Wi-Fi";
  }
}
$("#pair-btn").addEventListener("click", doPair);
$("#pair-code").addEventListener("keydown", (e) => { if (e.key === "Enter") doPair(); });
if (!token) $("#pair-screen").hidden = false;

/* ------------------------------------------------------------------ sessões */
const CONTROLS = [
  {grupo: "Transmissão", itens: [["live-start", "Iniciar live"], ["live-end", "Encerrar live"]]},
  {grupo: "Cenas/Telas", itens: [["scene-inicio", "Tela · Live Iniciando"], ["scene-gameplay", "Tela 1 · Gameplay"], ["scene-pc", "Tela 2 · Tela PC"], ["scene-pausa", "Tela · Pausa"], ["scene-fim", "Tela · Encerramento"]]},
  {grupo: "Áudio e dispositivos", itens: [["mic", "Microfone"], ["cam", "Câmera"], ["discord", "Áudio do Discord"]]},
  {grupo: "Interação", itens: [["alerts", "Alertas — mutar sons"], ["alert-test", "Testar alerta"], ["clip", "Marcar clipe"]]},
  {grupo: "Sons e música", itens: [["sounds", "Efeitos sonoros"], ["spotify", "Spotify"]]},
  {grupo: "Painel", itens: [["monitor", "Monitor de programa"], ["audio-meters", "Medidores e volumes de áudio"]]}
];
const CTL_LABEL = {};
CONTROLS.forEach(g => g.itens.forEach(([id, label]) => { CTL_LABEL[id] = label; }));
const CTL_IDS = Object.keys(CTL_LABEL);

function ctlAll(on) { const o = {}; CTL_IDS.forEach(id => { o[id] = on; }); return o; }
function defaultSessions() {
  const principal = ctlAll(true);
  principal["scene-pausa"] = false;
  principal["discord"] = false;
  const enxuta = ctlAll(false);
  ["live-start", "live-end", "scene-inicio", "scene-gameplay", "scene-pc",
   "mic", "cam", "clip", "audio-meters"].forEach(id => { enxuta[id] = true; });
  return [
    {id: "s1", nome: "Live — principal", ctl: principal},
    {id: "s2", nome: "Live Completa", ctl: ctlAll(true)},
    {id: "s3", nome: "Só gameplay — enxuta", ctl: enxuta}
  ];
}
/* Sessões salvas podem trazer controles que não existem mais (ex.: os
   do Loki, removidos do deck): ids desconhecidos são IGNORADOS na
   carga — a sessão abre normal, sem o controle removido, e o restante
   volta exatamente como ele deixou (preset). */
function sanitizeCtl(ctl) {
  const out = {};
  if (ctl && typeof ctl === "object") {
    Object.keys(ctl).forEach(id => {
      if (CTL_LABEL[id]) out[id] = ctl[id] !== false;
    });
  }
  CTL_IDS.forEach(id => { if (!(id in out)) out[id] = true; });
  return out;
}
function sanitizeSessions(list) {
  if (!Array.isArray(list)) return null;
  const out = [];
  list.forEach(s => {
    if (!s || typeof s !== "object" || !s.id) return;
    out.push({
      id: String(s.id),
      nome: (typeof s.nome === "string" && s.nome) ? s.nome : "Sessão",
      ctl: sanitizeCtl(s.ctl)
    });
  });
  return out.length ? out : null;
}

let sessions, activeSessionId;
try {
  const saved = JSON.parse(localStorage.getItem("deckweb.sessions.v1") || "null");
  if (saved) {
    sessions = sanitizeSessions(saved.list);
    if (sessions) activeSessionId = saved.active;
  }
} catch (e) { /* usa o padrão */ }
if (!sessions) { sessions = defaultSessions(); activeSessionId = "s1"; }
if (!sessions.find(s => s.id === activeSessionId)) activeSessionId = sessions[0].id;

function saveSessions() {
  localStorage.setItem("deckweb.sessions.v1", JSON.stringify({list: sessions, active: activeSessionId}));
}
function activeSession() { return sessions.find(s => s.id === activeSessionId); }
function ctlOn(id) { const s = activeSession(); return !s || s.ctl[id] !== false; }

function applySession() {
  const s = activeSession();
  document.querySelectorAll("[data-ctl]").forEach(el => {
    const id = el.getAttribute("data-ctl");
    if (s.ctl[id] === false) el.setAttribute("data-control-hidden", "");
    else el.removeAttribute("data-control-hidden");
  });
  // aba Sons some só se os efeitos sonoros estiverem desligados na sessão
  const tabSoundsOff = !ctlOn("sounds");
  $("#tab-btn-sounds").toggleAttribute("data-control-hidden", tabSoundsOff);
  if (tabSoundsOff && !$("#tab-sounds").hidden) selectTab("live");
  // chips: só o nome da sessão (tocar ativa)
  const chips = $("#session-chips");
  chips.innerHTML = "";
  sessions.forEach(sess => {
    const b = document.createElement("button");
    b.textContent = sess.nome;
    b.setAttribute("aria-pressed", sess.id === activeSessionId ? "true" : "false");
    b.addEventListener("click", () => {
      activeSessionId = sess.id; saveSessions(); applySession(); renderSessionEditor();
      feedback("Sessão ativa: " + sess.nome);
    });
    chips.appendChild(b);
  });
}

function renderSessionEditor() {
  const wrap = $("#session-controls");
  wrap.innerHTML = "";
  const s = activeSession();
  CONTROLS.forEach(g => {
    const div = document.createElement("div");
    div.className = "ctl-group";
    div.innerHTML = "<h4>" + g.grupo + "</h4>";
    g.itens.forEach(([id, label]) => {
      const on = s.ctl[id] !== false;
      const row = document.createElement("div");
      row.className = "ctl-row";
      row.innerHTML = "<span>" + label + "</span>";
      const sw = document.createElement("span");
      sw.className = "switch";
      sw.innerHTML = '<button role="switch" aria-checked="' + on + '" aria-label="' + label + '"></button>';
      sw.querySelector("button").addEventListener("click", () => {
        s.ctl[id] = !(s.ctl[id] !== false);
        saveSessions(); applySession(); renderSessionEditor();
        feedback("Controle '" + label + "' " + (s.ctl[id] ? "ativado" : "desativado") + " na sessão " + s.nome);
      });
      row.appendChild(sw);
      div.appendChild(row);
    });
    wrap.appendChild(div);
  });
}
$("#session-config-btn").addEventListener("click", () => {
  const card = $("#config-card");
  const open = card.hidden;
  card.hidden = !open;
  const btn = $("#session-config-btn");
  btn.textContent = open ? "Fechar" : "Configurar";
  btn.classList.toggle("open", open);
  // tela EXCLUSIVA de configuração: com o cartão aberto, todo o resto
  // do painel some (só a barra de cima e o cartão ficam); fechar volta
  // ao painel normal
  document.body.classList.toggle("config-sessao", open);
  if (open) renderSessionEditor();
});
$("#session-new").addEventListener("click", () => {
  const nome = $("#new-session-name").value.trim() || ("Nova sessão " + (sessions.length + 1));
  const sess = {id: "s" + Date.now(), nome, ctl: ctlAll(true)};
  sessions.push(sess); activeSessionId = sess.id;
  $("#new-session-name").value = "";
  saveSessions(); applySession(); renderSessionEditor();
  feedback("Sessão criada: " + nome + " (tudo ativo)");
});
$("#session-dup").addEventListener("click", () => {
  const s = activeSession();
  const copia = {id: "s" + Date.now(), nome: s.nome + " (cópia)", ctl: Object.assign({}, s.ctl)};
  sessions.push(copia); activeSessionId = copia.id;
  saveSessions(); applySession(); renderSessionEditor();
  feedback("Sessão duplicada: " + copia.nome);
});
$("#session-del").addEventListener("click", () => {
  if (sessions.length <= 1) { feedback("⚠ precisa existir pelo menos uma sessão"); return; }
  const s = activeSession();
  sessions = sessions.filter(x => x.id !== s.id);
  activeSessionId = sessions[0].id;
  saveSessions(); applySession(); renderSessionEditor();
  feedback("Sessão excluída: " + s.nome);
});

/* ------------------------------------------------------------------ abas */
function selectTab(nome) {
  document.querySelectorAll(".tabs [data-tab]").forEach(b =>
    b.setAttribute("aria-selected", b.getAttribute("data-tab") === nome ? "true" : "false"));
  $("#tab-live").hidden = nome !== "live";
  $("#tab-sounds").hidden = nome !== "sounds";
  $("#tab-spotify").hidden = nome !== "spotify";
}
document.querySelectorAll(".tabs [data-tab]").forEach(b =>
  b.addEventListener("click", () => selectTab(b.getAttribute("data-tab"))));

/* ------------------------------------------------------------------ modos */
function setMode(novo, silencioso) {
  mode = novo;
  $("#full-mode").hidden = novo !== "full";
  $("#compact-mode").hidden = novo !== "compact";
  $("#mode-full").setAttribute("aria-pressed", novo === "full" ? "true" : "false");
  $("#mode-compact").setAttribute("aria-pressed", novo === "compact" ? "true" : "false");
  if (!silencioso) feedback(novo === "compact" ? "Modo compacto" : "Painel completo");
}
$("#mode-full").addEventListener("click", () => setMode("full"));
$("#mode-compact").addEventListener("click", () => setMode("compact"));
$("#back-full").addEventListener("click", () => setMode("full"));

/* ------------------------------------------------------------------ tiles */
function tile(opts) {
  const b = document.createElement("button");
  b.className = "tile" + (opts.wide ? " wide" : "");
  if (opts.ac) b.setAttribute("data-ac", opts.ac);
  if (opts.ctl) b.setAttribute("data-ctl", opts.ctl);
  b.innerHTML = icon(opts.icon) + '<span class="t-label">' + opts.label + "</span>" +
                '<span class="t-sub">' + (opts.sub || "") + "</span>" +
                (opts.pill ? '<span class="pill ' + opts.pillCls + '">' + opts.pill + "</span>" : "");
  if (opts.onClick) b.addEventListener("click", opts.onClick);
  return b;
}
function setTile(b, opts) {
  if (!b) return;
  b.querySelector(".t-label").textContent = opts.label;
  b.querySelector(".t-sub").textContent = opts.sub || "";
  b.classList.toggle("is-active", !!opts.active);
  b.classList.toggle("is-off", !!opts.off);
  let pill = b.querySelector(".pill");
  if (opts.pill) {
    if (!pill) { pill = document.createElement("span"); b.appendChild(pill); }
    pill.className = "pill " + (opts.pillCls || "");
    pill.textContent = opts.pill;
  } else if (pill) pill.remove();
  const ic = b.querySelector("svg");
  if (ic && opts.icon) { const tmp = document.createElement("span"); tmp.innerHTML = icon(opts.icon); b.replaceChild(tmp.firstChild, ic); }
}

const SCENE_META = [
  {key: "scene-inicio", test: n => /in[ií]ci|começ|abertura/i.test(n), label: "Live Iniciando", sub: "cena de abertura", ac: "blue", icon: "play"},
  {key: "scene-gameplay", test: n => /gameplay|jogo/i.test(n), label: "Gameplay", sub: "jogo + câmera", ac: "blue", icon: "monitor"},
  {key: "scene-pc", test: n => /tela pc|desktop|pc/i.test(n), label: "Tela PC", sub: "desktop", ac: "blue", icon: "monitor"},
  {key: "scene-pausa", test: n => /pausa|volto|be right|brb/i.test(n), label: "Pausa", sub: "“já volto”", ac: "blue", icon: "bell"},
  {key: "scene-fim", test: n => /encerr|fim|final|obrigad/i.test(n), label: "Encerramento", sub: "tela final", ac: "blue", icon: "heart"}
];
function sceneMeta(nome) {
  for (const m of SCENE_META) if (m.test(nome)) return m;
  return {key: null, label: nome, sub: "cena do OBS", ac: "blue", icon: "monitor"};
}

let el = {};  // referências dos tiles dinâmicos
function buildLiveGrid() {
  const grid = $("#grid-live");
  grid.innerHTML = "";
  // NÃO zerar o `el` inteiro: ele guarda também os tiles de outras
  // grades (Spotify, compacto…) — zerar apagava as referências e o
  // render parava de atualizar aqueles botões depois de um rebuild.
  el.stream = tile({wide: true, ac: "green", icon: "play", label: "INICIAR LIVE", sub: "entra na tela de início",
    onClick: () => {
      if (S && S.live.ativa) sendCmd("stream.stop");
      else sendCmd("stream.start");
    }});
  grid.appendChild(el.stream);
  el.scenes = {};
  (S ? S.cenas : []).forEach(nome => {
    const m = sceneMeta(nome);
    const t = tile({ac: m.ac, icon: m.icon, label: m.label, sub: m.sub, ctl: m.key || undefined,
      onClick: () => sendCmd("scene.set", {nome})});
    el.scenes[nome] = t;
    grid.appendChild(t);
  });
  el.mic = tile({ac: "red", icon: "mic", label: "Microfone", sub: "ligado — tocar p/ mutar", ctl: "mic",
    onClick: () => sendCmd("mic.toggle")});
  grid.appendChild(el.mic);
  el.alerts = tile({ac: "red", icon: "bell", label: "Alertas", sub: "sons ligados", ctl: "alerts",
    onClick: () => sendCmd("alerts.toggle")});
  grid.appendChild(el.alerts);
  el.cam = tile({ac: "violet", icon: "video", label: "Câmera", sub: "ligada", ctl: "cam",
    onClick: () => sendCmd("camera.toggle")});
  grid.appendChild(el.cam);
  el.alertTest = tile({ac: "amber", icon: "bellRing", label: "Testar alerta", sub: "seguidor novo", ctl: "alert-test",
    onClick: async () => { if (await sendCmd("alert.test")) showAlertPop(); }});
  grid.appendChild(el.alertTest);
  el.clip = tile({ac: "pink", icon: "scissors", label: "Marcar clipe", sub: "últimos 30s", ctl: "clip",
    onClick: async () => { if (await sendCmd("clip.save")) showClipFlash(); }});
  grid.appendChild(el.clip);
  el.discord = tile({wide: true, ac: "discord", icon: "volX", label: "Áudio do Discord", sub: "só você ouve — a live NÃO ouve seu colega",
    pill: "BLOQUEADO NA LIVE", pillCls: "blocked", ctl: "discord",
    onClick: () => sendCmd("discord.toggle")});
  grid.appendChild(el.discord);
}

function buildSoundsGrid() {
  const grid = $("#grid-sounds");
  grid.innerHTML = "";
  el.sounds = {};
  (S ? S.sons : []).forEach(nome => {
    const label = nome.replace(/\.[^.]+$/, "");
    const t = tile({ac: "amber", icon: "vol", label, sub: "efeito sonoro", ctl: "sounds",
      onClick: () => sendCmd("sound.play", {nome})});
    el.sounds[nome] = t;
    grid.appendChild(t);
  });
  if (S && !S.sons.length) {
    const vazio = document.createElement("p");
    vazio.className = "note";
    vazio.setAttribute("data-ctl", "sounds");
    vazio.textContent = "Nenhum som na pasta de sons do PC ainda — coloque arquivos .mp3/.wav na pasta 'sons' do Deck Web.";
    grid.appendChild(vazio);
  }
}

function buildSpotifyGrid() {
  // Layout definido no projeto: Anterior | Pause/Play | Próxima na MESMA
  // fileira e do MESMO tamanho; Aleatório sozinho ABAIXO da fileira.
  // O botão do meio é um toggle com estado real (render): tocando →
  // "⏸ Pause"; pausado → "▶ Play"; estado desconhecido → "Pause/Play"
  // (nunca um estado falso). Repetir/Curtir/Fila não existem aqui —
  // não funcionam no controle local, sem a API do Spotify.
  const grid = $("#grid-spotify");
  grid.innerHTML = "";
  el.spPrev = tile({ac: "spotify", icon: "prev", label: "Anterior", sub: "volta a faixa",
    onClick: () => sendCmd("media.prev")});
  el.spPlay = tile({ac: "spotify", icon: "play", label: "Pause/Play", sub: "tocar ou pausar",
    onClick: () => sendCmd("media.playpause")});
  el.spNext = tile({ac: "spotify", icon: "next", label: "Próxima", sub: "pula a faixa",
    onClick: () => sendCmd("media.next")});
  [el.spPrev, el.spPlay, el.spNext].forEach(t => grid.appendChild(t));
  const extra = $("#grid-spotify-extra");
  extra.innerHTML = "";
  el.spShuffle = tile({ac: "spotify", icon: "shuffle", label: "Aleatório", sub: "estado indisponível no controle local",
    onClick: () => sendCmd("media.shuffle")});
  extra.appendChild(el.spShuffle);
}

/* ---------------- playlists: grade, seleção e músicas ----------------
   As playlists vêm do estado: da API do Spotify quando a conta está
   conectada ([{id, nome, uri}] da biblioteca dele) ou da lista do
   config como reserva (id vazio). Como são MUITAS (a dele tem 53),
   ele pode ESCOLHER quais aparecem na grade: a escolha é um preset
   salvo NESTE aparelho (localStorage, mesmo padrão das Sessões) e
   volta igual ao fechar e reabrir o deck. Sem escolha salva
   (plSelection === null), a grade mostra todas. A seleção é por URI
   (estável entre API e config); URIs que não existem mais na lista
   atual são ignoradas na leitura e descartadas ao salvar — seleção
   antiga nunca quebra a grade. */
const PL_SEL_KEY = "deckweb.playlists.sel.v1";
let plSelection = null;
try {
  const raw = localStorage.getItem(PL_SEL_KEY);
  if (raw !== null) {
    const parsed = JSON.parse(raw);
    if (Array.isArray(parsed)) {
      plSelection = parsed.filter(u => typeof u === "string");
    }
  }
} catch (e) { /* sem seleção salva: mostra todas */ }
function savePlSelection() {
  try {
    if (plSelection === null) localStorage.removeItem(PL_SEL_KEY);
    else localStorage.setItem(PL_SEL_KEY, JSON.stringify(plSelection));
  } catch (e) { /* aparelho sem storage: a grade segue com todas */ }
}
function plKey(p) { return p.uri ? p.uri : "nome:" + p.nome; }
function playlistsTodas() {
  const pls = S && S.spotify ? S.spotify.playlists : null;
  if (!Array.isArray(pls)) return [];
  return pls
    .map(p => (typeof p === "string" ? {id: "", nome: p, uri: ""} : p))
    .filter(p => p && p.nome);
}
function playlistsVisiveis() {
  const todas = playlistsTodas();
  if (!plSelection) return todas;
  const marcadas = new Set(plSelection);
  return todas.filter(p => marcadas.has(plKey(p)));
}

function buildPlaylists() {
  const grid = $("#grid-playlists");
  if (!grid) return;
  grid.innerHTML = "";
  const todas = playlistsTodas();
  const visiveis = playlistsVisiveis();
  const empty = $("#playlists-empty");
  if (empty) {
    if (!todas.length) {
      empty.hidden = false;
      empty.textContent = "Nenhuma playlist disponível — conecte o Spotify pela API (passo 8 do TUTORIAL) ou cadastre playlists no config.json do PC.";
    } else if (!visiveis.length) {
      empty.hidden = false;
      empty.textContent = "Nenhuma playlist marcada — toque em “Escolher playlists” e marque as que você quer ver na grade.";
    } else {
      empty.hidden = true;
    }
  }
  visiveis.forEach(p => {
    const viaApi = !!(S && S.spotify && S.spotify.conectada && p.id);
    const t = tile({ac: "spotify", icon: "list", label: p.nome,
      sub: viaApi ? "ver as músicas" : "abrir e tocar no PC",
      onClick: () => {
        if (viaApi) abrirPlaylist(p);
        else sendCmd("media.playlist", {indice: todas.indexOf(p)});
      }});
    grid.appendChild(t);
  });
  renderPlaylistPicker();
}

/* seletor "Escolher playlists": lista TODAS com interruptor; só as
   marcadas aparecem na grade principal */
/* seletor "Escolher playlists": lista TODAS com interruptor; só as
   marcadas aparecem na grade principal. A busca filtra por nome
   (ignora acento e caixa) e o "Desmarcar todas" zera a seleção. */
let plQuery = "";
function plNorm(s) {
  return (s || "").toLowerCase().normalize("NFD")
    .replace(/[̀-ͯ]/g, "");
}
function renderPlaylistPicker() {
  const list = $("#playlist-picker-list");
  if (!list) return;
  list.innerHTML = "";
  const q = plNorm(plQuery.trim());
  let mostradas = 0;
  playlistsTodas().forEach(p => {
    if (q && !plNorm(p.nome).includes(q)) return;
    mostradas++;
    const on = !plSelection || plSelection.includes(plKey(p));
    const row = document.createElement("div");
    row.className = "ctl-row";
    const span = document.createElement("span");
    span.textContent = p.nome;
    row.appendChild(span);
    const sw = document.createElement("span");
    sw.className = "switch";
    const btn = document.createElement("button");
    btn.setAttribute("role", "switch");
    btn.setAttribute("aria-checked", on ? "true" : "false");
    btn.setAttribute("aria-label", p.nome);
    btn.addEventListener("click", () => alternarPlaylist(p));
    sw.appendChild(btn);
    row.appendChild(sw);
    list.appendChild(row);
  });
  if (!mostradas) {
    const vazio = document.createElement("p");
    vazio.className = "spotify-note";
    vazio.textContent = q ? "Nenhuma playlist com esse nome."
      : "Nenhuma playlist disponível.";
    list.appendChild(vazio);
  }
}
function alternarPlaylist(p) {
  const todas = playlistsTodas();
  let marcadas = plSelection ? plSelection.slice() : todas.map(plKey);
  const k = plKey(p);
  marcadas = marcadas.includes(k)
    ? marcadas.filter(x => x !== k) : marcadas.concat(k);
  const validas = new Set(todas.map(plKey));
  plSelection = marcadas.filter(x => validas.has(x));
  savePlSelection();
  buildPlaylists();
}
const btnEscolherPl = $("#playlists-escolher");
if (btnEscolherPl) btnEscolherPl.addEventListener("click", () => {
  const picker = $("#playlist-picker");
  const open = picker.hidden;
  picker.hidden = !open;
  btnEscolherPl.textContent = open ? "Fechar" : "Escolher playlists";
  if (open) renderPlaylistPicker();
});
const plSearch = $("#pl-search");
if (plSearch) plSearch.addEventListener("input", () => {
  plQuery = plSearch.value;
  renderPlaylistPicker();
});
const btnDesmarcarPl = $("#pl-desmarcar");
if (btnDesmarcarPl) btnDesmarcarPl.addEventListener("click", () => {
  plSelection = [];
  savePlSelection();
  buildPlaylists();
  feedback("Todas as playlists desmarcadas — marque as que você quer ver na grade");
});

/* vista de músicas DENTRO do painel: tocar na playlist (com a API
   conectada) abre a lista aqui; "▶ Tocar playlist" e tocar numa
   música mandam o play pro dispositivo ativo do Spotify — a janela
   do app NÃO vem pra frente no PC */
let plAberta = null;
function mostrarPlView(aberta) {
  $("#pl-view").hidden = !aberta;
  $("#playlists-box").hidden = aberta;
}
async function abrirPlaylist(p) {
  plAberta = p;
  mostrarPlView(true);
  $("#pl-view-titulo").textContent = p.nome;
  const box = $("#pl-tracks");
  box.innerHTML = "";
  const load = document.createElement("p");
  load.className = "spotify-note";
  load.textContent = "carregando as músicas…";
  box.appendChild(load);
  let r = null;
  try {
    r = await api("/api/cmd", {method: "POST",
      body: JSON.stringify({cmd: "spotify.faixas", args: {playlist_id: p.id}})});
  } catch (e) { r = null; }
  if (!plAberta || plAberta.uri !== p.uri) return;  // ele já saiu/trocou
  box.innerHTML = "";
  if (!r || !r.ok || !Array.isArray(r.faixas)) {
    const err = document.createElement("p");
    err.className = "spotify-note";
    err.textContent = "⚠ " + ((r && r.mensagem) || "não consegui carregar as músicas");
    box.appendChild(err);
    return;
  }
  if (!r.faixas.length) {
    const vazio = document.createElement("p");
    vazio.className = "spotify-note";
    vazio.textContent = "Esta playlist está vazia.";
    box.appendChild(vazio);
    return;
  }
  r.faixas.forEach(f => {
    const b = document.createElement("button");
    b.className = "pl-track";
    const titulo = document.createElement("b");
    titulo.textContent = f.nome;
    const artista = document.createElement("span");
    artista.textContent = f.artista || "";
    b.appendChild(titulo);
    b.appendChild(artista);
    b.addEventListener("click", () => sendCmd("spotify.tocar_faixa",
      {context_uri: plAberta.uri, faixa_uri: f.uri}));
    box.appendChild(b);
  });
}
const btnVoltarPl = $("#pl-voltar");
if (btnVoltarPl) btnVoltarPl.addEventListener("click", () => {
  plAberta = null;
  mostrarPlView(false);
});
const btnTocarPl = $("#pl-tocar");
if (btnTocarPl) btnTocarPl.addEventListener("click", () => {
  if (plAberta) sendCmd("spotify.tocar", {context_uri: plAberta.uri});
});

function buildCompact() {
  const grid = $("#grid-compact");
  grid.innerHTML = "";
  el.cStream = tile({wide: true, ac: "red", icon: "stop", label: "ENCERRAR LIVE", sub: "finaliza e volta ao completo", ctl: "live-end",
    onClick: () => sendCmd("stream.stop")});
  grid.appendChild(el.cStream);
  el.cScenes = {};
  // TODAS as cenas que o OBS devolver, na ordem do OBS — sem recorte
  // (requisito: Anti-Ghost e Live Encerrando também entram no compacto)
  (S ? S.cenas : []).forEach(nome => {
    const m = sceneMeta(nome);
    const t = tile({ac: m.ac, icon: m.icon, label: m.label, sub: m.sub, ctl: m.key || undefined,
      onClick: () => sendCmd("scene.set", {nome})});
    el.cScenes[nome] = t;
    grid.appendChild(t);
  });
  el.cMic = tile({ac: "red", icon: "mic", label: "Microfone", sub: "", ctl: "mic",
    onClick: () => sendCmd("mic.toggle")});
  grid.appendChild(el.cMic);
  el.cDiscord = tile({wide: true, ac: "discord", icon: "volX", label: "Áudio do Discord", sub: "só você ouve",
    pill: "BLOQUEADO NA LIVE", pillCls: "blocked", ctl: "discord",
    onClick: () => sendCmd("discord.toggle")});
  grid.appendChild(el.cDiscord);
  el.cCam = tile({ac: "violet", icon: "video", label: "Câmera", sub: "", ctl: "cam",
    onClick: () => sendCmd("camera.toggle")});
  grid.appendChild(el.cCam);
  el.cClip = tile({ac: "pink", icon: "scissors", label: "Marcar clipe", sub: "", ctl: "clip",
    onClick: async () => { if (await sendCmd("clip.save")) showClipFlash(); }});
  grid.appendChild(el.cClip);
  const minis = $("#compact-minis");
  minis.innerHTML = "";
  const mSp = document.createElement("button");
  mSp.className = "minibtn"; mSp.setAttribute("data-ctl", "spotify");
  mSp.innerHTML = "Spotify<small>tocar p/ tocar/pausar</small>";
  mSp.addEventListener("click", () => sendCmd("media.playpause"));
  const mNext = document.createElement("button");
  mNext.className = "minibtn"; mNext.setAttribute("data-ctl", "spotify");
  mNext.innerHTML = "Próxima<small>no Spotify</small>";
  mNext.addEventListener("click", () => sendCmd("media.next"));
  el.miniSpotify = mSp;
  [mSp, mNext].forEach(b => minis.appendChild(b));
}

/* ------------------------------------------------------------------ áudio */
function meterHTML() {
  let h = '<div class="meter">';
  for (let i = 0; i < 18; i++) h += '<i class="' + (i < 12 ? "g" : i < 15 ? "a" : "r") + '"></i>';
  return h + "</div>";
}
function audioRow(id, titulo, extra) {
  const div = document.createElement("div");
  div.className = "audio-row";
  div.id = "row-" + id;
  if (extra && extra.ctl) div.setAttribute("data-ctl", extra.ctl);
  div.innerHTML = '<div class="row-head"><span>' + titulo +
    (extra && extra.pill ? ' <span class="pill" id="pill-' + id + '"></span>' : "") +
    '</span><output id="out-' + id + '">—</output></div>' + meterHTML() +
    '<input type="range" min="0" max="100" value="0" id="fader-' + id + '">';
  return div;
}
function buildAudioRows() {
  const full = $("#audio-rows");
  full.innerHTML = "";
  full.appendChild(audioRow("mic", "Mic"));
  full.appendChild(audioRow("musica", "Música"));
  full.appendChild(audioRow("discord", "Discord", {pill: true, ctl: "discord"}));
  const comp = $("#compact-audio-rows");
  comp.innerHTML = "";
  const r1 = audioRow("c-mic", "ÁUDIO DA LIVE"); r1.querySelector(".row-head span").textContent = "ÁUDIO DA LIVE · Mic";
  const r2 = audioRow("c-musica", "ÁUDIO DE MÚSICA"); r2.querySelector(".row-head span").textContent = "ÁUDIO DE MÚSICA · Música";
  comp.appendChild(r1); comp.appendChild(r2);
  // liga os faders (cheio e compacto espelhados)
  bindFader("mic", "mic.volume");
  bindFader("c-mic", "mic.volume");
  bindFader("musica", "media.volume");
  bindFader("c-musica", "media.volume");
  bindFader("discord", "discord.volume");
  const spv = $("#sp-volume");
  spv.addEventListener("input", () => {
    $("#sp-volume-out").textContent = spv.value + "%";
    debounceFader("spotify", () => sendCmd("media.volume", {pct: Number(spv.value)}));
  });
}
const faderTimers = {};
function debounceFader(key, fn) {
  clearTimeout(faderTimers[key]);
  faderTimers[key] = setTimeout(fn, 180);
}
function bindFader(id, cmd) {
  const f = document.getElementById("fader-" + id);
  if (!f) return;
  f.addEventListener("pointerdown", () => { dragging[id] = true; });
  window.addEventListener("pointerup", () => { dragging[id] = false; });
  f.addEventListener("input", () => {
    updateOutputs();
    debounceFader(id, () => sendCmd(cmd, {pct: Number(f.value)}));
  });
}
function pctToDb(pct) { return Math.round(pct / 100 * 60 - 60); }
function setFader(id, pct) {
  if (dragging[id]) return;
  const f = document.getElementById("fader-" + id);
  if (f && pct !== null && pct !== undefined) f.value = pct;
}
function setMeter(id, nivelDb, forcaPct) {
  const row = document.getElementById("row-" + id);
  if (!row) return;
  const segs = row.querySelectorAll(".meter i");
  let lit;
  if (forcaPct !== undefined && forcaPct !== null) lit = Math.round(forcaPct / 100 * 18);
  else lit = Math.max(0, Math.min(18, Math.round((nivelDb + 60) / 60 * 18)));
  segs.forEach((s, i) => s.classList.toggle("lit", i < lit));
}
function updateOutputs() {
  const map = [["mic", true], ["c-mic", true], ["discord", true], ["musica", false], ["c-musica", false]];
  map.forEach(([id, isDb]) => {
    const f = document.getElementById("fader-" + id);
    const o = document.getElementById("out-" + id);
    if (f && o) o.textContent = isDb ? (pctToDb(Number(f.value)) + " dB") : (f.value + "%");
  });
}

/* ------------------------------------------------------------------ overlays */
let alertTimer = null, clipTimer = null;
function showAlertPop() {
  const p = $("#alertpop");
  p.classList.add("show");
  clearTimeout(alertTimer);
  alertTimer = setTimeout(() => p.classList.remove("show"), 3400);
}
function showClipFlash() {
  const f = $("#clipflash");
  f.classList.add("show");
  clearTimeout(clipTimer);
  clipTimer = setTimeout(() => f.classList.remove("show"), 1200);
}

/* ------------------------------------------------------------------ render */
function fmtTime(seg) {
  seg = Math.max(0, Math.floor(seg));
  const h = String(Math.floor(seg / 3600)).padStart(2, "0");
  const m = String(Math.floor(seg / 60) % 60).padStart(2, "0");
  const s = String(seg % 60).padStart(2, "0");
  return h + ":" + m + ":" + s;
}

function render() {
  if (!S) return;
  // status
  const dot = $("#conn-dot");
  if (S.obs.conectado) { dot.className = "dot on"; $("#conn-text").textContent = "OBS + Streamlabs · conectado ao OBS"; }
  else if (S.obs.senha_pendente) { dot.className = "dot off"; $("#conn-text").textContent = "OBS + Streamlabs · OBS pede a senha (página /parear no PC)"; }
  else { dot.className = "dot"; $("#conn-text").textContent = "OBS + Streamlabs · OBS não conectado"; }
  // live
  $("#badge-offline").hidden = S.live.ativa;
  $("#badge-live").hidden = !S.live.ativa;
  $("#screen-livedot").hidden = !S.live.ativa;
  $("#compact-pill").textContent = S.live.ativa ? "AO VIVO · MODO COMPACTO" : "MODO COMPACTO";
  $("#compact-pill").classList.toggle("off", !S.live.ativa);
  // troca automática de modo nas transições
  if (prevLive !== null && S.live.ativa !== prevLive) {
    if (S.live.ativa) { setMode("compact", true); feedback("Você está AO VIVO — o deck trocou sozinho pro modo compacto"); }
    else { setMode("full", true); feedback("Live encerrada. Valeu por hoje!"); }
  }
  prevLive = S.live.ativa;
  // monitor
  $("#screen-scene").textContent = S.live.cena_atual || "—";
  $("#screen-tag").textContent = "CENA · " + (S.live.cena_atual || "—").toUpperCase();
  $("#monitor-scene").textContent = "Cena: " + (S.live.cena_atual || "—");
  $("#screen-sub").textContent = S.obs.conectado
    ? (S.live.ativa ? "ao vivo agora" : "offline — pronto pra começar")
    : "aguardando o OBS…";
  // stream tile
  if (el.stream) {
    if (S.live.ativa) setTile(el.stream, {label: "ENCERRAR LIVE", sub: "tocar p/ finalizar", icon: "stop", active: true});
    else setTile(el.stream, {label: "INICIAR LIVE", sub: "entra na tela de início", icon: "play", active: false});
    el.stream.setAttribute("data-ctl", S.live.ativa ? "live-end" : "live-start");
  }
  if (el.cStream) setTile(el.cStream, {label: "ENCERRAR LIVE", sub: S.live.ativa ? "finaliza e volta ao completo" : "a live não está no ar"});
  // cenas
  if (el.scenes) Object.keys(el.scenes).forEach(nome => {
    el.scenes[nome].classList.toggle("is-active", nome === S.live.cena_atual);
  });
  if (el.cScenes) Object.keys(el.cScenes).forEach(nome => {
    el.cScenes[nome].classList.toggle("is-active", nome === S.live.cena_atual);
  });
  // mic
  const micMut = S.mic.mutado === true;
  const micSub = S.mic.nome ? (micMut ? "MUTADO — ninguém te ouve" : "ligado — tocar p/ mutar") : "não encontrado no OBS";
  if (el.mic) setTile(el.mic, {label: "Microfone", sub: micSub, icon: micMut ? "micOff" : "mic", off: micMut});
  if (el.cMic) setTile(el.cMic, {label: "Microfone", sub: micMut ? "MUTADO" : "ligado", icon: micMut ? "micOff" : "mic", off: micMut});
  // alertas
  const alMut = S.alertas.mutado === true;
  if (el.alerts) setTile(el.alerts, {label: "Alertas", sub: alMut ? "sons mutados" : "sons ligados", icon: alMut ? "bellOff" : "bell", off: alMut});
  // câmera
  const camOn = S.camera.ligada;
  const camSub = camOn === null || camOn === undefined ? "não encontrada na cena" : (camOn ? "ligada" : "desligada");
  if (el.cam) setTile(el.cam, {label: "Câmera", sub: camSub, icon: camOn === false ? "videoOff" : "video", off: camOn === false});
  if (el.cCam) setTile(el.cCam, {label: "Câmera", sub: camSub, icon: camOn === false ? "videoOff" : "video", off: camOn === false});
  // discord
  const dMut = S.discord.mutado;
  const dOpts = dMut === null || dMut === undefined
    ? {label: "Áudio do Discord", sub: "fonte '" + S.discord.nome + "' não encontrada no OBS", icon: "volX", pill: "", off: false}
    : dMut
      ? {label: "Áudio do Discord", sub: "só você ouve — a live NÃO ouve seu colega", icon: "volX", pill: "BLOQUEADO NA LIVE", pillCls: "blocked", off: true}
      : {label: "Áudio do Discord", sub: "a live ouve seu colega no Discord — bom pra interagir", icon: "vol", pill: "LIBERADO NA LIVE", pillCls: "free", off: false};
  if (el.discord) setTile(el.discord, Object.assign({active: dMut === false}, dOpts));
  if (el.cDiscord) setTile(el.cDiscord, Object.assign({}, dOpts, {sub: dMut ? "só você ouve" : "a live ouve seu colega"}));
  const pillD = $("#pill-discord");
  if (pillD) {
    if (dMut === true) { pillD.textContent = "BLOQUEADO"; pillD.className = "pill blocked"; }
    else if (dMut === false) { pillD.textContent = "LIBERADO"; pillD.className = "pill free"; }
    else { pillD.textContent = ""; pillD.className = "pill"; }
  }
  // spotify
  const faixa = S.spotify.faixa;
  const spAberto = S.spotify.aberto === true;
  const spConectada = S.spotify.conectada === true;
  const naBandeja = S.spotify.na_bandeja === true;
  $("#sp-dot").className = (spAberto || spConectada) ? "on" : "";
  $("#sp-status").textContent = spConectada ? "online · API conectada"
    : spAberto ? "online" : "Spotify fechado no PC";
  if (faixa && faixa.titulo) {
    $("#sp-title").textContent = faixa.titulo;
    $("#sp-artist").textContent = faixa.artista || "no seu PC";
  } else if (spAberto && naBandeja) {
    // honesto: sem janela não há rota local que leia a faixa — os
    // botões de transporte continuam funcionando pelas teclas de mídia
    $("#sp-title").textContent = "Spotify aberto";
    $("#sp-artist").textContent = "com ele na bandeja não dá pra ler a faixa — os botões funcionam normalmente";
  } else {
    $("#sp-title").textContent = "Seu Spotify no PC";
    $("#sp-artist").textContent = "Direto no seu Spotify — o que você ouve no PC";
  }
  renderTwitch();
  // estado de reprodução: o agente lê de verdade (acessibilidade/SMTC);
  // null = ninguém sabe → o botão mostra "Pause/Play", sem chutar
  const tocando = (S.spotify.tocando !== undefined && S.spotify.tocando !== null)
    ? S.spotify.tocando : (faixa ? faixa.tocando : null);
  if (el.spPlay) {
    if (tocando === true) setTile(el.spPlay, {
      label: "⏸ Pause", sub: "está tocando — tocar p/ pausar",
      icon: "pause", active: true});
    else if (tocando === false) setTile(el.spPlay, {
      label: "▶ Play", sub: "está pausado — tocar p/ voltar a tocar",
      icon: "play", active: false});
    else setTile(el.spPlay, {
      label: "Pause/Play", sub: "tocar ou pausar (estado não detectado)",
      icon: "play", active: false});
  }
  if (el.spShuffle) {
    const ale = S.spotify.aleatorio;
    if (ale === true) setTile(el.spShuffle, {
      label: "Aleatório", sub: "ligado — tocar p/ desligar",
      icon: "shuffle", active: true});
    else if (ale === false) setTile(el.spShuffle, {
      label: "Aleatório", sub: "desligado — tocar p/ ligar",
      icon: "shuffle", active: false});
    else setTile(el.spShuffle, {
      label: "Aleatório", sub: "estado indisponível no controle local",
      icon: "shuffle", active: false});
  }
  if (el.miniSpotify) el.miniSpotify.innerHTML = "Spotify<small>" +
    (tocando === true ? "tocando — tocar p/ pausar"
      : tocando === false ? "pausado — tocar p/ tocar"
      : "tocar p/ tocar/pausar") + "</small>";
  // faders e medidores
  setFader("mic", S.mic.volume_pct); setFader("c-mic", S.mic.volume_pct);
  setFader("discord", S.discord.volume_pct);
  const volPc = S.spotify.volume;
  setFader("musica", volPc); setFader("c-musica", volPc);
  if (!dragging["spotify"] && volPc !== null && volPc !== undefined) {
    $("#sp-volume").value = volPc; $("#sp-volume-out").textContent = volPc + "%";
  }
  setMeter("mic", micMut ? -60 : S.mic.nivel_db);
  setMeter("c-mic", micMut ? -60 : S.mic.nivel_db);
  setMeter("discord", dMut ? -60 : S.discord.nivel_db);
  setMeter("musica", null, tocando ? volPc : 0);
  setMeter("c-musica", null, tocando ? volPc : 0);
  updateOutputs();
  applySession();
}

/* ------------------------------------------------------------------ twitch */
// Título e categoria da live: um campinho de configuração só (nada de
// botões soltos). O polling NÃO sobrescreve o que ele está digitando,
// nem a lista de sugestões, nem a confirmação de salvamento.
let twitchDirty = false;
let twitchCatId = "";        // id da categoria escolhida nas sugestões
let twitchBuscaTimer = null;
let twitchBuscaSeq = 0;

function mostrarStatusTwitch(tipo, texto) {
  const st = $("#twitch-status");
  if (!st) return;
  st.hidden = false;
  st.className = "twitch-status " + tipo;
  st.textContent = texto;
}
function limparStatusTwitch() {
  const st = $("#twitch-status");
  if (!st) return;
  st.hidden = true;
  st.textContent = "";
  st.className = "twitch-status";
}

["twitch-titulo", "twitch-categoria"].forEach(id => {
  const inp = document.getElementById(id);
  if (inp) inp.addEventListener("input", () => {
    twitchDirty = true;
    limparStatusTwitch();  // editou depois de salvar: a confirmação some
  });
});

/* ---- sugestões de categoria: só categorias que existem na Twitch ----
   Fluidez (requisito: "não está muito fluido"): feedback visual
   IMEDIATO ao digitar, a lista não é reconstruída se o resultado não
   mudou, e o polling de 1,5 s nunca toca campo/lista/status da Twitch
   (renderTwitch só mexe nos campos quando ele NÃO está editando). */
let twitchSugSig = "";
function esconderSugestoes() {
  const box = $("#twitch-sugestoes");
  if (!box) return;
  box.hidden = true;
  box.innerHTML = "";
  twitchSugSig = "";
}
function mostrarBuscando() {
  const box = $("#twitch-sugestoes");
  if (!box || twitchSugSig === "__buscando") return;
  twitchSugSig = "__buscando";
  box.innerHTML = "";
  const d = document.createElement("div");
  d.className = "twitch-sug buscando";
  d.textContent = "buscando categorias…";
  box.appendChild(d);
  box.hidden = false;
}
function mostrarSugestoes(resultados) {
  const box = $("#twitch-sugestoes");
  if (!box) return;
  const sig = resultados.map(r => r.id).join(",");
  if (!box.hidden && sig === twitchSugSig) return;  // nada mudou: não mexe na lista
  twitchSugSig = sig;
  box.innerHTML = "";
  if (!resultados.length) { box.hidden = true; return; }
  resultados.forEach(item => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "twitch-sug";
    b.textContent = item.nome;
    b.addEventListener("click", () => {
      const inp = $("#twitch-categoria");
      inp.value = item.nome;       // nome oficial exato
      twitchCatId = item.id;       // …e o id vai junto no Salvar
      twitchDirty = true;
      limparStatusTwitch();        // mudou o campo (sem evento input)
      esconderSugestoes();
    });
    box.appendChild(b);
  });
  box.hidden = false;
}
async function buscarCategorias(termo) {
  if (!S || !S.twitch || !S.twitch.conectada) { esconderSugestoes(); return; }
  const seq = ++twitchBuscaSeq;
  let r = null;
  try {
    r = await api("/api/cmd", {method: "POST",
      body: JSON.stringify({cmd: "twitch.buscar", args: {termo}})});
  } catch (e) { return; }
  if (seq !== twitchBuscaSeq) return;               // chegou resposta velha
  const inp = $("#twitch-categoria");
  if (!inp || inp.value.trim() !== termo) return;   // o texto já mudou
  if (!r || !r.ok || !Array.isArray(r.resultados)) { esconderSugestoes(); return; }
  mostrarSugestoes(r.resultados);
}
const catInput = document.getElementById("twitch-categoria");
if (catInput) {
  catInput.addEventListener("input", () => {
    twitchCatId = "";  // editou o texto: o id da sugestão não vale mais
    clearTimeout(twitchBuscaTimer);
    const termo = catInput.value.trim();
    if (termo.length < 2) { esconderSugestoes(); return; }
    if (S && S.twitch && S.twitch.conectada) mostrarBuscando();  // retorno visual na hora
    twitchBuscaTimer = setTimeout(() => buscarCategorias(termo), 350);
  });
  // some com a lista ao sair do campo (com folga pro toque na sugestão)
  catInput.addEventListener("blur", () => setTimeout(esconderSugestoes, 250));
}

$("#twitch-salvar").addEventListener("click", async () => {
  esconderSugestoes();
  const titulo = $("#twitch-titulo").value;
  const categoria = $("#twitch-categoria").value;
  const args = {titulo, categoria};
  if (twitchCatId) args.categoria_id = twitchCatId;
  let r = null;
  try {
    r = await api("/api/cmd", {method: "POST",
      body: JSON.stringify({cmd: "twitch.config", args})});
  } catch (e) { r = null; }
  if (r && r.ok) {
    twitchDirty = false;
    // confirmação SÓ depois que o agente confirmou o PATCH — nunca antes
    mostrarStatusTwitch("ok", "✅ Salvo na Twitch: " + titulo +
      (categoria ? " · " + categoria : ""));
    feedback(r.mensagem || "Twitch salva", "twitch.config");
  } else {
    const msg = (r && r.mensagem) || "sem conexão com o agente";
    mostrarStatusTwitch("erro", "⚠ Não salvou: " + msg);
    feedback("⚠ " + msg, "twitch.config");
  }
  refresh();
});
function renderTwitch() {
  const tw = S.twitch || {conectada: false, titulo: "", categoria: ""};
  const pill = $("#twitch-pill");
  pill.textContent = tw.conectada ? "CONECTADA" : "NÃO CONECTADA";
  pill.className = "pill" + (tw.conectada ? " on" : "");
  $("#twitch-note").hidden = tw.conectada;
  $("#twitch-salvar").disabled = !tw.conectada;
  if (!twitchDirty) {
    const t = $("#twitch-titulo"), c = $("#twitch-categoria");
    if (document.activeElement !== t) t.value = tw.titulo || "";
    if (document.activeElement !== c) c.value = tw.categoria || "";
  }
}

/* ------------------------------------------------------------------ polling */
async function refresh() {
  try {
    S = await api("/api/state");
    S_at = Date.now();
    const sigC = JSON.stringify(S.cenas), sigS = JSON.stringify(S.sons);
    const sigP = JSON.stringify((S.spotify || {}).playlists || []) + "|" +
                 JSON.stringify(plSelection);
    if (sigC !== sigScenes || sigS !== sigSons || sigP !== sigPlaylists) {
      sigScenes = sigC; sigSons = sigS; sigPlaylists = sigP;
      buildLiveGrid(); buildSoundsGrid(); buildCompact(); buildPlaylists();
      applySession();
    }
    render();
  } catch (e) { /* pareamento ou agente fora — tenta de novo no próximo ciclo */ }
}
setInterval(refresh, 1500);
setInterval(() => {  // cronômetro suave entre polls
  if (S && S.live.ativa) {
    $("#live-timer").textContent = fmtTime(S.live.segundos + (Date.now() - S_at) / 1000);
  } else {
    $("#live-timer").textContent = "00:00:00";
  }
}, 500);

/* ------------------------------------------------------------------ início */
buildAudioRows();
buildSpotifyGrid();
buildPlaylists();
buildLiveGrid();
buildSoundsGrid();
buildCompact();
applySession();
renderSessionEditor();
refresh();
