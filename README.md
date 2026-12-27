# 🎛️ Deck Web

**Um painel estilo Stream Deck que roda no celular e comanda o PC de live — sem comprar hardware, sem abrir porta no roteador.**

O Deck Web transforma o celular num controle remoto completo da transmissão: um agente leve roda no PC, serve um painel web (PWA) e executa os comandos no OBS, no Spotify e na Twitch. Durante a live, o painel entra sozinho num **modo compacto** com só o essencial; fora dela, mostra o **modo completo** de pré-live.

![Tema: preto + verde](https://img.shields.io/badge/tema-preto%20%2B%20verde-1db954) ![Python](https://img.shields.io/badge/python-stdlib%20apenas-blue) ![Dependências](https://img.shields.io/badge/depend%C3%AAncias-0-brightgreen)

---

## ✨ Funcionalidades

### 🎥 OBS Studio (via obs-websocket)
- Iniciar e encerrar a live
- Trocar de cena (todas as cenas do OBS, na ordem do OBS)
- Microfone: ligar/desligar e fader de volume com medidor em tempo real
- Câmera: mostrar/esconder a fonte de vídeo da cena atual
- **Áudio do Discord na live**: liga/desliga a fonte de captura do Discord — e ele **começa bloqueado** por padrão, pra nenhum áudio vazar sem querer
- Marcar clipe (buffer de replay do OBS)
- Medidores de nível (VU) reais das fontes

### 🎵 Spotify (API oficial + controle local)
- Transporte: anterior, play/pause, próxima e **aleatório de verdade**
- **Suas playlists de verdade**: a grade mostra a biblioteca da sua conta, com busca e seletor pra escolher quais playlists aparecem
- Tocar uma playlist — ou uma música específica dentro dela — **sem abrir a janela do Spotify** na frente do jogo
- **Músicas Curtidas** sempre à mão
- "Tocando agora" funciona até com o Spotify minimizado ou fechado na bandeja
- Sem API conectada, o deck cai pro controle local (teclas de mídia + volume do sistema): nada para de funcionar

### 🟣 Twitch
- Campo de **título e categoria** da live no fluxo de pré-live, direto no painel
- Busca de categorias **enquanto você digita**, só com categorias que existem de verdade
- Confirmação inline do que foi salvo no canal — erro aparece no mesmo lugar, sem fingir sucesso

### 🔊 Soundboard
- Botões de som a partir de uma pasta de arquivos `.mp3`/`.wav` no PC

### 🗂️ Sessões (presets)
- Conjuntos de controles nomeados (17 controles disponíveis): monte o deck do seu jeito, ligando e desligando cada controle
- Tudo que você configurar **volta exatamente como deixou** ao fechar e reabrir o app
- Editor em tela exclusiva: ao configurar uma sessão, o resto do painel some e sobra só o que importa

### 📱 Modos automático
- **Modo completo** (pré-live): tudo à mão pra preparar a transmissão
- **Modo compacto** (ao vivo): entra sozinho quando a live começa — cenas, microfone, Discord, câmera, clipe e Spotify no essencial — e volta ao completo quando a live encerra

---

## 🏗️ Arquitetura

```
┌─────────────┐   Tailscale (rede privada)   ┌──────────────────────────┐
│  Celular    │ ───────────────────────────▶ │  PC                      │
│  Painel PWA │   pareamento por código      │  Agente Python (stdlib)  │
└─────────────┘                              │   ├─ obs-websocket ──▶ OBS│
                                             │   ├─ API do Spotify      │
                                             │   ├─ API da Twitch       │
                                             │   └─ sons locais         │
                                             └──────────────────────────┘
```

- **Agente local em Python, só biblioteca padrão** — zero dependências, zero `pip install`: é baixar e rodar.
- **Painel PWA** em HTML/CSS/JavaScript puro, servido pelo próprio agente.
- **Acesso via Tailscale**: o painel é alcançado pela rede privada, **sem nenhuma porta aberta no roteador** e sem expor o PC na internet.
- **Pareamento por código**: o PC mostra um código (e QR) na tela de pareamento; cada aparelho autorizado recebe um token próprio, guardado como hash — dá pra revogar aparelho a aparelho.
- **Credenciais só no PC**: tokens da Twitch e chaves do Spotify vivem num `config.json` local, fora do código e fora do Git (ver `.gitignore`). Os fluxos de conexão salvam o token automaticamente no PC — **credencial nenhuma passa por chat ou por terceiros**.
- **Degradação honesta**: o que não dá pra fazer (sem credencial, sem dispositivo ativo, sem Premium), o painel **avisa** — nada finge que funcionou.

## 🚀 Como instalar e rodar

Resumo:

1. Tenha o **Python 3** instalado no PC e o **OBS Studio** com o obs-websocket ativado.
2. Baixe o projeto, copie `config.exemplo.json` para `config.json` e ajuste o que precisar.
3. Rode o agente pelo `Iniciar Deck Web.bat` (Windows) ou `python agent/agent.py`.
4. No PC, abra a página de pareamento, e no celular acesse o endereço do painel (via Tailscale) e pareie com o código exibido.
5. (Opcional) Conecte Twitch e Spotify pelas páginas de conexão do próprio agente.

📖 **Passo a passo completo, com todas as configurações e a criação dos apps da Twitch/Spotify: [TUTORIAL.md](TUTORIAL.md)**

## 🛠️ Tecnologias

- **Python 3** (somente biblioteca padrão: `http.server`, `urllib`, `ctypes`)
- **JavaScript / HTML / CSS puros** (painel PWA, sem framework e sem build)
- **obs-websocket v5** (protocolo WebSocket implementado no próprio agente)
- **APIs oficiais**: Spotify Web API e Twitch Helix (OAuth)
- **UI Automation do Windows** para o estado real do Spotify no controle local
- **Tailscale** como rede de acesso
- Encoder de **QR Code próprio**, validado célula a célula contra a biblioteca de referência

## 📂 Estrutura

```
agent/    o agente que roda no PC (servidor, OBS, Spotify, Twitch, pareamento)
panel/    o painel PWA (o que você abre no celular)
sons/     pasta da soundboard
config.exemplo.json   modelo de configuração (sem nenhum segredo)
TUTORIAL.md           guia completo de instalação e configuração
```

---

*Projeto pessoal, feito para uso próprio e para ajudar outros streamers a montar o próprio deck sem gastar com hardware.*
