# Deck Web — Tutorial de instalação e uso

Um painel estilo Stream Deck no celular (iPhone/Android) que comanda o seu PC:
OBS (live, cenas, microfone, câmera, áudio do Discord) e o Spotify do PC,
mais a soundboard — tudo pela rede da sua casa, sem abrir porta no
roteador e sem conta em nuvem.

> Feito para um PC com Windows 11 (Python 3.14 já instalado, OBS Studio,
> Spotify desktop e Voicemeeter Pro com o Discord entrando no OBS pela fonte
> **"Bate Papo"**). Para passar pros colegas, o passo a passo é o mesmo —
> muda só o nome da fonte do Discord de cada um (ver "Configurações").

---

## 1. Instalar (uma vez só)

1. Copie a pasta **`deck-web`** inteira para o PC (ex.: `Documentos\deck-web`).
2. Pronto. Não precisa instalar mais nada: o agente usa só o Python que já
   está no PC, sem nenhuma biblioteca extra.

## 2. Preparar o OBS (uma vez só)

1. Abra o OBS → **Ferramentas → Configurações do WebSocket**.
2. Marque **"Habilitar servidor WebSocket"**. Porta: **4455**.
3. Se você definir uma senha lá, tudo bem: o agente tenta ler a senha
   sozinho do arquivo de configuração do OBS. Se ele não achar, a página de
   pareamento (passo 3) tem um campo pra digitar a senha uma única vez.
4. Deixe o OBS aberto quando for usar o deck.

## 3. Ligar e parear o celular

1. Dê dois cliques em **`Iniciar Deck Web.bat`**.
   - Abre a janelinha preta do agente (não feche ela enquanto usar o deck!)
     e, no navegador do PC, a **página de pareamento** com um QR Code grande.
2. No celular, conectado no **mesmo Wi-Fi** do PC, aponte a câmera pro QR.
   O painel abre no navegador.
3. Digite o **código de 6 dígitos** que aparece na página/janela do PC e
   toque em **Parear**. O código vale 5 minutos e serve uma vez só.
4. (Opcional, recomendado) No iPhone: toque em **Compartilhar → Adicionar à
   Tela de Início**. O deck vira um "app" (PWA), sem barra do navegador.

Nas próximas vezes é só abrir o deck: o celular reconecta sozinho.

## 4. Usando o deck

- **INICIAR LIVE** começa a transmissão e o deck troca **sozinho** pro modo
  compacto (só o essencial). **ENCERRAR LIVE** volta pro painel completo.
- **Cenas**: os botões são montados com as cenas **reais** do seu OBS.
- **Áudio do Discord**: começa **sempre BLOQUEADO** — a live não ouve seu
  colega até você tocar e liberar (fica verde, "LIBERADO NA LIVE").
- **Spotify**: a aba é simples de propósito — a música que está tocando
  e os botões **Anterior | Pause/Play | Próxima** do mesmo tamanho,
  com o **Aleatório** logo abaixo. O botão do meio mostra o estado de
  verdade: **⏸ Pause** enquanto está tocando e **▶ Play** quando está
  pausado. Tem ainda a **grade de playlists** (rolável) e o botão
  **Escolher playlists**: como a biblioteca é grande, você marca só
  as playlists que quer ver na grade — a escolha fica salva no
  aparelho e volta igual quando reabrir o deck.
  - **Com a conta conectada pela API** (passo 8): as playlists são as
    da sua biblioteca de verdade; tocar numa playlist abre a **lista
    de músicas dentro do próprio painel** — toque em **▶ Tocar
    playlist** ou numa música e a reprodução começa no PC **sem a
    janela do Spotify pular na sua frente** (nada de roubar o foco do
    jogo). E o "tocando agora" vem da conta: funciona até com o
    Spotify fechado na **bandeja**.
  - **Sem a API conectada**, vale o controle local: teclas de mídia e
    a janela do app (aí tocar numa playlist abre ela no Spotify do
    PC). Detalhe honesto do modo local: com o Spotify na bandeja, o
    deck não lê o nome da faixa nem o estado — o cartão avisa, e os
    botões de transporte continuam funcionando.
- **Título e categoria da live**: no topo do painel completo tem um
  campinho **"Live na Twitch"** — edite o título e a categoria e toque em
  **Salvar na Twitch**. Precisa da conexão da Twitch configurada uma vez
  (passo 7 abaixo); sem ela, o campinho avisa "Twitch não conectada" e
  nada é salvo.
- **Sons**: a soundboard toca os arquivos da pasta `sons` (é só jogar
  `.mp3`/`.wav` lá dentro).
- **Modo compacto**: mostra **todas** as cenas do seu OBS (sem recorte),
  o Encerrar live, o microfone, o áudio do Discord e o Marcar clipe.
