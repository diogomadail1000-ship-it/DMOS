# Notas de versão

## 1.3 «Maré» (23 de dezembro de 2026)

### Novidades

- **A DMOS IA funciona logo, sem conta, sem chave e sem internet.** O DMOS passa a trazer um modelo
  de inteligência artificial que corre no próprio computador: o Gemma 4 E2B, da Google, de licença
  livre (Apache 2.0), posto a correr pelo llama.cpp. Abre-se a aplicação e pergunta-se. Nada do
  que se escreve sai do computador, e a aplicação não guarda as conversas em disco.
- **É um modelo pequeno, e a janela di-lo.** Ajuda a perceber um assunto, a escrever um texto ou
  a resolver um problema no sistema, mas sabe menos e engana-se mais do que os modelos grandes.
  Pede um computador com 4 GB de memória ou mais; com menos, a aplicação avisa e oferece a
  alternativa abaixo. O modelo sai da memória dez minutos depois da última pergunta.
- **Quem quiser respostas melhores pode ligar os modelos da NVIDIA.** Nas definições da DMOS IA
  escolhe-se onde corre a IA: neste computador ou nos modelos alojados pela NVIDIA, sem custos,
  com a chave gratuita de cada pessoa, criada em build.nvidia.com. A ISO não traz chave nenhuma,
  e enquanto a IA correr no computador a NVIDIA não é contactada. Por omissão responde o
  Nemotron 3 Ultra; há mais três modelos, e pode escrever-se o nome de qualquer outro do catálogo.
  Quando um modelo é retirado, a DMOS IA passa ao seguinte da lista.
- **Avisos claros antes de colar a chave.** O acesso gratuito da NVIDIA é de experimentação: só
  para maiores de idade, com limite de pedidos e sem garantia de continuidade. As perguntas e as
  respostas seguem para a NVIDIA, nos EUA, que as regista e pode usá-las para melhorar os seus
  produtos. A janela diz tudo isto e tem ligações para os termos e para a política de privacidade
  da NVIDIA.
- **A DMOS IA deixa de ser paga e de pesquisar na web.** Na 1.2 usava o Claude, da Anthropic, com
  uma chave paga. Agora responde com o que o modelo sabe, sem fontes: não conhece as notícias
  mais recentes, e diz isso mesmo quando a pergunta depende delas.
- **A ISO cresce.** O modelo ocupa 2,8 GB: a ISO passa de 2,9 GB para cerca de 5,7 GB, e o
  sistema instalado de cerca de 7 GB para cerca de 10 GB. O modelo vai na ISO como um ficheiro à
  parte, e o instalador copia-o para o disco.

### Segurança

- **Corrigida uma falha da DMOS IA da 1.2.** Uma resposta podia trazer uma imagem, e a janela ia
  buscá-la à internet sem ninguém clicar. Como a 1.2 pesquisava na web, o texto de uma página
  podia levar o modelo a pôr na resposta uma imagem com um endereço à escolha de quem escreveu
  essa página, e esse endereço podia levar consigo partes da conversa. Na 1.3 as respostas não
  carregam imagens nem HTML, e todo o restante texto da janela é mostrado como texto simples.
  Quem tem a 1.2 instalada só recebe esta correção instalando a 1.3.
- A pergunta feita no DMOS Hub deixou de aparecer na lista de processos do sistema.
- A chave nunca segue um redirecionamento: se a API responder com outro endereço, o pedido falha
  em vez de levar a chave para lá.
- A DMOS IA já não inclui o SDK da Anthropic nem bibliotecas do PyPI: fala com a NVIDIA só com a
  biblioteca padrão do Python.
- O programa que corre o modelo no computador (llama.cpp 1.2.0) é compilado para o DMOS a partir
  de um commit fixo, sem página web. É sempre arrancado em modo offline, em que não faz pedidos à
  rede, e não abre nenhuma porta: a aplicação fala com ele por um socket numa pasta que só o
  utilizador consegue abrir, e ele termina quando a janela fecha. O modelo é descarregado de um
  endereço fixo e conferido pelo SHA-256 antes de entrar na ISO.
- Quem escolheu a IA do computador nunca é passado para a NVIDIA sem o saber: se o modelo deixar
  de poder correr, a aplicação avisa e não usa uma chave guardada de outra altura.
- **Quem vem da 1.2:** a chave da Anthropic deixa de ser usada e nunca é enviada. Fica em
  `~/.config/dmos/ia.key`; pode apagar esse ficheiro e revogar a chave na sua conta.

### Correções

- No arranque em BIOS, o menu podia aparecer a 640x480, com o título por cima da primeira entrada.
  Passa a pedir 1024x768 quando o ecrã não oferece os modos mais largos.
- O LibreOffice abria com um aspeto antigo, fora do tema do DMOS, por faltar o pacote que o
  integra no Plasma. Passa a vir instalado.

### Testes

- A IA que corre no computador foi testada no VMware Workstation com o modelo verdadeiro, sem
  rede: na sessão de demonstração, numa instalação completa, no sistema instalado (também depois
  de reiniciar), com a ISO copiada para um disco como para uma pen, em UEFI e em BIOS, e em
  máquinas com 2 e 3 GB de memória, onde a aplicação avisa em vez de correr o modelo. Os cliques e
  as teclas foram dados dentro da sessão. A instalação, o arranque a partir de um disco e os
  ensaios com pouca memória foram feitos com a primeira compilação da 1.3; a publicada foi
  testada na sessão de demonstração.
- As instruções dadas ao modelo foram afinadas lendo cerca de 1300 respostas. O modelo continua a
  enganar-se em contas e conversões, e a inventar pormenores do DMOS que não lhe foram dados.
