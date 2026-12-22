import QtQuick
import QtQuick.Window
import QtQuick.Layouts
import QtQuick.Controls as QQC
import org.kde.kirigami as Kirigami

// DMOS IA: ask a question, get an answer from a model that runs on this computer or, for who
// chooses so and brings a key, from one hosted by NVIDIA. The work is done by dmos_ia.py,
// reached here as "backend". Portuguese by default; any other session language gets English.
Window {
    id: win
    width: 960
    height: 760
    minimumWidth: 640
    minimumHeight: 680
    visible: true
    title: t("DMOS IA", "DMOS AI")
    color: pal.window

    SystemPalette { id: pal }

    readonly property bool pt: Qt.locale().name.indexOf("pt") === 0
    function t(portuguese, english) { return pt ? portuguese : english }

    // Colours come from the desktop theme, so the window follows light, dark and the accent.
    readonly property color ink: pal.windowText
    readonly property color inkDim: Qt.rgba(ink.r, ink.g, ink.b, 0.64)
    readonly property color line: Qt.rgba(ink.r, ink.g, ink.b, 0.13)
    readonly property color tile: Qt.rgba(ink.r, ink.g, ink.b, 0.06)
    readonly property color accent: pal.highlight
    // Not "onAccent": QML reads a name of that shape as a signal handler.
    readonly property color accentText: pal.highlightedText
    readonly property real column: Math.min(width - 56, 780)

    // Where the answers come from: this computer, or NVIDIA.
    readonly property bool local: backend.source === "local"
    // Questions can be asked: on this computer always, at NVIDIA once there is a key.
    readonly property bool ready: local || backend.hasKey
    // The settings that only make sense for NVIDIA once it is in use: its models and the key.
    readonly property bool nvidiaSettings: !local && backend.hasKey
    // Light text means a dark theme.
    readonly property color warning: ink.hslLightness > 0.5 ? "#FF8A70" : "#B3261E"
    function localProblemText() {
        return backend.localProblem === "memory"
             ? t("Este computador tem pouca memória para a IA que vem com o DMOS, que precisa de " + backend.localModel.ram + " GB.",
                 "This computer has too little memory for the AI that comes with DMOS, which needs " + backend.localModel.ram + " GB.")
             : backend.localProblem === "missing"
             ? t("A IA que corre no computador não está instalada neste sistema.",
                 "The AI that runs on the computer is not installed on this system.")
             : ""
    }
    function useSource(source) {
        if (!backend.setSource(source)) return
        settingsOpen = false
    }

    // The model in use, when it is not one of those the app offers by name.
    readonly property string otherModel: {
        var offered = backend.models
        for (var i = 0; i < offered.length; i++) if (offered[i].id === backend.model) return ""
        return backend.model
    }
    // The name typed for another model is not one NVIDIA has.
    property bool modelProblem: false

    property bool settingsOpen: false
    property string keyProblem: ""
    // A question that arrived with the launch (from the Hub) before there was a key.
    property string waiting: ""
    // Where the link under the pointer really leads.
    property string hovered: ""

    function openLink(url) {
        if (/^https?:\/\//i.test(url)) Qt.openUrlExternally(url)
    }

    function entry(who, body) {
        return { who: who, body: body, status: who === "ai" ? "thinking" : "", note: "",
                 problem: "", problemDetail: "", done: who !== "ai" }
    }
    function send(text) {
        text = text.trim()
        if (!text || backend.busy || !ready) return false
        chat.append(entry("user", text))
        backend.ask(text)
        return true
    }
    function submit() {
        if (settingsOpen) return
        if (send(input.text)) input.text = ""
    }
    function retry(index) {
        // The failed answer and its question leave the list, and the question is asked again.
        var question = chat.get(index - 1).body
        chat.remove(index - 1, 2)
        hovered = ""
        send(question)
    }
    // A failure that asking again cannot fix: what does fix it is a new conversation or a
    // change in the settings.
    readonly property var lasting: ["full", "auth", "model", "permission", "credit"]
    function recover(index, code) {
        if (input.text.trim() === "") input.text = chat.get(index - 1).body
        if (code === "full") backend.newConversation()
        else settingsOpen = true
    }
    onSettingsOpenChanged: {
        if (settingsOpen) {
            modelProblem = false
            // Typing must not reach the question box behind the dialog.
            settingsPanel.forceActiveFocus()
            // A name typed and left unused does not stay there to be taken for the one in use.
            otherField.text = Qt.binding(function () { return win.otherModel })
        } else {
            focusWhereTypingGoes()
        }
    }
    function focusWhereTypingGoes() {
        if (ready) input.forceActiveFocus()
        else keyField.forceActiveFocus()  // the question box is hidden: nothing typed may end up in it
    }
    // Questions can be asked again, or no longer can.
    onReadyChanged: {
        keyProblem = ""
        keyField.text = ""
        focusWhereTypingGoes()
        // Only the question that came with the launch is sent by itself, and only if nobody
        // touched it; anything else in the box waits for its author.
        // It is asked even behind the settings, when it was there that the place was chosen.
        if (ready && waiting !== "" && input.text === waiting && send(waiting)) input.text = ""
        waiting = ""
    }
    function checkKey() {
        keyProblem = ""  // what the last attempt said is no longer true of this one
        backend.saveKey(keyField.text)
    }
    function setLast(name, value) {
        if (chat.count > 0 && chat.get(chat.count - 1).who === "ai") chat.setProperty(chat.count - 1, name, value)
    }

    function noteText(note) {
        // The model on this computer only stops short when what it reads at once is full: asking
        // it to continue would send it less of the conversation, not more.
        return (note === "cut" || note === "spent") && local
                 ? t("A resposta ficou incompleta: a pergunta e a resposta já não cabem no que o modelo deste computador lê de uma vez. Peça uma resposta mais curta, encurte a pergunta ou comece uma conversa nova.",
                     "The answer was cut short: the question and the answer no longer fit in what the model on this computer reads at once. Ask for a shorter answer, shorten the question or start a new conversation.")
             : note === "cut" ? t("A resposta ficou incompleta por ser muito longa. Peça-lhe que continue.",
                                  "The answer was cut short for being too long. Ask it to continue.")
             : note === "spent" ? t("O modelo gastou todo o espaço da resposta a pensar e não chegou a escrever. Tente de novo ou escolha outro modelo nas definições.",
                                    "The model used up the whole length of the answer thinking and never got to write. Try again or pick another model in the settings.")
             : note === "empty" ? t("O modelo não devolveu texto. Tente fazer a pergunta de outra forma.",
                                    "The model returned no text. Try asking in a different way.")
             : note === "refused" ? t("O modelo não respondeu a este pedido.", "The model did not answer this request.")
             : note === "stopped" ? t("Resposta interrompida.", "Answer stopped.")
             : ""
    }
    function problemText(code, detail) {
        return code === "auth" ? t("A NVIDIA não aceitou a sua chave. Pode ter expirado ou sido apagada: nas definições, esqueça-a e indique uma nova.",
                                   "NVIDIA did not accept your key. It may have expired or been deleted: in the settings, forget it and enter a new one.")
             : code === "credit" ? t("A NVIDIA pede pagamento para este pedido: a utilização gratuita desta conta ou deste modelo acabou. Escolha outro modelo nas definições ou veja a conta em build.nvidia.com.",
                                     "NVIDIA asks for payment for this request: free use of this account or of this model has ended. Pick another model in the settings or check the account at build.nvidia.com.")
             : code === "rate" ? t("Demasiados pedidos em pouco tempo: a utilização gratuita tem um limite por minuto. Aguarde um momento e tente de novo.",
                                   "Too many requests in a short time: free use has a limit per minute. Wait a moment and try again.")
             : code === "network" ? t("Sem ligação à internet, ou a NVIDIA não respondeu.",
                                      "No internet connection, or NVIDIA did not respond.")
             : code === "overloaded" ? t("O serviço da NVIDIA está sobrecarregado ou indisponível. Tente de novo daqui a pouco.",
                                         "The NVIDIA service is overloaded or unavailable. Try again in a little while.")
             : code === "model" ? t("A NVIDIA não tem disponível para a sua conta este modelo nem os outros que a DMOS IA conhece. Nas definições, escreva o nome de outro modelo de build.nvidia.com; se nenhum responder, confirme lá que a conta tem acesso à API.",
                                    "NVIDIA has neither this model nor the others DMOS AI knows available for your account. In the settings, type the name of another model from build.nvidia.com; if none answers, check there that the account has access to the API.")
             : code === "permission" ? t("A NVIDIA recusou o pedido: a sua conta não tem acesso à API ou a este modelo. Confirme em build.nvidia.com que a conta está verificada. Detalhe: ",
                                         "NVIDIA refused the request: your account has no access to the API or to this model. Check at build.nvidia.com that the account is verified. Detail: ") + detail
             : code === "full" && local ? t("A pergunta é demasiado longa para o modelo deste computador, ou a conversa já não cabe nele. Encurte a pergunta ou comece uma conversa nova; a pergunta fica na caixa.",
                                            "The question is too long for the model on this computer, or the conversation no longer fits in it. Shorten the question or start a new conversation; the question stays in the box.")
             : code === "full" ? t("A conversa ficou demasiado longa para o modelo. Comece uma conversa nova; a pergunta fica na caixa.",
                                   "The conversation is too long for the model. Start a new conversation; the question stays in the box.")
             : code === "request" ? t("A NVIDIA rejeitou este pedido. Se voltar a acontecer nesta conversa, comece uma nova. Detalhe: ",
                                      "NVIDIA rejected this request. If it happens again in this conversation, start a new one. Detail: ") + detail
             : code === "local-memory" ? t("Este computador não tem memória livre suficiente para a IA. Feche outras aplicações e tente de novo, ou escolha a NVIDIA nas definições.",
                                           "This computer does not have enough free memory for the AI. Close other applications and try again, or choose NVIDIA in the settings.")
             : code === "local" ? t("A IA deste computador não arrancou ou deixou de responder. Tente de novo. Detalhe: ",
                                    "The AI on this computer did not start or stopped answering. Try again. Detail: ") + detail
             : t("Algo correu mal: ", "Something went wrong: ") + detail
    }
    function keyProblemText(why) {
        return why === "" ? ""
             : why === "empty" ? t("Cole a chave no campo acima.", "Paste the key in the field above.")
             : why === "invalid" ? t("A NVIDIA não aceitou esta chave. Confirme que a copiou inteira. Se acabou de a criar e está certa, a conta pode ainda não ter acesso à API: confirme em build.nvidia.com.",
                                     "NVIDIA did not accept this key. Check that you copied all of it. If you have just created it and it is right, the account may not have access to the API yet: check at build.nvidia.com.")
             : why === "foreign" ? t("Esta chave parece ser de outro serviço e não foi enviada. As chaves da NVIDIA começam por nvapi-: crie uma em build.nvidia.com.",
                                     "This looks like the key of another service and was not sent. NVIDIA's keys begin with nvapi-: create one at build.nvidia.com.")
             : why === "forbidden" ? t("A NVIDIA conhece a chave, mas não lhe dá acesso aos modelos. A conta pode ainda não estar verificada: confirme em build.nvidia.com e, se o problema continuar, peça ajuda à NVIDIA.",
                                       "NVIDIA knows the key but gives it no access to the models. The account may not be verified yet: check at build.nvidia.com and, if the problem persists, ask NVIDIA for help.")
             : why === "network" ? t("Sem ligação à internet, ou a NVIDIA não respondeu: não foi possível verificar a chave.",
                                     "No internet connection, or NVIDIA did not respond: the key could not be checked.")
             : why === "service" ? t("A NVIDIA não respondeu como esperado. Tente de novo daqui a pouco.",
                                     "NVIDIA did not answer as expected. Try again in a little while.")
             : why.indexOf("check:") === 0 ? t("Não foi possível verificar a chave: ", "The key could not be checked: ") + why.slice(6)
             : t("Não foi possível guardar a chave: ", "The key could not be saved: ") + why.replace("storage:", "")
    }

    ListModel { id: chat }

    Connections {
        target: backend
        function onAnswerStarted() {
            chat.append(win.entry("ai", ""))
            view.follow = true
        }
        function onAnswerText(richText) { win.setLast("body", richText) }
        function onAnswerStatus(kind) { win.setLast("status", kind) }
        function onAnswerFinished(note) {
            win.setLast("note", note)
            win.setLast("done", true)
        }
        function onAnswerFailed(code, detail) {
            win.setLast("problem", code)
            win.setLast("problemDetail", detail)
            win.setLast("done", true)
            // The question goes back to the box, so it survives the new conversation or the
            // change in the settings that comes next, whichever way the person gets there.
            if (win.lasting.indexOf(code) >= 0 && chat.count > 1 && input.text.trim() === "")
                input.text = chat.get(chat.count - 2).body
        }
        function onConversationCleared() {
            chat.clear()
            win.hovered = ""
        }
        function onKeyRejected(why) { win.keyProblem = why }
    }

    Component.onCompleted: {
        if (firstQuestion && !send(firstQuestion)) {
            input.text = firstQuestion
            waiting = firstQuestion
        }
        focusWhereTypingGoes()
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // ---- Top bar ----
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 20
            Layout.rightMargin: 14
            Layout.topMargin: 12
            Layout.bottomMargin: 6
            spacing: 10
            Kirigami.Icon { source: "dmos-ia"; implicitWidth: 30; implicitHeight: 30 }
            Text {
                textFormat: Text.PlainText
                text: win.title
                color: win.ink
                font.family: "Inter"
                font.weight: Font.DemiBold
                font.pixelSize: 17
            }
            Rectangle {
                // Where the answers come from, always in sight.
                visible: win.ready
                // A model named by hand can have a long name: it is cut, the window stays its width.
                implicitWidth: Math.min(modelLabel.implicitWidth + 22, 300)
                implicitHeight: 26
                radius: 13
                color: modelArea.containsMouse ? win.line : win.tile
                Text {
                    textFormat: Text.PlainText
                    id: modelLabel
                    anchors.centerIn: parent
                    width: Math.min(implicitWidth, parent.width - 22)
                    elide: Text.ElideRight
                    text: win.local ? win.t("Neste computador", "On this computer") : "NVIDIA · " + backend.modelName
                    color: win.inkDim
                    font.family: "Inter"
                    font.pixelSize: 12
                }
                MouseArea {
                    id: modelArea
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: win.settingsOpen = true
                }
            }
            Rectangle {
                // Never in normal use: only when a test points the app at a stand-in for NVIDIA
                // or for the model on this computer.
                visible: backend.testServer !== "" || backend.testModel !== ""
                implicitWidth: testLabel.implicitWidth + 22
                implicitHeight: 26
                radius: 13
                color: Qt.rgba(1, 0.42, 0.36, 0.2)
                border.color: Qt.rgba(1, 0.42, 0.36, 0.7)
                Text {
                    id: testLabel
                    anchors.centerIn: parent
                    textFormat: Text.PlainText
                    text: win.t("Ensaio: ", "Test: ") + (win.local && backend.testModel !== "" ? backend.testModel : backend.testServer || backend.testModel)
                    color: win.ink
                    font.family: "Inter"
                    font.pixelSize: 12
                }
            }
            Item { Layout.fillWidth: true }
            Pill {
                visible: chat.count > 0
                secondary: true
                compact: true
                label: win.t("Nova conversa", "New conversation")
                onActivated: backend.newConversation()
            }
            Rectangle {
                implicitWidth: 36; implicitHeight: 36; radius: 18
                color: gearArea.containsMouse ? win.tile : "transparent"
                Kirigami.Icon { anchors.centerIn: parent; source: "configure"; width: 20; height: 20 }
                MouseArea {
                    id: gearArea
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: win.settingsOpen = true
                }
            }
        }

        // ---- Middle: connect a key, an empty conversation, or the conversation ----
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            // NVIDIA was chosen and there is no key yet. The page scrolls when the window is
            // too short for it.
            Flickable {
                id: keyPage
                visible: !win.ready
                anchors.fill: parent
                clip: true
                contentWidth: width
                contentHeight: Math.max(height, keyColumn.implicitHeight + 24)
                interactive: contentHeight > height
                boundsBehavior: Flickable.StopAtBounds
                QQC.ScrollBar.vertical: QQC.ScrollBar { }
                ColumnLayout {
                    id: keyColumn
                    x: (keyPage.width - width) / 2
                    y: (keyPage.contentHeight - implicitHeight) / 2
                    width: Math.min(keyPage.width - 56, 600)
                    spacing: 14
                    Kirigami.Icon {
                        // Gives its place to the text when the window is short or there is more to say.
                        visible: win.height >= 760 && win.waiting === ""
                        Layout.alignment: Qt.AlignHCenter
                        source: "dmos-ia"
                        implicitWidth: 72
                        implicitHeight: 72
                    }
                    Text {
                        textFormat: Text.PlainText
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        text: win.t("Ligue a DMOS IA à NVIDIA", "Connect DMOS AI to NVIDIA")
                        color: win.ink
                        font.family: "Inter Display"
                        font.weight: Font.Light
                        font.pixelSize: 34
                    }
                    Text {
                        textFormat: Text.PlainText
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        lineHeight: 1.25
                        text: (backend.localProblem !== "" ? win.localProblemText() + " " : "")
                              + (backend.localProblem !== ""
                                 ? win.t("Em vez dela, a DMOS IA pode usar modelos alojados pela NVIDIA, sem custos.",
                                         "Instead, DMOS AI can use models hosted by NVIDIA, at no cost.")
                                 : win.t("Os modelos alojados pela NVIDIA são muito maiores do que o deste computador e respondem melhor, sem custos.",
                                         "The models hosted by NVIDIA are far larger than the one on this computer and answer better, at no cost."))
                              + " " + win.t("Só precisa de internet, de uma conta gratuita na NVIDIA e de uma chave, que é só sua.",
                                            "All you need is an internet connection, a free NVIDIA account and a key, which is yours alone.")
                        color: win.inkDim
                        font.family: "Inter"
                        font.pixelSize: 15
                    }
                    Rectangle {
                        Layout.topMargin: 10
                        Layout.fillWidth: true
                        implicitHeight: steps.implicitHeight + 40
                        radius: 18
                        color: win.tile
                        border.color: win.line
                        ColumnLayout {
                            id: steps
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.margins: 20
                            spacing: 12
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 12
                                Text {
                                    textFormat: Text.PlainText
                                    Layout.fillWidth: true
                                    wrapMode: Text.WordWrap
                                    text: win.t("1.  Abra a página da NVIDIA (está em inglês), escreva o seu email e siga os passos para criar a conta gratuita. Depois, nessa página, crie uma chave e copie-a.",
                                                "1.  Open NVIDIA's page, enter your email and follow the steps to create the free account. Then, on that page, create a key and copy it.")
                                    color: win.ink
                                    font.family: "Inter"
                                    font.pixelSize: 15
                                }
                                Pill {
                                    secondary: true
                                    compact: true
                                    label: win.t("Abrir a página", "Open the page")
                                    onActivated: win.openLink("https://build.nvidia.com/settings/api-keys")
                                }
                            }
                            Text {
                                textFormat: Text.PlainText
                                text: win.t("2.  Cole a chave aqui", "2.  Paste the key here")
                                color: win.ink
                                font.family: "Inter"
                                font.pixelSize: 15
                            }
                            Text {
                                // A question that came from the Hub before there was a key.
                                visible: win.waiting !== ""
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                textFormat: Text.PlainText
                                text: win.t("A pergunta que fez fica à espera e é feita assim que a chave for aceite.",
                                            "The question you asked is waiting and will be asked as soon as the key is accepted.")
                                color: win.inkDim
                                font.family: "Inter"
                                font.pixelSize: 13
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 10
                                Rectangle {
                                    Layout.fillWidth: true
                                    implicitHeight: 44
                                    radius: 22
                                    color: pal.base
                                    border.width: keyField.activeFocus ? 2 : 1
                                    border.color: keyField.activeFocus ? win.accent : win.line
                                    TextInput {
                                        id: keyField
                                        anchors.fill: parent
                                        anchors.leftMargin: 18
                                        anchors.rightMargin: 18
                                        verticalAlignment: TextInput.AlignVCenter
                                        clip: true
                                        echoMode: TextInput.Password
                                        readOnly: backend.checkingKey
                                        selectByMouse: true
                                        color: pal.text
                                        selectionColor: win.accent
                                        selectedTextColor: win.accentText
                                        font.family: "Inter"
                                        font.pixelSize: 15
                                        onTextEdited: win.keyProblem = ""
                                        onAccepted: win.checkKey()
                                    }
                                    Text {
                                        textFormat: Text.PlainText
                                        anchors.fill: keyField
                                        verticalAlignment: Text.AlignVCenter
                                        visible: keyField.text.length === 0
                                        text: "nvapi-…"
                                        color: win.inkDim
                                        font: keyField.font
                                    }
                                }
                                Pill {
                                    enabled: !backend.checkingKey
                                    label: backend.checkingKey ? win.t("A verificar…", "Checking…") : win.t("Guardar", "Save")
                                    onActivated: win.checkKey()
                                }
                            }
                            Text {
                                Layout.fillWidth: true
                                visible: win.keyProblem !== "" || backend.checkingKey
                                wrapMode: Text.WordWrap
                                textFormat: Text.PlainText
                                text: backend.checkingKey ? win.t("A NVIDIA está a verificar a chave. Pode demorar cerca de um minuto.",
                                                                  "NVIDIA is checking the key. This can take about a minute.")
                                                          : win.keyProblemText(win.keyProblem)
                                color: backend.checkingKey ? win.inkDim : win.warning
                                font.family: "Inter"
                                font.pixelSize: 14
                            }
                        }
                    }
                    Pill {
                        // The way back to the answers that need no account.
                        visible: backend.localProblem === ""
                        Layout.alignment: Qt.AlignHCenter
                        secondary: true
                        compact: true
                        enabled: !backend.checkingKey
                        label: win.t("Usar antes a IA deste computador", "Use the AI on this computer instead")
                        onActivated: win.useSource("local")
                    }
                    Text {
                        textFormat: Text.PlainText
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        lineHeight: 1.2
                        text: win.t("É o acesso gratuito de experimentação da NVIDIA: serve para testar e avaliar os modelos, não para uso em produção; é só para maiores de idade, tem limite de pedidos e pode não estar sempre disponível. A NVIDIA, nos EUA, regista as perguntas e as respostas e pode usá-las para melhorar os seus produtos: não escreva dados pessoais nem confidenciais. A chave é pessoal e não se partilha: fica guardada só neste computador e é enviada apenas à NVIDIA. O DMOS é um projeto independente: não é da NVIDIA nem é apoiado por ela.",
                                    "This is NVIDIA's free trial access: it is meant for testing and evaluating the models, not for production use; it is for adults only, has a limit on requests and may not always be available. NVIDIA, in the USA, records questions and answers and may use them to improve its products: do not write personal or confidential data. The key is personal and must not be shared: it is stored on this computer only and is sent to NVIDIA alone. DMOS is an independent project: it is not affiliated with or endorsed by NVIDIA.")
                        color: win.inkDim
                        font.family: "Inter"
                        font.pixelSize: 13
                    }
                    Row {
                        Layout.alignment: Qt.AlignHCenter
                        spacing: 10
                        Pill {
                            secondary: true
                            compact: true
                            label: win.t("Termos da NVIDIA", "NVIDIA's terms")
                            onActivated: win.openLink("https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf")
                        }
                        Pill {
                            secondary: true
                            compact: true
                            label: win.t("Privacidade da NVIDIA", "NVIDIA's privacy policy")
                            onActivated: win.openLink("https://www.nvidia.com/en-us/about-nvidia/privacy-policy/")
                        }
                    }
                }
            }

            // Nothing asked yet.
            ColumnLayout {
                visible: win.ready && chat.count === 0
                anchors.centerIn: parent
                width: win.column
                spacing: 12
                Kirigami.Icon { Layout.alignment: Qt.AlignHCenter; source: "dmos-ia"; implicitWidth: 76; implicitHeight: 76 }
                Text {
                    textFormat: Text.PlainText
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    text: win.t("O que quer saber?", "What would you like to know?")
                    color: win.ink
                    font.family: "Inter Display"
                    font.weight: Font.Light
                    font.pixelSize: 38
                }
                Text {
                    textFormat: Text.PlainText
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
                    text: win.local
                          ? win.t("Pergunte por palavras suas. A IA corre neste computador: nada do que escreve sai dele, e funciona sem internet. É um modelo pequeno: responde com o que aprendeu e não pesquisa na web.",
                                  "Ask in your own words. The AI runs on this computer: nothing you write leaves it, and it works without internet. It is a small model: it answers from what it has learned and does not search the web.")
                          : win.t("Pergunte por palavras suas. O modelo, alojado pela NVIDIA, responde com o que aprendeu: não pesquisa na web.",
                                  "Ask in your own words. The model, hosted by NVIDIA, answers from what it has learned: it does not search the web.")
                    color: win.inkDim
                    font.family: "Inter"
                    font.pixelSize: 16
                }
                GridLayout {
                    Layout.topMargin: 16
                    Layout.fillWidth: true
                    columns: win.column > 600 ? 2 : 1
                    columnSpacing: 10
                    rowSpacing: 10
                    Repeater {
                        model: win.pt
                               ? ["Como instalo uma aplicação no DMOS?", "Explica-me o que é um Flatpak",
                                  "Compara o Firefox e o Chrome em privacidade", "Dá-me ideias para um jantar rápido"]
                               : ["How do I install an app on DMOS?", "Explain what a Flatpak is",
                                  "Compare Firefox and Chrome on privacy", "Give me ideas for a quick dinner"]
                        delegate: Rectangle {
                            id: chip
                            required property string modelData
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            implicitHeight: 46
                            radius: 14
                            color: chipArea.containsMouse ? Qt.rgba(win.accent.r, win.accent.g, win.accent.b, 0.16) : win.tile
                            border.color: chipArea.containsMouse ? win.accent : win.line
                            Text {
                                textFormat: Text.PlainText
                                anchors.fill: parent
                                anchors.leftMargin: 16
                                anchors.rightMargin: 16
                                verticalAlignment: Text.AlignVCenter
                                elide: Text.ElideRight
                                text: chip.modelData
                                color: win.ink
                                font.family: "Inter"
                                font.pixelSize: 14
                            }
                            MouseArea {
                                id: chipArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: win.send(chip.modelData)
                            }
                        }
                    }
                }
            }

            // The conversation.
            ListView {
                id: view
                anchors.fill: parent
                visible: win.ready && chat.count > 0
                clip: true
                model: chat
                spacing: 22
                topMargin: 14
                bottomMargin: 18
                boundsBehavior: Flickable.StopAtBounds
                cacheBuffer: 4000
                QQC.ScrollBar.vertical: QQC.ScrollBar {
                    onPressedChanged: view.follow = !pressed && view.atYEnd
                }

                // Follows the answer as it grows, until the reader scrolls away from the end.
                property bool follow: true
                onContentHeightChanged: if (follow) Qt.callLater(positionViewAtEnd)
                onMovingChanged: if (!moving) follow = atYEnd

                delegate: Item {
                    id: row
                    required property int index
                    required property string who
                    required property string body
                    required property string status
                    required property string note
                    required property string problem
                    required property string problemDetail
                    required property bool done
                    readonly property real gutter: (view.width - win.column) / 2

                    width: view.width
                    height: who === "user" ? bubble.height : answer.height

                    // A question.
                    Rectangle {
                        id: bubble
                        visible: row.who === "user"
                        x: row.gutter + win.column - width
                        width: Math.min(question.implicitWidth + 36, win.column * 0.82)
                        height: question.contentHeight + 24
                        radius: 18
                        color: Qt.rgba(win.accent.r, win.accent.g, win.accent.b, 0.18)
                        TextEdit {
                            id: question
                            x: 18
                            y: 12
                            width: bubble.width - 36
                            text: row.who === "user" ? row.body : ""
                            textFormat: TextEdit.PlainText
                            readOnly: true
                            selectByMouse: true
                            wrapMode: TextEdit.Wrap
                            color: win.ink
                            selectionColor: win.accent
                            selectedTextColor: win.accentText
                            font.family: "Inter"
                            font.pixelSize: 15
                        }
                    }

                    // An answer.
                    Column {
                        id: answer
                        visible: row.who === "ai"
                        x: row.gutter
                        width: win.column
                        spacing: 12

                        TextEdit {
                            width: parent.width
                            visible: row.body.length > 0
                            text: row.who === "ai" ? row.body : ""
                            textFormat: TextEdit.RichText
                            readOnly: true
                            selectByMouse: true
                            wrapMode: TextEdit.Wrap
                            color: win.ink
                            selectionColor: win.accent
                            selectedTextColor: win.accentText
                            font.family: "Inter"
                            font.pixelSize: 15
                            onLinkActivated: function (link) { win.openLink(link) }
                            onLinkHovered: function (link) { win.hovered = link }
                            HoverHandler {
                                cursorShape: parent.hoveredLink ? Qt.PointingHandCursor : Qt.IBeamCursor
                            }
                        }

                        // What is going on while the answer is not there yet.
                        Row {
                            id: working
                            visible: !row.done && row.status !== "writing"
                            spacing: 10
                            Row {
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 5
                                Repeater {
                                    model: 3
                                    Rectangle {
                                        required property int index
                                        width: 7; height: 7; radius: 3.5
                                        color: win.accent
                                        opacity: 0.3
                                        SequentialAnimation on opacity {
                                            loops: Animation.Infinite
                                            running: working.visible
                                            PauseAnimation { duration: index * 160 }
                                            NumberAnimation { to: 1; duration: 320 }
                                            NumberAnimation { to: 0.3; duration: 320 }
                                            PauseAnimation { duration: (2 - index) * 160 }
                                        }
                                    }
                                }
                            }
                            Text {
                                width: Math.min(implicitWidth, win.column - 60)
                                elide: Text.ElideRight
                                textFormat: Text.PlainText
                                // The model on this computer is read from the disk before the first answer.
                                text: row.status === "loading" ? win.t("A preparar a IA deste computador…", "Getting the AI on this computer ready…")
                                                               : win.t("A pensar…", "Thinking…")
                                color: win.inkDim
                                font.family: "Inter"
                                font.pixelSize: 14
                            }
                        }

                        Text {
                            visible: text.length > 0
                            width: parent.width
                            wrapMode: Text.WordWrap
                            textFormat: Text.PlainText
                            text: win.noteText(row.note)
                            color: win.inkDim
                            font.family: "Inter"
                            font.italic: true
                            font.pixelSize: 13
                        }

                        // Something went wrong.
                        Rectangle {
                            visible: row.problem !== ""
                            width: parent.width
                            height: problemRow.implicitHeight + 28
                            radius: 14
                            color: Qt.rgba(1, 0.42, 0.36, 0.12)
                            border.color: Qt.rgba(1, 0.42, 0.36, 0.5)
                            RowLayout {
                                id: problemRow
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.verticalCenter: parent.verticalCenter
                                anchors.margins: 16
                                spacing: 14
                                Text {
                                    Layout.fillWidth: true
                                    wrapMode: Text.WrapAtWordBoundaryOrAnywhere
                                    textFormat: Text.PlainText
                                    text: win.problemText(row.problem, row.problemDetail)
                                    color: win.ink
                                    font.family: "Inter"
                                    font.pixelSize: 14
                                }
                                Pill {
                                    secondary: true
                                    compact: true
                                    visible: row.index === chat.count - 1
                                    // Not "settings": that is the name of the settings dialog's own column.
                                    readonly property bool toNewConversation: row.problem === "full"
                                    readonly property bool toSettings: !toNewConversation && win.lasting.indexOf(row.problem) >= 0
                                    label: toSettings ? win.t("Definições", "Settings")
                                         : toNewConversation ? win.t("Nova conversa", "New conversation")
                                         : win.t("Tentar de novo", "Try again")
                                    onActivated: toSettings || toNewConversation ? win.recover(row.index, row.problem) : win.retry(row.index)
                                }
                            }
                        }
                    }
                }
            }
        }

        // ---- Question box ----
        Rectangle {
            visible: win.ready
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: win.column
            Layout.preferredHeight: Math.min(Math.max(54, input.contentHeight + 32), 170)
            Layout.topMargin: 6
            radius: 27
            color: pal.base
            border.width: input.activeFocus ? 2 : 1
            border.color: input.activeFocus ? win.accent : win.line

            Flickable {
                id: inputFlick
                anchors.fill: parent
                anchors.leftMargin: 22
                anchors.rightMargin: 62
                anchors.topMargin: 16
                anchors.bottomMargin: 16
                contentHeight: input.contentHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                TextEdit {
                    id: input
                    width: inputFlick.width
                    wrapMode: TextEdit.Wrap
                    selectByMouse: true
                    color: pal.text
                    selectionColor: win.accent
                    selectedTextColor: win.accentText
                    font.family: "Inter"
                    font.pixelSize: 15
                    // Enter sends; Shift+Enter starts a new line.
                    Keys.onPressed: function (event) {
                        if ((event.key === Qt.Key_Return || event.key === Qt.Key_Enter) && !(event.modifiers & Qt.ShiftModifier)) {
                            event.accepted = true
                            win.submit()
                        }
                    }
                    onCursorRectangleChanged: {
                        if (cursorRectangle.y < inputFlick.contentY) inputFlick.contentY = cursorRectangle.y
                        else if (cursorRectangle.y + cursorRectangle.height > inputFlick.contentY + inputFlick.height)
                            inputFlick.contentY = cursorRectangle.y + cursorRectangle.height - inputFlick.height
                    }
                }
            }
            Text {
                textFormat: Text.PlainText
                anchors.left: parent.left
                anchors.leftMargin: 22
                anchors.verticalCenter: parent.verticalCenter
                visible: input.text.length === 0 && !input.inputMethodComposing
                text: win.t("Pergunte qualquer coisa…", "Ask anything…")
                color: win.inkDim
                font: input.font
            }
            // Send, or stop while an answer is on its way.
            Rectangle {
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.margins: 8
                width: 38; height: 38; radius: 19
                readonly property bool usable: backend.busy || input.text.trim().length > 0
                color: !usable ? win.tile : sendArea.containsMouse ? Qt.lighter(win.accent, 1.1) : win.accent
                Rectangle {
                    visible: backend.busy
                    anchors.centerIn: parent
                    width: 12; height: 12; radius: 3
                    color: win.accentText
                }
                Text {
                    textFormat: Text.PlainText
                    visible: !backend.busy
                    anchors.centerIn: parent
                    anchors.verticalCenterOffset: -1
                    text: "↑"
                    color: parent.usable ? win.accentText : win.inkDim
                    font.family: "Inter"
                    font.weight: Font.DemiBold
                    font.pixelSize: 20
                }
                MouseArea {
                    id: sendArea
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: parent.usable ? Qt.PointingHandCursor : Qt.ArrowCursor
                    onClicked: backend.busy ? backend.stop() : win.submit()
                }
            }
        }
        Text {
            visible: win.ready
            Layout.fillWidth: true
            Layout.leftMargin: 28
            Layout.rightMargin: 28
            Layout.topMargin: 8
            Layout.bottomMargin: 12
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            textFormat: Text.PlainText
            // The reminder that these are an AI's answers is always there, long conversation or not.
            text: (!backend.heavy ? ""
                   : win.local ? win.t("Conversa longa: o modelo deste computador só lê a parte mais recente. Considere começar uma nova.",
                                       "Long conversation: the model on this computer reads only the latest part. Consider starting a new one.") + "\n"
                   : win.t("Esta conversa já vai longa e o modelo pode perder o fio. Considere começar uma nova.",
                           "This conversation is getting long and the model may lose track. Consider starting a new one.") + "\n")
                + win.t("Respostas geradas por IA: podem estar erradas e não pesquisam na web. Confirme o que for importante.",
                        "Answers generated by AI: they can be wrong and do not search the web. Check anything important.")
            // Hidden, not removed, while a link is pointed at: the footer keeps its height.
            color: win.hovered !== "" ? "transparent" : backend.heavy ? win.ink : win.inkDim
            font.family: "Inter"
            font.pixelSize: 12
            Text {
                // Where the link under the pointer really leads.
                visible: win.hovered !== ""
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideMiddle
                textFormat: Text.PlainText
                text: win.hovered
                color: win.inkDim
                font: parent.font
            }
        }
        Item { visible: !win.ready; Layout.preferredHeight: 20 }
    }

    // ---- Settings ----
    Rectangle {
        id: settingsPanel
        anchors.fill: parent
        visible: win.settingsOpen
        color: Qt.rgba(0, 0, 0, 0.45)
        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            onClicked: win.settingsOpen = false
            onWheel: function (wheel) { wheel.accepted = true }
        }
        Rectangle {
            anchors.centerIn: parent
            width: Math.min(parent.width - 48, 500)
            // The dialog scrolls when the window is too short for all of it.
            height: Math.min(settings.implicitHeight + 48, parent.height - 32)
            radius: 20
            color: pal.window
            border.color: win.line
            MouseArea { anchors.fill: parent }
            Flickable {
                id: settingsFlick
                anchors.fill: parent
                anchors.margins: 24
                clip: true
                contentWidth: width
                contentHeight: settings.implicitHeight
                interactive: contentHeight > height
                boundsBehavior: Flickable.StopAtBounds
                QQC.ScrollBar.vertical: QQC.ScrollBar { }
            ColumnLayout {
                id: settings
                width: settingsFlick.width - (settingsFlick.interactive ? 14 : 0)
                spacing: 10
                RowLayout {
                    Layout.fillWidth: true
                    Text {
                        textFormat: Text.PlainText
                        Layout.fillWidth: true
                        text: win.t("Definições", "Settings")
                        color: win.ink
                        font.family: "Inter Display"
                        font.weight: Font.Light
                        font.pixelSize: 28
                    }
                    Pill {
                        compact: true
                        label: win.t("Fechar", "Close")
                        onActivated: win.settingsOpen = false
                    }
                }
                Text {
                    textFormat: Text.PlainText
                    Layout.topMargin: 6
                    text: win.t("Onde corre a IA", "Where the AI runs")
                    color: win.ink
                    font.family: "Inter"
                    font.weight: Font.DemiBold
                    font.pixelSize: 14
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Repeater {
                        model: [
                            { source: "local", pt: "Neste computador", en: "On this computer",
                              ptAbout: "Privado e sem internet. Respostas mais simples.",
                              enAbout: "Private and offline. Simpler answers." },
                            { source: "nvidia", pt: "Na NVIDIA", en: "At NVIDIA",
                              ptAbout: "Respostas melhores. Precisa de internet e de uma chave gratuita.",
                              enAbout: "Better answers. Needs internet and a free key." }
                        ]
                        delegate: Rectangle {
                            id: place
                            required property var modelData
                            readonly property bool chosen: backend.source === modelData.source
                            readonly property bool usable: modelData.source !== "local" || backend.localProblem === ""
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            Layout.fillHeight: true
                            implicitHeight: placeText.implicitHeight + 20
                            radius: 14
                            opacity: usable ? 1 : 0.55
                            color: chosen ? Qt.rgba(win.accent.r, win.accent.g, win.accent.b, 0.16)
                                 : placeArea.containsMouse && usable ? win.line : win.tile
                            border.color: chosen ? win.accent : win.line
                            ColumnLayout {
                                id: placeText
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.top: parent.top
                                anchors.leftMargin: 14
                                anchors.rightMargin: 14
                                anchors.topMargin: 10
                                spacing: 2
                                Text { textFormat: Text.PlainText; text: win.t(place.modelData.pt, place.modelData.en); color: win.ink; font.family: "Inter"; font.weight: Font.DemiBold; font.pixelSize: 15 }
                                Text { textFormat: Text.PlainText; Layout.fillWidth: true; wrapMode: Text.WordWrap; text: win.t(place.modelData.ptAbout, place.modelData.enAbout); color: win.inkDim; font.family: "Inter"; font.pixelSize: 13 }
                            }
                            MouseArea {
                                id: placeArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: place.usable ? Qt.PointingHandCursor : Qt.ArrowCursor
                                onClicked: if (place.usable) win.useSource(place.modelData.source)
                            }
                        }
                    }
                }
                Text {
                    textFormat: Text.PlainText
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: backend.localProblem !== "" ? win.localProblemText()
                        : win.local ? win.t("Modelo " + backend.localModel.name + " (" + backend.localModel.by + ", licença " + backend.localModel.licence + "). Nada do que escreve sai deste computador. O modelo ocupa memória enquanto é usado e liberta-a dez minutos depois da última pergunta. Mudar de sítio começa uma conversa nova.",
                                            "Model " + backend.localModel.name + ", by " + backend.localModel.by + " (" + backend.localModel.licence + " licence). Nothing you write leaves this computer. The model takes up memory while in use and frees it ten minutes after the last question. Changing where the AI runs starts a new conversation.")
                        : win.t("As perguntas e as respostas passam pela NVIDIA, nos EUA, que as regista. Mudar de sítio começa uma conversa nova.",
                                "Questions and answers go through NVIDIA, in the USA, which records them. Changing where the AI runs starts a new conversation.")
                    color: backend.localProblem !== "" ? win.warning : win.inkDim
                    font.family: "Inter"
                    font.pixelSize: 13
                }
                Text {
                    visible: win.nvidiaSettings
                    textFormat: Text.PlainText
                    Layout.topMargin: 6
                    text: win.t("Modelo", "Model")
                    color: win.ink
                    font.family: "Inter"
                    font.weight: Font.DemiBold
                    font.pixelSize: 14
                }
                Repeater {
                    model: backend.models
                    delegate: Rectangle {
                        id: choice
                        required property var modelData
                        readonly property bool chosen: backend.model === modelData.id
                        visible: win.nvidiaSettings
                        Layout.fillWidth: true
                        implicitHeight: 58
                        radius: 14
                        color: chosen ? Qt.rgba(win.accent.r, win.accent.g, win.accent.b, 0.16)
                             : choiceArea.containsMouse ? win.line : win.tile
                        border.color: chosen ? win.accent : win.line
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 16
                            anchors.rightMargin: 16
                            anchors.topMargin: 9
                            anchors.bottomMargin: 9
                            spacing: 2
                            Text { textFormat: Text.PlainText; text: choice.modelData.name; color: win.ink; font.family: "Inter"; font.weight: Font.DemiBold; font.pixelSize: 15 }
                            Text { textFormat: Text.PlainText; Layout.fillWidth: true; elide: Text.ElideRight; text: win.t(choice.modelData.pt, choice.modelData.en); color: win.inkDim; font.family: "Inter"; font.pixelSize: 13 }
                        }
                        MouseArea {
                            id: choiceArea
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: win.modelProblem = !backend.setModel(choice.modelData.id)
                        }
                    }
                }
                // NVIDIA retires models and adds new ones: any of them can be named here. The
                // field is marked like a chosen model while the one in use is the one it names.
                Rectangle {
                    visible: win.nvidiaSettings
                    Layout.fillWidth: true
                    implicitHeight: 40
                    radius: 20
                    color: win.otherModel !== "" ? Qt.rgba(win.accent.r, win.accent.g, win.accent.b, 0.16) : pal.base
                    border.width: otherField.activeFocus ? 2 : 1
                    border.color: otherField.activeFocus || win.otherModel !== "" ? win.accent : win.line
                    TextInput {
                        id: otherField
                        anchors.fill: parent
                        anchors.leftMargin: 16
                        anchors.rightMargin: 16
                        verticalAlignment: TextInput.AlignVCenter
                        clip: true
                        selectByMouse: true
                        text: win.otherModel
                        color: pal.text
                        selectionColor: win.accent
                        selectedTextColor: win.accentText
                        font.family: "Inter"
                        font.pixelSize: 14
                        onTextEdited: win.modelProblem = false
                        onAccepted: win.modelProblem = text.trim() !== "" && !backend.setModel(text)
                    }
                    Text {
                        textFormat: Text.PlainText
                        anchors.fill: otherField
                        verticalAlignment: Text.AlignVCenter
                        visible: otherField.text.length === 0
                        elide: Text.ElideRight
                        text: win.t("Outro modelo: escreva o nome e prima Enter", "Another model: type its name and press Enter")
                        color: win.inkDim
                        font: otherField.font
                    }
                }
                Text {
                    visible: win.nvidiaSettings
                    textFormat: Text.PlainText
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: win.modelProblem
                          ? win.t("A NVIDIA não tem um modelo com esse nome. Copie o nome que a página do modelo mostra em build.nvidia.com, por exemplo: fornecedor/modelo.",
                                  "NVIDIA has no model by that name. Copy the name shown on the model's page at build.nvidia.com, for example: vendor/model.")
                          : win.t("Mudar de modelo começa uma conversa nova. O acesso gratuito tem um limite de pedidos por minuto.",
                                  "Changing the model starts a new conversation. Free access has a limit on requests per minute.")
                    color: win.modelProblem ? win.warning : win.inkDim
                    font.family: "Inter"
                    font.pixelSize: 13
                }
                Text {
                    visible: win.nvidiaSettings
                    textFormat: Text.PlainText
                    Layout.topMargin: 10
                    text: win.t("Chave da API", "API key")
                    color: win.ink
                    font.family: "Inter"
                    font.weight: Font.DemiBold
                    font.pixelSize: 14
                }
                RowLayout {
                    visible: win.nvidiaSettings
                    Layout.fillWidth: true
                    spacing: 12
                    Text {
                        textFormat: Text.PlainText
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        text: win.t("Guardada só neste computador. Para a trocar, esqueça-a e indique outra; a conversa em curso é apagada.",
                                    "Stored on this computer only. To change it, forget it and enter another; the current conversation is cleared.")
                        color: win.inkDim
                        font.family: "Inter"
                        font.pixelSize: 13
                    }
                    Pill {
                        secondary: true
                        compact: true
                        label: win.t("Esquecer a chave", "Forget the key")
                        onActivated: {
                            backend.forgetKey()
                            win.settingsOpen = false
                        }
                    }
                }
            }
            }
        }
    }

    Shortcut {
        sequence: "Escape"
        enabled: win.settingsOpen
        onActivated: win.settingsOpen = false
    }
    Shortcut {
        sequence: StandardKey.New
        enabled: win.ready
        onActivated: backend.newConversation()
    }

    // ---- Building block ----
    component Pill: Rectangle {
        id: pill
        property string label
        property bool secondary: false
        property bool compact: false
        signal activated()
        implicitWidth: pillLabel.implicitWidth + (compact ? 30 : 44)
        implicitHeight: compact ? 34 : 44
        radius: height / 2
        opacity: enabled ? 1 : 0.55
        color: secondary ? (pillArea.containsMouse ? win.tile : "transparent")
                         : (pillArea.containsMouse ? Qt.lighter(win.accent, 1.08) : win.accent)
        border.width: secondary ? 1 : 0
        border.color: win.line
        scale: pillArea.pressed ? 0.97 : 1
        Behavior on scale { NumberAnimation { duration: 90 } }
        Text {
            textFormat: Text.PlainText
            id: pillLabel
            anchors.centerIn: parent
            text: pill.label
            color: pill.secondary ? win.ink : win.accentText
            font.family: "Inter"
            font.weight: Font.DemiBold
            font.pixelSize: pill.compact ? 13 : 15
        }
        MouseArea {
            id: pillArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: pill.activated()
        }
    }
}