- **Sessões**: em "Configurar" você liga/desliga cada controle e cada
  seção do painel (o que desligar some dos dois modos, sem apagar nada) e
  salva conjuntos com nome — ex.: "Live — principal", "Só gameplay — enxuta".
  Com o editor aberto, o resto do painel some: fica só a configuração
  na tela. Tudo que você deixar ligado/desligado volta exatamente assim
  quando fechar e reabrir o deck (é um preset salvo no aparelho).

## 5. Configurações (arquivo `config.json`)

O arquivo é criado sozinho na primeira execução, ao lado da pasta do projeto.
Os campos que importam:

| Campo | O que é |
|---|---|
| `obs.senha` | Senha do obs-websocket. Deixe vazio: ele tenta ler do OBS. |
| `fontes.discord` | Nome **exato** da fonte de áudio do Discord no OBS. No exemplo: `"Bate Papo"` (o Voicemeeter entrega o Discord nela). |
| `fontes.microfone` / `fontes.camera` | Nome exato da fonte no OBS. Vazio = o agente detecta sozinho. |
| `fontes.alertas` | Fonte dos sons de alerta do OBS (opcional). Vazio = botão Alertas vira só um estado no painel. |
| `sons_pasta` | Pasta da soundboard. |
| `playlists` | Grade de playlists da aba Spotify: lista de `{"nome": "...", "uri": "..."}`. O `config.exemplo.json` traz playlists de exemplo — troque pelas suas e copie a seção pro seu `config.json`. Como pegar o `uri` de outra playlist: no Spotify, abra a playlist → **Compartilhar → Copiar link da playlist** e cole o link no lugar do `uri` (o agente converte o link sozinho; a URI `spotify:playlist:...` também serve). |
| `porta` | Porta do painel na rede local (padrão 8765). |
| `twitch.client_id` | Client ID do **seu** app na Twitch (passo 7). Só no `config.json` do PC, nunca no código. |
| `twitch.token` | Token OAuth com o escopo `channel:manage:broadcast` (passo 7). Idem: só no `config.json`. |
| `twitch.broadcaster_id` | ID numérico do seu canal. Pode deixar vazio se preencher o `login`. |
| `twitch.login` | Seu login da Twitch (ex.: `seu-login`). O agente resolve o ID sozinho. |
| `spotify.client_id` / `spotify.client_secret` | Do **seu** app em developer.spotify.com (passo 8). Só no `config.json` do PC, nunca no código. |
| `spotify.access_token` / `spotify.refresh_token` | Preenchidos **sozinhos** pelo fluxo de conexão (passo 8). Não cole nada aqui na mão. |
| `spotify.redirect_uri` | Vazio = `http://localhost:8765/conectar-spotify`. Só preencha se cadastrar outro redirect no app do Spotify. |

## 6. Segurança (resumo honesto)

- O painel só obedece a aparelhos **pareados** com o código de uso único.
- Na janela do agente dá pra digitar `aparelhos` (lista quem está pareado) e
  `revogar <id>` (desconecta um aparelho na hora). A página `/parear` no PC
  faz a mesma coisa com botões.
- Nada é exposto pra internet: é só a rede da sua casa. **Nunca** faça
  redirecionamento de porta dessa porta no roteador.
- Na primeira vez, o Windows pode perguntar se o Python pode usar a rede
  privada: permita **só na rede privada**.

## 7. Conectar a Twitch (uma vez só — título e categoria pelo deck)

O OBS não muda título/categoria da live; quem muda é a **API da Twitch**,
com uma credencial **sua**. São dois itens, os dois vão **só** no
`config.json` do seu PC (nunca cole em chat, nunca no código):