- A opção da NVIDIA foi testada contra um servidor de ensaio incluído no repositório
  (`scripts/fake_nvidia.py`), **sem chave verdadeira**: chave recusada, chave sem acesso e chave
  aceite, respostas, mudança de modelo e uma resposta com imagens, que não fez nenhum pedido à
  internet. A ligação ao serviço da NVIDIA propriamente dita não foi experimentada.
- Por testar: hardware real, uma pen USB a sério e o Secure Boot. O pormenor está no
  [README](README.md#o-que-foi-testado).

### Limites conhecidos

- Cada pergunta feita no DMOS Hub abre uma janela nova da DMOS IA, mesmo que já haja uma aberta.
- Com 4 GB de memória, o modelo cabe, mas o sistema fica perto do limite: com muitos programas
  abertos, as respostas ficam lentas.

### Atualizações

- Pacotes do Debian 13 «trixie» atualizados até à data da compilação, com as correções de
  segurança publicadas desde a 1.2.

## 1.2 «Maré» (16 de novembro de 2026)

### Novidades

- **DMOS IA, um assistente de pesquisa.** Aplicação nova, na dock: faz-se a pergunta por palavras
  nossas e a resposta vem com as páginas em que se baseia, numeradas e a um clique. Quem responde
  é o Claude, da Anthropic, que pesquisa na web quando a pergunta o pede. Cada pessoa usa a sua
  própria chave da API da Anthropic, paga à utilização: a ISO não traz chave nenhuma, e sem chave
  nada é enviado. A chave fica só no computador, num ficheiro que só o utilizador consegue ler.
  Pode escolher-se o modelo (Claude Opus 5.5, Sonnet 5.5 ou Haiku 5.5), e o DMOS Hub ganhou o
  campo «Pergunte à IA…».
- **Cor e fundo no assistente.** Página nova no Bem-vindo ao DMOS, com três fundos (o Maré e os
  novos Aurora e Âmbar) e seis cores de destaque, que se aplicam de imediato a todo o sistema. O
  assistente passa a ter seis passos.
- **Painel de aplicações em ecrã inteiro.** É o primeiro botão da dock e abre também com
  **Super + A**: todas as aplicações, por categoria, com pesquisa.
- **Em inglês na sessão em inglês.** O assistente, o DMOS Hub e a DMOS IA aparecem em inglês
  quando a sessão está nessa língua, por exemplo com «Try DMOS (English)» no menu de arranque.

### Correções

- **Favoritos do menu de aplicações.** Passam a ser os do DMOS: Firefox, DMOS IA, Dolphin, Konsole,
  LibreOffice Writer, Discover e Definições. Desde a 1.0 o menu mostrava os favoritos de origem do
  Plasma, porque a configuração do DMOS chegava tarde demais para ser lida.
- No menu e no painel de aplicações, a categoria «Ajuda» aparecia em inglês, tal como o campo de
  pesquisa do painel.
- No tema claro, o texto dos botões principais do assistente saía a preto sobre o verde-azulado;
  passou a branco.

### Testes

- Testada no VMware Workstation com cliques e teclado reais dentro da sessão, e não só com
  comandos: o assistente de ponta a ponta, a DMOS IA (chave, perguntas, parar, mudar de modelo), o
  painel de aplicações com **Super + A** e o campo do DMOS Hub.
- Instalação completa a partir da ISO publicada, com «Apagar disco», e arranque do sistema
  instalado: a conta nova recebe o assistente, a dock, os favoritos e a DMOS IA.
- A DMOS IA foi testada contra um servidor de ensaio incluído no repositório, sem chave real. A
  ligação ao serviço da Anthropic propriamente dita não foi experimentada.

### Atualizações

- Pacotes do Debian 13 «trixie» atualizados até à data da compilação, com as correções de
  segurança publicadas desde a 1.1.

## 1.1 «Maré» (4 de novembro de 2026)

### Novidades

- **Flathub ativado de origem.** O Discover mostra as aplicações do Flathub logo no primeiro
  arranque, sem comandos no terminal. A ISO já traz o catálogo do Flathub, por isso as
  aplicações aparecem mesmo antes da primeira atualização, que o Discover faz sozinho.
- **Página "Aplicações populares" no assistente Bem-vindo ao DMOS.** Oito aplicações a um clique:
  Spotify, Visual Studio Code, Steam, Discord, GIMP, OBS Studio, Telegram e Google Chrome. Cada
  uma abre no Discover, onde se veem os detalhes antes de instalar. O assistente passa a ter
  cinco passos.

### Correções

- **Instalador:** a legenda das partições lê-se. O Calamares desenha esse texto sempre a preto, e
  no tema escuro ficava sobre um fundo escuro; agora fica sobre uma faixa clara.

### Testes

- Primeira versão testada também no VMware Workstation, com aceleração 3D: sessão de
  demonstração, instalação completa e arranque do sistema instalado.

### Atualizações

- Pacotes do Debian 13 «trixie» atualizados até à data da compilação, com as correções de
  segurança publicadas desde a 1.0.

## 1.0 «Maré» (2 de novembro de 2026)

Primeira versão.

- Debian 13 «trixie» com KDE Plasma 6 em Wayland, em português de Portugal.
- Identidade visual própria, gerada a partir do código: menu de arranque (GRUB), animação de
  arranque (Plymouth), ecrã de início de sessão (SDDM), estilo Plasma em vidro com variantes
  clara e escura, decoração de janelas, wallpaper procedural «Maré» e instalador Calamares.
- Assistente **Bem-vindo ao DMOS** e painel **DMOS Hub** com hora, saudação e notícias das fontes
  escolhidas.
- Traduções em falta nos ecrãs de bloqueio e de sair.
- ISO híbrida para BIOS e UEFI, com sessão de demonstração.
