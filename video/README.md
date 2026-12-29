# Vídeos

Os vídeos do canal, em 1920x1080 a 30 fps (o Short em 1080x1920), feitos a partir das capturas de `docs/screenshots/`:

- **Apresentação** (cerca de 65 s): `scene.html`, texto em `youtube.txt`.
- **Tutorial** «Como experimentar e instalar o DMOS» (cerca de 2 min 50 s): `tutorial.html`, texto em
  `youtube-tutorial.txt`. As cenas, os destaques e as legendas estão na lista `SCENES`.
- **7 dicas para o dia a dia** (cerca de 1 min 52 s): `dicas.html`, texto em `youtube-dicas.txt`. Os atalhos são
  os do KDE Plasma 6. As ilustrações animadas estão em `artHtml` e `animateArt`.
- **Programas essenciais** (cerca de 2 min 12 s): `programas.html`, texto em `youtube-programas.txt`.
- **Personalizar o DMOS** (cerca de 1 min 51 s): `personalizar.html`, texto em `youtube-personalizar.txt`.
  Estes dois vídeos usam o estilo e o motor partilhados `lista.css` e `lista.js`.
- **Lançamento da 1.1** (cerca de 63 s): `lancamento-1-1.html`, texto em `youtube-lancamento-1-1.txt`. Usa as
  novidades do `CHANGELOG.md` e as capturas 12 a 15.
- **Lançamento da 1.2** (cerca de 80 s): `lancamento-1-2.html`, texto em `youtube-lancamento-1-2.txt` e legendas em
  inglês em `dmos-lancamento-1-2.en.srt`. Usa as novidades do `CHANGELOG.md` e as capturas 16 a 20.
- **Instalar no VMware** (cerca de 2 min 16 s): `vmware.html`, texto em `youtube-vmware.txt`. As janelas do VMware são
  ilustrações (cenas do tipo `dialog`); a configuração é a testada na 1.1.
- **Instalar no Hyper-V** (cerca de 2 min 10 s): `hyperv.html`, texto em `youtube-hyperv.txt`. Gémeo do tutorial do
  VMware, com as janelas do Windows em português; a configuração é a usada no teste da 1.1 (geração 2, Arranque
  Seguro desligado, memória dinâmica desligada).
- **Lançamento da 1.3** (cerca de 1 min 28 s): `lancamento-1-3.html`, texto em `youtube-lancamento-1-3.txt` e legendas
  em inglês em `dmos-lancamento-1-3.en.srt`.
- **Tour da 1.1** (cerca de 2 min 19 s): `tour.html`, texto em `youtube-tour.txt` e legendas em inglês em
  `dmos-tour.en.srt`. Responde a «é só mais um Debian com KDE?» com capturas reais, e diz o que ainda falta.
- **«O seu PC não corre o Windows 11?»** (cerca de 1 min 50 s): `windows10.html`, texto em `youtube-windows10.txt` e
  legendas em inglês em `dmos-windows10.en.srt`. Para quem tem o Windows 10 sem suporte: o problema, a alternativa,
  os programas, o que não funciona e como experimentar sem risco.
  O Short que o resume (25 s) é `short-windows11.html`, com o texto em `youtube-short-windows11.txt`.
- **Short «Vem do Windows? Onde está cada coisa no Linux»** (27 s): `short-onde-esta.html`, texto em
  `youtube-short-onde-esta.txt`.
- **Short «Uma IA que funciona sem internet»** (27 s): `short-ia.html`, texto em `youtube-short-ia.txt`.
  A DMOS IA da 1.3 e os limites dela.
- **Short «Os programas do Windows no Linux?»** (26 s): `short-programas.html`, texto em `youtube-short-programas.txt`.
  Os que funcionam, os que têm alternativa e os que não correm.
- **Pen USB de arranque no Windows** (cerca de 1 min 42 s): `pen-usb.html`, texto em `youtube-pen-usb.txt` e
  legendas em inglês em `dmos-pen-usb.en.srt`. O que é preciso, confirmar a ISO, gravar com o Rufus em modo DD,
  o menu de arranque e o que fazer se a pen não arrancar. As janelas do Rufus são ilustrações.
  O Short que o resume (24 s) é `short-pen.html`, com o texto em `youtube-short-pen.txt`.
- **Comunidade**: `comunidade-tutorial.txt` e `comunidade-distrowatch.txt` têm as publicações e sondagens para o
  separador Comunidade do canal. `GUIAO-primeiros-10-minutos.md` é o guião do próximo vídeo longo.
- **Comparativo de desempenho**: `desempenho.html`. Só usa números medidos com `medir.sh`. Veja `COMPARATIVO.md`.

- `scene.html`: as cenas, as legendas e a miniatura, desenhadas em HTML. `seek(t)` mostra o instante `t`.
- `music.py`: gera a música, original e sem direitos de terceiros (cerca de -14 LUFS).
- `render.js`: desenha cada fotograma no Chromium com o Playwright e junta tudo com o ffmpeg.
- `youtube.txt`: título, descrição, capítulos e etiquetas para o YouTube.

Precisa de Node.js com o Playwright, do Chromium, do ffmpeg, do Python 3 com o NumPy e das fontes
Inter e JetBrains Mono instaladas.

```bash
node video/render.js video/out
```

```bash
node video/render.js video/out tutorial.html dmos-tutorial
```

```bash
node video/render.js video/out dicas.html dmos-dicas
```

```bash
node video/render.js video/out programas.html dmos-programas
```

```bash
node video/render.js video/out personalizar.html dmos-personalizar
```

Cada um cria, em `video/out/`, o vídeo (`NOME.mp4`), a miniatura (`NOME-miniatura.png`) e a música
(`NOME-musica.wav`). A pasta `video/out/`
não entra no repositório.

## Imagens do canal

`canal.html` desenha a imagem de faixa (2560x1440, com o texto na área de 1546x423 que o YouTube
mostra em todos os ecrãs) e a foto do perfil (800x800). O fundo é o wallpaper "Maré", que tem de ser
gerado primeiro:

```bash
python3 art/gen_wallpaper.py dark 2560 1440 video/out/wallpaper-2560.png
node video/render-canal.js
```

Cria `video/out/faixa-canal.png` e `video/out/perfil-canal.png`.

## Short

`short.html` é um Short vertical (1080x1920, cerca de 30 s), com cortes rápidos e música a 100 bpm. O
texto fica fora das zonas que o YouTube tapa com botões. O título e a descrição estão em
`youtube-short.txt`.

```bash
node video/render.js video/out short.html dmos-short
```

## Short «Escuro ou claro?»

`short-tema.html` é um segundo Short (1080x1920, 20 s) que compara os temas DMOS Maré Escuro e Claro com as
capturas reais e acaba a pedir uma resposta nos comentários. Texto em `youtube-short-tema.txt`.

```bash
node video/render.js video/out short-tema.html dmos-short-tema
```

## Short «O DMOS agora cabe no bolso»

`short-app.html` apresenta a aplicação para Android (1080x1920, 23 s) com as capturas reais de
`docs/app/capturas`. O texto para o YouTube está em `youtube-short-app.txt`.

```bash
node video/render.js video/out short-app.html dmos-short-app
```

## Short «Linux sem apagar o Windows»

`short-vmware.html` é um terceiro Short (1080x1920, 23 s) para quem tem Windows e quer experimentar o DMOS sem
risco: mostra o DMOS numa janela do VMware, os três passos e remete para o tutorial do VMware. Texto em
`youtube-short-vmware.txt`.

```bash
node video/render.js video/out short-vmware.html dmos-short-vmware
```