1. **Criar o app (pega o Client ID)**: entre em
   [dev.twitch.tv/console/apps](https://dev.twitch.tv/console/apps) com a
   sua conta → **Register Your Application** → nome qualquer (ex.:
   "Deck Web"), OAuth Redirect URL `http://localhost`, categoria
   "Application Integration" → **Create**. Abra o app e copie o
   **Client ID**.
2. **Gerar o token** com o escopo certo (`channel:manage:broadcast`):
   com o Client ID em mãos, abra no navegador do PC o endereço
   `https://id.twitch.tv/oauth2/authorize?client_id=SEU_CLIENT_ID&redirect_uri=http://localhost&response_type=token&scope=channel:manage:broadcast`,
   trocando `SEU_CLIENT_ID` pelo seu, e autorize com a sua conta.
   O navegador vai pra uma página `localhost` que não abre (normal!):
   o token é o pedaço `access_token=...` **no endereço da página** —
   copie só esse valor.
   ⚠️ Esse token é uma senha do seu canal: guarde só no `config.json`.
   Ele expira com o tempo; se o deck voltar a mostrar "não conectada",
   gere outro do mesmo jeito.
3. **Preencher o `config.json`** (ao lado da pasta do projeto):
   ```json
   "twitch": {
     "client_id": "cole o Client ID",
     "token": "cole o token",
     "broadcaster_id": "",
     "login": "seu-login-da-twitch"
   }
   ```
4. Feche e reabra o agente (`Iniciar Deck Web.bat`). O campinho
   "Live na Twitch" no painel mostra **CONECTADA** e já traz o título e
   a categoria atuais do canal.

## 8. Conectar o Spotify pela API (uma vez só — playlists sem abrir o app e faixa na bandeja)

Sem essa conexão, o deck controla o Spotify do jeito local (teclas de
mídia e janela do app). **Com** ela, tocar numa playlist mostra as
músicas dentro do painel e o play vai direto pro PC, sem a janela do
Spotify aparecer — e o "tocando agora" funciona até com o Spotify
fechado na bandeja. É o mesmo espírito da conexão da Twitch: um app
**seu**, com as credenciais **só** no `config.json` do seu PC.

⚠️ Controlar a reprodução pela API exige **Spotify Premium** (a sua
conta é Premium, então tudo certo pra você).

1. **Criar o app (pega Client ID e Client Secret)**: entre em
   [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard)
   com a sua conta → **Create app** → nome qualquer (ex.: "Deck Web"),
   descrição qualquer, e em **Redirect URIs** cadastre exatamente:
   `http://localhost:8765/conectar-spotify` → marque **Web API** →
   **Save**. Abra o app → **Settings** → copie o **Client ID** e o
   **Client Secret** (o Secret é uma senha do app: só no `config.json`).
2. **Preencher o `config.json`** (ao lado da pasta do projeto):
   ```json
   "spotify": {
     "client_id": "cole o Client ID",
     "client_secret": "cole o Client Secret",
     "access_token": "",
     "refresh_token": "",
     "expira_em": 0,
     "redirect_uri": ""
   }
   ```
3. **Autorizar a conta (uma vez)**: feche e reabra o agente
   (`Iniciar Deck Web.bat`), abra no navegador do PC
   `http://localhost:8765/parear` e clique em **Conectar o Spotify**
   (ou abra direto `http://localhost:8765/conectar-spotify/iniciar`).
   O navegador vai pra página do Spotify: autorize com a **sua**
   conta. Ele volta sozinho pra página do agente, que mostra
   **"✅ Spotify conectado!"** e salva os tokens no `config.json`.
   O token de acesso expira em ~1h, mas o agente renova sozinho com
   o token de renovação — você não precisa repetir isso.
4. **Conferir no painel**: feche e reabra o deck no celular. A aba
   Spotify mostra **"online · API conectada"**, as playlists da sua
   biblioteca de verdade, e tocar numa playlist abre as músicas ali
   mesmo.

Detalhes honestos:

- O play pela API precisa de um **dispositivo ativo**: se o Spotify
  do PC nunca tocou nada desde que abriu, o deck responde "nenhum
  dispositivo ativo — dê play uma vez no Spotify do PC". Dê esse
  primeiro play no app (vale minimizar ou fechar pra bandeja depois)
  e toque de novo no painel.
- Se um dia o painel voltar a mostrar as playlists do config em vez
  da biblioteca, a conexão caiu (ex.: você revogou o app no Spotify):
  refaça o passo 3.

## 9. Problemas comuns

- **Celular não abre o painel**: celular e PC no mesmo Wi-Fi? O agente está
  rodando (janela aberta)? O firewall do Windows liberou o Python na rede
  privada?
- **"OBS não conectado"**: OBS aberto? WebSocket habilitado (passo 2)?
- **"OBS pede a senha"**: abra `http://localhost:8765/parear` no PC e salve a
  senha do obs-websocket no campo indicado — uma vez só.
- **Botão do Discord diz "fonte não encontrada"**: o nome em
  `fontes.discord` precisa ser **igualzinho** ao nome da fonte no OBS.
- **Marcar clipe falhou**: ative o buffer de replay no OBS
  (Configurações → Saída → Buffer de Replay), senão não há clipe pra salvar.
- **Campinho da Twitch diz "não conectada"**: a seção `twitch` do
  `config.json` está incompleta ou o token expirou — refaça o passo 7.
- **Playlist abre o Spotify na tela em vez de mostrar as músicas**:
  a conta não está conectada pela API (ou a conexão caiu) e o deck
  caiu pro controle local — refaça o passo 8.
- **"Nenhum dispositivo ativo" ao tocar numa playlist**: dê play uma
  vez no Spotify do PC e tente de novo (ver passo 8).
