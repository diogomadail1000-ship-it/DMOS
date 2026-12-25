# DMOS 1.3 "Maré"

Distribuição Linux baseada no Debian 13 (trixie), com KDE Plasma 6 e uma identidade visual
própria, gerada a partir do código deste repositório.

*In English: see [About DMOS](#about-dmos-english).*

[![Ver o vídeo de apresentação do DMOS no YouTube](docs/assets/video-miniatura.jpg)](https://youtu.be/6xOphpjiomE)

**[▶ Vídeo de apresentação](https://youtu.be/6xOphpjiomE)** · **[▶ Novidades da 1.3](https://youtu.be/p85i9oCbC_w)** · **[▶ Tour da 1.1](https://youtu.be/v97XyyNyhDE)** · **[▶ Vem do Windows?](https://youtu.be/njocnzT8bzA)** · **[▶ Tutorial: experimentar e instalar](https://youtu.be/glLq_Hi9V1A)** · **[▶ Instalar no VMware](https://youtu.be/j-9vXxhwyh4)** · **[▶ Instalar no Hyper-V](https://youtu.be/NariiOTl-0o)** · **[▶ 7 dicas para o dia a dia](https://youtu.be/r8VG6ZlcGRY)** · **[▶ Programas essenciais](https://youtu.be/mBz9nvQ8iWE)** · **[▶ Personalizar o DMOS](https://youtu.be/X7Uiz9RR-KA)** · [TikTok](https://www.tiktok.com/@dmos.linux) · [Mastodon](https://masto.pt/@dmosdm8) · [Reddit](https://www.reddit.com/user/DMOS-oficial/) · [Site do DMOS](https://dmos.cc/)

![Ambiente de trabalho escuro](docs/screenshots/4-ambiente-escuro.jpg)

| | |
|---|---|
| ![Menu de arranque](docs/screenshots/1-menu-arranque.jpg) | ![Início de sessão](docs/screenshots/3-inicio-sessao.jpg) |
| ![Aplicações](docs/screenshots/5-aplicacoes.jpg) | ![Tema claro](docs/screenshots/7-tema-claro.jpg) |
| ![Menu de aplicações](docs/screenshots/6-menu-aplicacoes.jpg) | ![Instalador](docs/screenshots/8-instalador.jpg) |

## Experimentar

O [tutorial em vídeo](https://youtu.be/glLq_Hi9V1A) mostra todos os passos, do download ao primeiro dia. Para o correr dentro do Windows,
veja o [tutorial do VMware Workstation](https://youtu.be/j-9vXxhwyh4) ou, no Windows Pro e Education, o
[tutorial do Hyper-V](https://youtu.be/NariiOTl-0o).

**[Descarregar a ISO do DMOS 1.3](https://drive.usercontent.google.com/download?id=1Li8UdKkN6hUpxg9_KAwNH_8QXgUDLGIf&export=download)** (5,7 GB, no Google Drive). O Google avisa que
não verifica vírus em ficheiros grandes: escolha «Transferir mesmo assim». Para confirmar que a ISO chegou
inteira, compare o código SHA-256 com o da [página de descarga](https://dmos.cc/download/):

```bash
sha256sum dmos-1.3-mare-amd64.hybrid.iso
```

No Windows, use `Get-FileHash dmos-1.3-mare-amd64.hybrid.iso` no PowerShell.
O código-fonte de todos os pacotes da ISO é fornecido a pedido, nas
[Discussões](https://github.com/diogomadail1000-ship-it/DMOS/discussions), enquanto não está publicado ao lado da ISO.
As versões [1.2](https://drive.google.com/file/d/1Nmlq_qE3JB-yecodCvutBpRvI5nKBd2Y/view), [1.1](https://drive.google.com/file/d/1pDWnEgrgYnnWE1pjymgAmhXMhWEPtNY1/view) e [1.0](https://drive.google.com/file/d/1wDzD6g8zmucUc8iDxwd855RLJ0irh68a/view) continuam disponíveis. A ligação permanente para a versão
mais recente é <https://dmos.cc/download/>. O que mudou está nas [notas de versão](CHANGELOG.md).

A ISO não faz parte do repositório, por ser demasiado grande para o GitHub. Depois de a
[compilar](#compilar-a-iso), fica em `dist/dmos-1.3-mare-amd64.hybrid.iso`, com o checksum em
`dist/SHA256SUMS`. Na mesma pasta fica o arquivo com o código-fonte de todos os pacotes da ISO
(`dmos-1.3-mare-source.*`). Quem publicar a ISO deve dar também acesso a este arquivo, ao lado da ISO
ou a quem o pedir, porque a GPL pede que quem distribui os binários ofereça o código-fonte.

- **Numa máquina virtual**: tipo Linux/Debian 64 bits, pelo menos 4 GB de RAM e 2 CPUs. Com 8 GB,
  a DMOS IA corre mais à vontade.
  Recomendados o **VMware Workstation** (grátis para uso pessoal, com aceleração 3D) e o
  **Hyper-V** (já vem no Windows Pro e Education; máquina de geração 2 com o Arranque Seguro
  desligado e memória dinâmica desligada). **VirtualBox: não recomendado**, porque o DMOS fica
  muito lento com as definições de origem; se só tiver o VirtualBox, use VMSVGA com aceleração 3D
  e 128 MB de vídeo e escolha a sessão Plasma (X11) no ecrã de entrada.
- **Numa pen USB**: use uma pen de 8 GB ou mais. Grave a ISO com o [Rufus](https://rufus.ie) em
  modo DD, ou com o [balenaEtcher](https://etcher.balena.io). A gravação apaga o conteúdo da pen.

O sistema arranca sem instalar nada e entra sozinho com o utilizador `dmos`. Para o instalar, use
o ícone **Instalar o DMOS** no ambiente de trabalho. A instalação ocupa cerca de 10 GB e pede um
disco com pelo menos 15 GB.

Para mudar entre claro e escuro: **Definições do Sistema > Tema Global**, ou pelo assistente
**Bem-vindo ao DMOS**, no menu de aplicações. O assistente também muda o fundo e a cor de destaque.

## Novidades da 1.3

Na 1.3, a **DMOS IA funciona logo, sem conta, sem chave e sem internet**. O DMOS passa a trazer um
modelo de inteligência artificial que corre no próprio computador: o Gemma 4 E2B, da Google, de
licença livre (Apache 2.0). Abre-se a aplicação e pergunta-se. Nada do que se escreve sai do
computador enquanto a IA corre nele. É um modelo pequeno: sabe menos e engana-se mais do que os
modelos grandes, e pede um computador com 4 GB de memória ou mais.

Quem quiser respostas melhores pode escolher, nas definições da aplicação, os **modelos alojados
pela NVIDIA**, sem custos, com a chave gratuita de cada pessoa. É uma opção: a ISO não traz chave
nenhuma, e enquanto a IA correr no computador a NVIDIA não é contactada.

A DMOS IA **deixa de ser paga e de pesquisar na web**. Na 1.2 usava o Claude, da Anthropic, com uma
chave paga. Agora responde com o que o modelo sabe, sem fontes: não conhece as notícias mais
recentes.

A 1.3 corrige ainda uma **falha de segurança da 1.2**, em que uma resposta podia trazer uma imagem
que a janela ia buscar à internet sem ninguém clicar. Na 1.3, as respostas não carregam imagens nem
HTML. Quem tem a 1.2 instalada só recebe esta correção instalando a 1.3.

Com o modelo, que tem 2,8 GB, a ISO passa de 2,9 GB para cerca de 5,7 GB. Os pormenores estão nas
[notas de versão](CHANGELOG.md).

| | |
|---|---|
| ![DMOS IA a responder com o modelo do próprio computador](docs/screenshots/21-dmos-ia-local.jpg) | ![Definições da DMOS IA, em «Onde corre a IA»](docs/screenshots/22-dmos-ia-definicoes.jpg) |

A resposta da primeira captura foi escrita pelo modelo que vem na ISO, numa máquina virtual sem
ligação a nenhum serviço: as capturas foram tiradas sem chave nenhuma.

### DMOS IA: como funciona e o que envia

A DMOS IA é o assistente do ambiente de trabalho: uma aplicação na dock, que o campo «Pergunte à
IA…» do DMOS Hub também abre, já com a pergunta feita. Nas definições da aplicação, em «Onde corre
a IA», escolhe-se quem responde: o modelo que corre neste computador, que vem escolhido de origem,
ou os modelos alojados pela NVIDIA.

#### Neste computador

- **Funciona logo, sem conta, sem chave e sem internet.** Responde o Gemma 4 E2B, um modelo de
  inteligência artificial feito pela Google, de licença livre (Apache 2.0), que vem com o DMOS. O
  programa que o corre é o llama.cpp 1.2.0 (licença MIT), compilado para o DMOS a partir de um
  commit fixo.
- **O que sai do computador: nada.** Enquanto a IA corre no computador, nada do que se escreve sai
  dele, e a NVIDIA nunca é contactada. A aplicação não guarda as conversas em disco.
- **É um modelo pequeno.** Ajuda a perceber um assunto, a escrever ou a melhorar um texto e a
  resolver um problema no sistema, mas sabe menos e engana-se mais do que os modelos grandes,
  alojados em servidores.
- **O que pede:** um PC de 64 bits com 4 GB de memória ou mais. Com menos, a aplicação avisa e
  oferece a NVIDIA em alternativa. Enquanto é usado, o modelo ocupa cerca de 1,7 GB de memória.
  Sai da memória dez minutos depois da última pergunta, e quando a janela é fechada.
- **A velocidade depende do processador.** Num PC de secretária recente, escreve mais depressa do
  que se lê. Funciona em qualquer processador de 64 bits, mas é mais rápida nos que têm AVX2 (os
  Intel Core desde 2013 e todos os AMD Ryzen) e quatro núcleos ou mais; nos mais antigos, nos de
  dois núcleos e em muitos Celeron e Pentium, demora a começar a responder e escreve devagar.
- **Na ISO e no disco:** o ficheiro do modelo tem 2,8 GB. Vai na ISO como um ficheiro à parte, na
  pasta `dmos-ia`, e o instalador copia-o para o disco. Nenhum ficheiro da ISO passa dos 4 GB.

#### NVIDIA (opcional)

- **Para quem quer respostas melhores.** Nas definições, em «Onde corre a IA», escolhe-se «Na NVIDIA»
  em vez de «Neste computador». Passam a responder modelos de inteligência artificial alojados pela
  NVIDIA, através da API gratuita de [build.nvidia.com](https://build.nvidia.com/).
- **A chave é sua, e é gratuita.** A aplicação pede uma chave da API da NVIDIA, que se cria com uma
  conta gratuita em [build.nvidia.com](https://build.nvidia.com/settings/api-keys). A ISO não traz
  chave nenhuma, e a chave de uma pessoa não pode ser partilhada com outras.
- **É um acesso de experimentação.** A NVIDIA oferece-o para testar e avaliar os modelos, só a
  maiores de idade, com um limite de pedidos (cerca de 40 por minuto) e sem garantia de
  continuidade: pode mudá-lo ou acabar com ele quando entender. As regras estão nos
  [termos do serviço da NVIDIA](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf),
  que cada pessoa aceita ao criar a conta.
- **O que sai do computador:** as perguntas e a conversa em curso, enviadas à NVIDIA, nos EUA, para
  serem respondidas, e a chave, enviada só à NVIDIA. A NVIDIA regista as perguntas e as respostas e
  pode usá-las para melhorar os seus produtos: não escreva dados pessoais nem confidenciais. Sem
  chave, a aplicação não contacta ninguém. A chave fica em `~/.config/dmos/ia.key`, legível apenas
  pelo utilizador, e apaga-se nas definições da aplicação. A aplicação não guarda as conversas em
  disco.
- **Modelos:** por omissão o Nemotron 3 Ultra, da NVIDIA; nas definições pode escolher-se o
  Nemotron 3.5 Super, o Inkling 2 Small ou o Kimi K3.1 Pro, ou escrever o nome de outro modelo do
  catálogo da NVIDIA. A NVIDIA retira modelos ao fim de poucos meses: quando o modelo escolhido
  deixa de responder, a aplicação passa ao seguinte da lista.

Num caso e no outro, a DMOS IA **não pesquisa na web** e não mostra fontes: responde com o que o
modelo aprendeu, por isso não conhece as notícias mais recentes. A janela diz sempre que as
respostas são geradas por IA e podem estar erradas. Confirme o que for importante.

## Novidades da 1.2

A 1.2 trouxe a primeira **DMOS IA** (na altura com o Claude, da Anthropic, e uma chave paga); uma
página **Cor e fundo** no assistente, com dois fundos novos e seis cores de destaque; e um **painel
de aplicações** em ecrã inteiro, na dock e em **Super + A**. O assistente, o DMOS Hub e a DMOS IA
passaram a aparecer em inglês na sessão em inglês.

| | |
|---|---|
| ![Página Cor e fundo do assistente](docs/screenshots/18-cor-e-fundo.jpg) | ![Painel de aplicações em ecrã inteiro](docs/screenshots/19-painel-aplicacoes.jpg) |

## Novidades da 1.1

O Flathub vem ativado de origem, e o assistente ganhou uma página com aplicações populares a um
clique. No instalador, a legenda das partições passou a ler-se. Os pormenores estão nas
[notas de versão](CHANGELOG.md).

| | |
|---|---|
| ![Aplicações populares no assistente, tema escuro](docs/screenshots/12-aplicacoes-populares.jpg) | ![Aplicações populares no assistente, tema claro](docs/screenshots/15-aplicacoes-claro.jpg) |
| ![Spotify no Discover, a partir do Flathub](docs/screenshots/13-flathub-discover.jpg) | ![Página de partições do instalador, com a legenda legível](docs/screenshots/14-instalador-particoes.jpg) |

## Experiência DMOS

- **Bem-vindo ao DMOS**: na primeira sessão, um assistente em vidro guia por seis passos. São
  eles: escolher o visual claro ou escuro, escolher o fundo e a cor de destaque, ver a ligação à
  internet, escolher as fontes de notícias, instalar aplicações populares e conhecer quatro
  atalhos. No modo de demonstração, oferece também a instalação.
- **DMOS IA**: assistente que funciona logo, sem conta, sem chave e sem internet, com um modelo de
  inteligência artificial que corre no próprio computador. Quem quiser respostas melhores pode
  escolher os modelos alojados pela NVIDIA, sem custos, com a chave gratuita de cada pessoa
  ([como funciona](#dmos-ia-como-funciona-e-o-que-envia)).
- **Painel de aplicações**: todas as aplicações em ecrã inteiro, no primeiro botão da dock ou com
  **Super + A**.
- **Flathub ativado de origem**: o Discover mostra as aplicações do Flathub logo no primeiro
  arranque.
- **DMOS Hub**: painel no ambiente de trabalho com a hora, a data, uma saudação e as últimas
  notícias, intercaladas entre as fontes escolhidas. Há dez fontes, portuguesas e internacionais.
  Só as que o utilizador liga são contactadas, e por omissão nenhuma está ligada. Em baixo, o
  campo «Pergunte à IA…» abre a DMOS IA já com a pergunta feita.
| | |
|---|---|
| ![Bem-vindo ao DMOS](docs/screenshots/9-bem-vindo.jpg) | ![Escolha das notícias](docs/screenshots/10-noticias.jpg) |

![DMOS Hub com notícias](docs/screenshots/11-hub.jpg)

- **Português de Portugal completo** nos ecrãs de bloqueio e de "Sair" e no painel de aplicações,
  que no Debian ficavam em inglês. As traduções em falta ficam em `/usr/local/share/locale` e não
  substituem os ficheiros dos pacotes.
- **Em inglês, quando a sessão é inglesa**: o assistente, o DMOS Hub e a DMOS IA mudam de língua
  com a sessão.

## O que foi testado

A partir da 1.1, os testes são feitos no **VMware Workstation**, com aceleração por hardware e 3D,
em máquinas virtuais com 4 GB de RAM. Desde a 1.2, os cliques e as teclas são dados dentro da
sessão por um script (`scripts/guest_input.py`), como se fossem de um rato e de um teclado.

Na 1.3, a IA que corre no computador foi testada com o **modelo verdadeiro**, sem ligação a
nenhum serviço:

| Teste da 1.3 | VMware |
|---|---|
| ISO até ao ambiente de trabalho, e a DMOS IA a responder com o modelo que vem na ISO, sem rede | Sim |
| Janela, com cliques e teclas reais: sugestão, pergunta escrita, parar a meio, definições | Sim |
| Pergunta feita no DMOS Hub: a DMOS IA abre e responde | Sim |
| Instalação completa (Apagar disco): o modelo é copiado para o disco e conferido pelo SHA-256 | Sim |
| Sistema instalado: responde sem rede e depois de reiniciar; o modelo sai da memória dez minutos depois da última pergunta; ao fechar a janela não fica nenhum processo | Sim |
| ISO copiada byte a byte para um disco, como para uma pen, a arrancar em UEFI e em BIOS | Sim |
| Pouca memória (2 GB e 3 GB): a aplicação avisa e propõe a NVIDIA | Sim |
| Janela da DMOS IA em inglês | Sim |
| Opção da NVIDIA com o servidor de ensaio: chave recusada e aceite, respostas, modelos retirados, parar | Sim |

A instalação, o arranque a partir de um disco e os ensaios com pouca memória foram feitos com a
primeira compilação da 1.3. A compilação publicada difere dela nas instruções dadas ao modelo, no
número de processadores que o modelo usa, no menu de arranque em BIOS e num pacote do LibreOffice.
Foi testada na sessão de demonstração, com o modelo verdadeiro e cliques reais, e o menu de
arranque em BIOS foi visto a partir de um disco com a ISO publicada. Nessa sessão, numa máquina
virtual com 4 processadores, o modelo escreveu 9 a 15 palavras por segundo.

O que se mediu, para saber com o que contar:

- **Velocidade.** No computador de teste (Ryzen 7 5800X), cerca de 20 tokens por segundo (um token
  é um pedaço de palavra): mais depressa do que se lê. Numa máquina virtual com 2 processadores,
  entre 4 e 8, perto da velocidade de leitura. Com três processadores ou mais, o modelo deixa
  sempre um livre para o resto do sistema: sem isso, bastava outro programa ocupado para as
  respostas quase pararem.
- **Memória.** O modelo ocupa 1,7 a 1,8 GB enquanto é usado. Com 4 GB, o sistema recorre à memória
  comprimida, e continua a responder com o Firefox e o Writer abertos. Abaixo de 3,5 GB a
  aplicação recusa correr o modelo: nos ensaios, com 3 GB e um browser aberto, ou com 2 GB, cada
  palavra demorava vários segundos.
- **Processadores antigos e recentes.** O programa arrancou e respondeu num processador emulado
  (no QEMU) só com SSE2, o mínimo de qualquer PC de 64 bits. As variantes para os processadores
  mais recentes do que o de teste vão na ISO, mas não foram executadas: as de AVX-512 (Ryzen 7000
  e seguintes, Intel Core da 11.ª geração, Xeon) e a dos Intel Core da 12.ª geração em diante.
- **Respostas.** Para afinar as instruções dadas ao modelo leram-se cerca de 1300 respostas. Com as
  instruções finais, responde na língua da pergunta, em português de Portugal quase sempre, e
  escreve emails, receitas e textos longos quando lhos pedem. Continua a não ser de confiança em
  contas e conversões, inventa pormenores do DMOS que não lhe foram dados, deixa escapar uma ou
  outra palavra do Brasil, e responde em português a uma pergunta em inglês feita a meio de uma
  conversa em português.
- **Motor.** `scripts/test_dmos_ia.py` corre 170 verificações automáticas, sem modelo e sem chave.

Na 1.3 ficou por testar:

- A opção da NVIDIA **com uma chave verdadeira**. Todos os testes usaram o servidor de ensaio do
  repositório, que imita a API na própria máquina: a qualidade das respostas, os limites reais e a
  criação da conta ficam por confirmar por quem a usar.
- **Hardware real**, uma pen USB a sério e o Secure Boot.
- O Hyper-V e o VirtualBox, onde só a 1.1 foi experimentada.

Limites conhecidos da 1.3:

- Cada pergunta feita no DMOS Hub abre uma janela nova da DMOS IA, mesmo que já haja uma aberta.
- Depois dos dez minutos de descanso, a resposta seguinte demora mais a começar (10 a 20 segundos
  numa máquina virtual), porque o modelo volta a ser carregado e a conversa relida.
- Se a resolução do ecrã mudar depois do primeiro arranque (por exemplo, ao redimensionar a janela
  de uma máquina virtual) e a sessão for reiniciada, o DMOS Hub pode saltar para o canto superior
  esquerdo. Arrasta-se de volta no modo de edição do ambiente de trabalho. Não é novo.
- O menu de arranque pede 1920x1080, depois 1280x720 e depois 1024x768. Um ecrã com outra
  resolução (por exemplo, um portátil de 1366x768) pode por isso mostrar o menu a 1024x768; o
  ambiente de trabalho usa depois a resolução certa. Só no «Modo de compatibilidade gráfica» é que
  a sessão inteira fica com a resolução do menu. Não foi medido em hardware real, e fica para
  corrigir na próxima versão.

| Teste da 1.2 | VMware |
|---|---|
| ISO até ao ambiente de trabalho (Wayland), com o assistente aberto | Sim |
| Assistente de ponta a ponta: tema claro e escuro, fundo, cor de destaque, até «Começar a usar» | Sim |
| Painel de aplicações com **Super + A**, em português, com os favoritos do DMOS | Sim |
| DMOS Hub: pergunta escrita no campo «Pergunte à IA…» abre a DMOS IA | Sim |
| DMOS IA com o servidor de ensaio: chave recusada e aceite, resposta com fontes, parar, mudar de modelo | Sim |
| Assistente, DMOS Hub e DMOS IA em inglês | Sim, mudando a língua da sessão |
| Instalação completa (Apagar disco) e arranque do sistema instalado, com tudo o que a 1.2 traz | Sim |

Na 1.2 ficou por testar:

- A DMOS IA **com uma chave verdadeira**, isto é, a ligação ao serviço da Anthropic. Todos os testes
  usaram o servidor de ensaio do repositório, que imita a API na própria máquina.
- A entrada **Try DMOS (English)** do menu de arranque: o inglês foi testado mudando a língua de uma
  sessão já aberta.
- O Hyper-V, o VirtualBox e hardware real, onde só a 1.1 foi experimentada.

| Teste da 1.1 | VMware |
|---|---|
| ISO até ao ambiente de trabalho (Wayland), em menos de um minuto | Sim |
| Ferramentas do VMware: resolução ajustada à janela e som | Sim |
| Assistente, com a página "Aplicações populares", nos temas escuro e claro | Sim |
| Aplicação do Flathub aberta no Discover a partir do assistente | Sim |
| Instalação completa e arranque do sistema instalado | Sim |

A instalação foi feita com a primeira compilação da 1.1. A compilação publicada só acrescenta o
catálogo do Flathub, testado na sessão de demonstração. A instalação também foi repetida no QEMU,
até ao fim, com a legenda das partições legível.

A compilação publicada da 1.1 foi ainda instalada no **Hyper-V** (Windows, máquina de geração 2 com
o Arranque Seguro desligado), do arranque da ISO ao sistema instalado, e corre bem. No
**VirtualBox** arranca, mas a sessão fica demasiado lenta com as definições de origem, por isso
não é recomendado (veja [Experimentar](#experimentar)).

Na 1.0, o menu de arranque, a sessão de demonstração e a instalação completa foram testados em BIOS
e em UEFI, no QEMU. Na 1.1 e na 1.2 só se testou UEFI. Na 1.3, o arranque em BIOS foi testado no
VMware.

Em **hardware real**, a 1.1 arrancou da pen e correu num **HP Omen de 2017**. Num **Toshiba Tecra
R840 de 2011** só não arrancou enquanto a pen estava gravada com a opção «Large FAT32» do Rufus, que
as BIOS antigas não leem: a causa foi o formato da pen, não o DMOS. Grave sempre em modo DD. Se experimentar noutro
computador, conte-nos o modelo e o que funcionou.

Ainda por testar:

- **Hardware real** em mais máquinas, incluindo placas gráficas NVIDIA, AMD e Intel e Wi-Fi em
  computadores diferentes.
- **Secure Boot**: a ISO inclui os componentes assinados, mas o arranque com ele ativo não foi
  experimentado. As fontes do menu não carregam nesse modo, por isso o menu usa a fonte de base.
- Modo de compatibilidade gráfica, disco encriptado, instalação ao lado de outro sistema e
  atualização do sistema com `apt`.

## O que foi desenhado

| Peça | Onde |
|---|---|
| Wallpapers "Maré" (claro e escuro), "Aurora" e "Âmbar" (4K, procedurais) | `art/gen_wallpaper.py` |
| Logótipo e ícones da DMOS IA e do painel de aplicações | `art/logo.svg`, `art/ia.svg`, `art/apps.svg` |
| Esquemas de cores, estilo Plasma (vidro), decoração de janelas, Konsole | `art/gen_theme.py` |
| Disposição: barra superior e dock flutuantes, ecrã de carregamento | `live/config/includes.chroot_after_packages/usr/share/plasma/look-and-feel/` |
| Ecrã de início de sessão (SDDM) | `live/config/includes.chroot_after_packages/usr/share/sddm/themes/dmos/` |
| Animação de arranque (Plymouth) | `live/config/includes.chroot_after_packages/usr/share/plymouth/themes/dmos/` |
| Menu de arranque (GRUB) | `live/config/bootloaders/grub-pc/`, `art/grub-theme.txt` |
| Instalador (Calamares) | `live/config/includes.chroot_after_packages/etc/calamares/` |
| Assistente "Bem-vindo ao DMOS" | `live/config/includes.chroot_after_packages/usr/share/dmos/welcome/` |
| Painel DMOS Hub e lista de fontes de notícias | `live/config/includes.chroot_after_packages/usr/share/plasma/plasmoids/org.dmos.hub/` |
| DMOS IA (janela, motor e ficha do modelo que corre no computador) | `live/config/includes.chroot_after_packages/usr/share/dmos/ia/`, `.../usr/lib/dmos-ia/`, `.../usr/share/dmos-ia/model/model.json` |
| Cor de destaque em todo o sistema | `live/config/includes.chroot_after_packages/usr/bin/dmos-accent` |
| Favoritos do menu e do painel de aplicações | `live/config/includes.chroot_after_packages/usr/bin/dmos-favorites` |
| Traduções em falta (pt) | `live/config/hooks/live/0530-dmos-pt-translations.hook.chroot` |

Fontes: Inter e JetBrains Mono. Ícones: Papirus. Cursor: Bibata.

## Compilar a ISO

Em Windows, com o WSL 2 disponível:

```powershell
.\build.ps1
```

Na primeira vez, o script cria uma instância WSL própria, `dmos-builder`, e não toca nas outras.
A compilação precisa de cerca de 50 GB livres e demora perto de 20 minutos, mais o tempo de
descarregar os pacotes na primeira vez.

A primeira compilação também compila o llama.cpp e descarrega o modelo da DMOS IA (2,8 GB),
conferido pelo SHA-256. Os dois ficam numa cache fora do repositório, por isso só a primeira
compilação gasta esse tempo. As ferramentas para isso (`git`, `cmake`, `ninja-build` e `g++`) são
instaladas por `scripts/setup_builder.sh`, que o `build.ps1` corre sozinho.

Para repetir a compilação a partir do zero, mantendo os pacotes já descarregados:

```powershell
.\build.ps1 clean
```

```powershell
.\build.ps1
```

Para apagar tudo o que a compilação criou no WSL:

```bash
wsl --unregister dmos-builder
```

## Desenvolver o tema

Dentro de `dmos-builder`, como root, `scripts/dev_preview.sh` corre o ambiente real a partir de uma
cópia do sistema e tira uma captura de ecrã, sem compilar a ISO:

```bash
bash scripts/dev_preview.sh desktop
```

Os modos são `desktop`, `sddm` e `splash`, e as capturas ficam em `art/preview/`.
`scripts/test_vmware.ps1` controla, a partir do Windows, uma sessão de demonstração no VMware
Workstation: tira capturas, abre programas dentro da sessão e, com a ação `input`, clica e escreve
como um rato e um teclado a sério (`scripts/guest_input.py`). `scripts/test_vm.sh` faz o mesmo em
QEMU, dentro do `dmos-builder`, mas muito mais devagar, porque o WSL não tem aceleração por hardware.

A DMOS IA testa-se sem conta, sem chave e sem modelo. `scripts/fake_nvidia.py` faz, na própria
máquina, de API da NVIDIA e de modelo que corre no computador. `scripts/test_dmos_ia.py` corre
contra ele, numa sessão do DMOS, as verificações dos dois caminhos. Do lado da NVIDIA: a chave, as
respostas, os modelos retirados, os erros e o botão de parar. Do lado do computador: as respostas
sem chave e sem pedidos à NVIDIA, a saída do modelo da memória ao fim de dez minutos e o aviso de
pouca memória:

```bash
python3 scripts/test_dmos_ia.py
```

Para ver a janela com esse servidor de ensaio:

```bash
python3 scripts/fake_nvidia.py &
```

```bash
DMOS_IA_BASE_URL=http://127.0.0.1:8377 dmos-ia
```

Nas definições, escolha a NVIDIA. A janela mostra, a vermelho, que está a falar com o servidor de
ensaio, e aceita qualquer texto como chave. Esse endereço só é aceite quando aponta para a própria
máquina.

## Site

O site do projeto está em `docs/` (`index.html`, `style.css`, `main.js`) e usa as capturas de
`docs/screenshots/`. Não precisa de compilação: abra `docs/index.html` no browser. Para o publicar
no GitHub Pages, em **Settings > Pages** escolha **Deploy from a branch**, o ramo `main` e a pasta
`/docs`.

## About DMOS (English)

DMOS is a Portuguese Linux distribution based on Debian 13 "trixie", featuring KDE Plasma 6 on
Wayland and a complete visual identity of its own: boot menu (GRUB), splash screen (Plymouth),
login screen (SDDM), a glass-style Plasma theme with light and dark variants, the procedural "Maré"
wallpaper and a branded Calamares installer. All artwork and configuration are generated from the
source code in this repository.

On top of that, DMOS has:

- **Welcome to DMOS**: a first-run assistant (light or dark look, wallpaper and accent colour,
  network, news sources, popular apps, shortcuts).
- **DMOS AI**: the desktop assistant. Since 1.3 it works at once, with no account, no key and no
  internet: DMOS ships an AI model that runs on the computer itself, Gemma 4 E2B by Google (Apache
  2.0 licence), run by llama.cpp (MIT licence). Nothing you type leaves the computer while the AI
  runs on it, and the app does not keep conversations on disk. It is a small model: it knows less
  and is wrong more often than big hosted models, and it does not search the web. It needs 4 GB of
  memory or more and takes roughly 1.7 GB while in use.
  *Optional, for better answers:* in the app's settings you can switch to AI models hosted by
  NVIDIA, free of charge, with your own free API key from
  [build.nvidia.com](https://build.nvidia.com/). No key ships in the ISO, and NVIDIA is never
  contacted while the AI runs on the computer. NVIDIA offers this access as a trial for testing and
  evaluation, to adults, with rate limits; it records questions and answers and may use them to
  improve its products, so do not enter personal or confidential data. The key is stored in
  `~/.config/dmos/ia.key`, readable by your user alone, and goes to NVIDIA only. (In 1.2, DMOS AI
  used Claude and a paid key, and searched the web.)
- **Application dashboard** (new in 1.2): every app on one full-screen page, from the dock or
  with **Super + A**.
- **Flathub enabled out of the box**: Discover lists Flathub apps from the first boot.
- **DMOS Hub**: a desktop widget with the time, a greeting and news from the sources you choose.
  No source is enabled by default, so nothing is contacted until you opt in.
- **Complete European Portuguese** translations, including the lock and logout screens. Since
  1.2, the welcome assistant, the Hub and DMOS AI are in English in an English session.

| | |
|---|---|
| Based on | Debian 13 "trixie" (stable) |
| Desktop | KDE Plasma 6, Wayland by default |
| Architecture | x86_64 (amd64) |
| Boot | Hybrid ISO, BIOS and UEFI, live session |
| Installer | Calamares |
| Packages | APT (DEB), Flatpak |
| Default language | European Portuguese (an English live session is in the boot menu) |
| License | GPL-3.0-or-later; the wallpapers under CC BY-SA 4.0 |

**Download:** [DMOS 1.3 ISO](https://drive.usercontent.google.com/download?id=1Li8UdKkN6hUpxg9_KAwNH_8QXgUDLGIf&export=download) (5.7 GB, on Google Drive; choose "Download anyway" on
Google's virus-scan notice). The SHA-256 checksum and older versions are on the [download page](https://dmos.cc/download/).
The source code of every package in the ISO is available on request in the Discussions.
What changed: [release notes](CHANGELOG.md) (in Portuguese).
Requirements: 64-bit PC, 4 GB of RAM (8 GB are more comfortable for DMOS AI), 2 CPU cores, 15 GB of
disk to install. To boot it from USB, a stick of 8 GB or more.

**Testing status:** version 1.3 was tested on VMware Workstation with the real on-device model and
no network: the live session, a full install, the installed system (offline, after a reboot, with
the model leaving memory ten minutes after the last question), the ISO written byte for byte to a
disk and booted in both UEFI and BIOS modes, and machines with 2 and 3 GB of RAM, where the app
warns instead of running the model. Clicks and keystrokes were scripted inside the guest. The
install, disk-boot and low-memory runs used the first 1.3 build; the published build was tested
in the live session. The optional NVIDIA path was tested against a stand-in API server that ships
in this repository, never with a real key, so the connection to NVIDIA's service itself is
untested. Version 1.0 was tested on QEMU in both BIOS and UEFI modes. Version 1.1 was also installed on VMware Workstation and on Hyper-V
(generation 2, Secure Boot off), where it runs well. VirtualBox is not recommended: the desktop is
very slow with its default settings (use VMSVGA with 3D acceleration and the Plasma X11 session if
you must). On real hardware, 1.1 boots and runs from a USB stick on an HP Omen (2017); a Toshiba Tecra
R840 (2011) only failed while the USB stick was written with Rufus's "Large FAT32" option, which old
BIOSes cannot read: write the stick in DD mode. Version 1.3 has not been run on real hardware
yet, and Secure Boot has not been tested.

**Supporting:** DMOS is free and made in spare time. If it is useful to you, you can
[sponsor the project on GitHub](https://github.com/sponsors/diogomadail1000-ship-it).

**Building:** on Windows with WSL 2, run `.\build.ps1` (see [Compilar a ISO](#compilar-a-iso)). It
uses live-build inside a dedicated `dmos-builder` WSL instance. The first build also compiles
llama.cpp and downloads the AI model (2.8 GB).

Website: <https://dmos.cc/> · [2-minute tour with English subtitles](https://youtu.be/v97XyyNyhDE) · Videos (Portuguese):
<https://www.youtube.com/playlist?list=PLbQLRzz4S7rQ>

DMOS is an independent project: it is not affiliated with or endorsed by Debian, KDE, Google or
NVIDIA. The ISO ships llama.cpp (MIT licence, © The ggml authors) and the Gemma 4 E2B model (Apache
2.0 licence, by Google) unchanged, each under its own licence; their notices are on the system in
`/usr/share/doc/dmos-ia/`.

## Aplicação para Android

Há uma [aplicação gratuita para Android](https://dmos.cc/app/) para acompanhar o DMOS no telemóvel: as
novidades de cada versão, as notícias das fontes do DMOS Hub, o assistente de ajuda e os guias. Tem menos
de 100 KB, só pede acesso à internet e o código está em [`app-android/`](app-android/).

## Apoiar

O DMOS é gratuito e feito nas horas livres. Se lhe for útil, pode
[apoiar o projeto no GitHub Sponsors](https://github.com/sponsors/diogomadail1000-ship-it). Experimentar, reportar
problemas e partilhar também ajuda muito.

## Licença

O código e os temas deste repositório estão sob a [GPL-3.0-or-later](LICENSE). Exceção: os
wallpapers "Maré", "Aurora" e "Âmbar" que `art/gen_wallpaper.py` gera estão sob a CC BY-SA 4.0.

O Debian, o KDE Plasma, as fontes, os ícones e as outras aplicações incluídas na ISO mantêm as
licenças próprias.

A partir da 1.3, para a DMOS IA responder no próprio computador, a ISO traz duas obras de outros
autores. Vão ao lado da DMOS IA, sem alterações, cada uma com a sua licença:

- **llama.cpp**, o programa que corre o modelo: licença MIT, © The ggml authors. O código-fonte
  está em <https://github.com/ggml-org/llama.cpp> (versão 1.2.0, commit
  `7b923e60af99239b876f33c192b736623ab573cf`) e é compilado sem alterações por `scripts/build.sh`.
- **Gemma 4 E2B**, o modelo: licença Apache 2.0, da Google. O ficheiro é o GGUF publicado pelo
  projeto llama.cpp em <https://huggingface.co/ggml-org/gemma-4-E2B-it-GGUF>
  (`gemma-4-E2B-it-Q4_0.gguf`), byte a byte, conferido pelo SHA-256 na compilação. Um modelo são
  pesos, isto é, um ficheiro de números: não tem código-fonte no sentido habitual.

Os avisos de licença das duas ficam no sistema, em `/usr/share/doc/dmos-ia/`.

A DMOS IA fala com a NVIDIA só com a biblioteca padrão do Python: a partir da 1.3, a ISO já não
inclui o SDK da Anthropic nem outras bibliotecas do PyPI. Os modelos alojados pela NVIDIA são um
serviço da NVIDIA e de quem os criou, e não fazem parte do DMOS.

O DMOS é um projeto independente: não é afiliado à Google, à NVIDIA, ao Debian nem ao KDE, nem
apoiado por eles. Google e Gemma são marcas da Google LLC; NVIDIA e Nemotron são marcas da NVIDIA
Corporation; os outros nomes de modelos pertencem aos respetivos donos.
