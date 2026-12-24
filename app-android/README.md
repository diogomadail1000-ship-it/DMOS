# DMOS para Android

Aplicação companheira do DMOS para o telemóvel. Não é o DMOS em si: serve para acompanhar o projeto e
ter à mão o que ajuda a usar o DMOS no computador.

- **Início:** a versão atual e as novidades, lidas das [notas de versão](../CHANGELOG.md), e a ligação de
  descarga pronta a enviar para o computador, com o código SHA-256 da ISO.
- **Notícias:** as mesmas dez fontes do painel DMOS Hub, e as suas: acrescenta-se qualquer endereço RSS ou
  Atom. Só as fontes ligadas são contactadas, diretamente a partir do telemóvel, sem servidor do DMOS pelo
  meio. Cada notícia pode ser guardada para ler depois.
- **Ajuda:** as perguntas frequentes do projeto, com a mesma lógica do assistente do site, e a passagem
  para as Discussões quando não há resposta.
- **Guias:** os vídeos do canal e os atalhos de teclado do DMOS.

A cor de destaque escolhe-se entre as seis do DMOS. A aplicação é gratuita, só pede a permissão de
internet, não recolhe dados e não tem publicidade nem rastreio.

## Como está feita

Uma `Activity` com uma `WebView` que mostra uma página local (`www/`). O código Java
(`src/cc/dmos/app/MainActivity.java`) dá à página o que um navegador não dá: ler as fontes de notícias
sem as restrições de origem, abrir ligações no navegador e partilhar texto. Nenhuma página da internet
é carregada dentro da aplicação. Os pedidos à rede só são aceites em HTTPS e para o site do DMOS, o
repositório no GitHub, as fontes de notícias do Hub e as que o utilizador acrescentar.

Não usa bibliotecas nem código nativo, por isso o APK tem cerca de 90 KB e serve qualquer processador.
Funciona a partir do Android 7.

O conteúdo vem do resto do repositório, para não haver duas cópias: as fontes de
`org.dmos.hub/contents/code/sources.js`, as perguntas de `.github/assistente/faq.json`, as notas de
`CHANGELOG.md` e os guias de `docs/app/dados.json`. A aplicação traz uma cópia de tudo para funcionar
sem rede e atualiza-a quando há ligação. Os vídeos e os atalhos mudam-se em `docs/app/dados.json`, sem
publicar uma versão nova.

## Compilar

Precisa de um JDK 17 ou mais recente, do Node.js e do Android SDK com `platforms;android-35` e
`build-tools;35.0.0`.

```bash
ANDROID_HOME=/caminho/para/android-sdk app-android/build.sh
```

O APK fica em `app-android/build/`. Sem mais nada, é assinado com uma chave de teste criada na hora e
leva `-teste` no nome: serve para experimentar, não para publicar. Para publicar, assine com a chave do
projeto:

```bash
DMOS_KEYSTORE=/caminho/dmos-android.keystore DMOS_KEY_ALIAS=dmos ANDROID_HOME=... app-android/build.sh
```

A palavra-passe da chave é pedida no terminal e não fica escrita em lado nenhum.

A chave **não está no repositório** e não pode estar. Todas as versões têm de ser assinadas com a
mesma chave, senão o Android recusa a atualização. Foi o que aconteceu entre a 1.0 e a 1.1: a chave da
1.0 perdeu-se, a 1.1 foi assinada com uma chave nova, e quem tinha a 1.0 teve de a desinstalar primeiro.
Guarde uma cópia da chave e da palavra-passe fora do computador onde compila. A chave da 1.1 foi criada
assim, numa pasta fora do repositório:

```bash
keytool -genkeypair -keystore ~/dmos-android.keystore -storetype PKCS12 -alias dmos -keyalg RSA -keysize 4096 -validity 10950 -dname "CN=DMOS, O=DMOS, C=PT"
```

## Estado dos testes

- A interface foi testada no Chromium com uma ponte simulada, nos temas claro e escuro: versão e descarga,
  notícias reais de sete fontes, fontes próprias, notícias guardadas, cores, assistente e guias.
- A leitura das fontes dá o mesmo resultado que a do DMOS Hub nas dez fontes, e responde em milésimos de
  segundo a documentos malformados de 3 MB.
- A página foi aberta diretamente do disco com a política de conteúdo ativa.
- O APK foi verificado com o `aapt2` e o `apksigner`.
- O código passou por uma revisão automática (arranque em Android 7 a 15, segurança da ponte, lógica e
  usabilidade); os 19 problemas confirmados foram corrigidos.

- A versão 1.1 foi experimentada no emulador do Android SDK, com o Android 7.0 (WebView 52) e com o
  Android 15 (WebView 124): instalação, arranque, as quatro abas, uma pergunta ao assistente, uma fonte de
  notícias ligada (lida pela ponte nativa) e o código SHA-256 da ISO lido de dmos.cc, sem falhas da
  aplicação nem erros da página no registo do sistema. Instalar a 1.1 por cima da 1.0 é recusado, como se
  espera com uma chave diferente; depois de desinstalar a 1.0, instala.
- O código compilado da 1.1 é igual ao da 1.0, tirando o número da versão.

**Ainda não foi experimentado num telemóvel verdadeiro.** `targetSdk` é 34: serve para instalar a
partir do site, mas a Google Play exige 35, o que pede tratar as margens do ecrã inteiro em `MainActivity`.
