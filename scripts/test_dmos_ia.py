#!/usr/bin/env python3
"""Exercises the DMOS IA backend against scripts/fake_nvidia.py, without a window.

Run it where PySide6 is installed (a DMOS session):

    python3 scripts/test_dmos_ia.py [path/to/dmos_ia.py]

It uses a temporary configuration directory, so a real key on the machine is never touched,
and the same stand-in in place of the model that runs on the computer, so no model is needed.
"""
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import date, timedelta
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ left next to the app: the build would ship it
HERE = Path(__file__).resolve().parent
APP =Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/usr/lib/dmos-ia/dmos_ia.py")
# What the test itself asks the stand-in goes straight to it, whatever proxy is named below.
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
NOTIFIERS = ("hasKeyChanged", "checkingKeyChanged", "modelChanged", "modelsChanged", "busyChanged", "heavyChanged",
             "sourceChanged")
SIGNALS = ("keyRejected", "conversationCleared", "answerStarted", "answerText", "answerStatus", "answerFinished",
           "answerFailed") + NOTIFIERS

failures = 0
log = []
server = None


def check(what, ok, detail=""):
    global failures
    failures += not ok
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what, "  -> %s" % (detail,) if detail and not ok else ""))


def spin(until, timeout=45):
    deadline = time.monotonic() + timeout
    while not until() and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    return until()


def seen(name):
    return [args for event, args in log if event == name]


def fetch(path):
    with DIRECT.open(SERVER + path, timeout=10) as response:
        return json.load(response)


def requests():
    return fetch("/_requests")


def ask(question, timeout=60):
    del log[:]
    backend.ask(question)
    spin(lambda: seen("answerFinished") or seen("answerFailed"), timeout)
    # Each report carries the whole answer so far, as rich text.
    return seen("answerText")[-1][0] if seen("answerText") else ""


def fails_with(question, code):
    before = len(backend._messages)
    ask(question)
    got = [args[0] for args in seen("answerFailed")]
    check("%-12s is reported as %r and leaves the conversation as it was" % (question.split()[-1], code),
          got == [code] and len(backend._messages) == before and not backend.busy, (got, seen("answerFinished")))


def save_key(key):
    del log[:]
    backend.saveKey(key)
    spin(lambda: not backend.checkingKey and (seen("keyRejected") or backend.hasKey), 20)


def last_turn():
    return backend._messages[-1] if backend._messages else {}


def stored(name="model"):
    try:
        return json.loads(dmos_ia.SETTINGS_FILE.read_text()).get(name)
    except (OSError, ValueError, AttributeError):
        return None


def stored_model():
    return stored()


def stand_in(folder, program=None, **about):
    """A folder like the one the model on the computer comes in, with a stand-in for it."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "modelo.gguf").write_bytes(b"GGUF")
    script = folder / "programa"
    script.write_text(program or '#!/bin/sh\nexec %s -I %s "$@"\n' % (sys.executable, HERE / "fake_nvidia.py"))
    script.chmod(0o755)
    (folder / "model.json").write_text(json.dumps(dict(
        {"file": "modelo.gguf", "name": "Modelo de ensaio", "by": "Ninguém", "licence": "Apache-2.0", "context": 4096,
         "ram": 1, "program": str(script), "arguments": ["--reasoning", "off"], "request": {"temperature": 0.7}}, **about)))
    return folder


def alive(pid):
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


try:
    # The stand-in lists the models it answers for, one it lists but has retired, two that
    # are unwell, and one the app does not know. Port 0: whichever is free.
    server = subprocess.Popen([sys.executable, str(HERE / "fake_nvidia.py"), "--models",
                               "ensaio/primeiro,ensaio/retirado,ensaio/terceiro,outro/extra,outro/sem-limite,"
                               "outro/avariado,outro/calado", "0"],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    started = server.stdout.readline().split()  # it prints its address once it listens
    if server.poll() is not None or len(started) != 2 or not started[1].startswith("http://127.0.0.1:"):
        sys.exit("the stand-in server did not start: %r" % (started,))
    SERVER = started[1]

    config = tempfile.mkdtemp(prefix="dmos-ia-test-")
    runtime = tempfile.mkdtemp(prefix="dmos-ia-test-run-")
    models = Path(tempfile.mkdtemp(prefix="dmos-ia-test-model-"))
    # A proxy that does not exist: the app must not hand it what it sends to the stand-in.
    os.environ.update(XDG_CONFIG_HOME=config, XDG_RUNTIME_DIR=runtime, QT_QPA_PLATFORM="offscreen", DMOS_IA_BASE_URL=SERVER,
                      DMOS_IA_LOCAL=str(stand_in(models / "bom", context=2048)),
                      http_proxy="http://127.0.0.1:9", HTTP_PROXY="http://127.0.0.1:9")
    for name in ("no_proxy", "NO_PROXY"):
        os.environ.pop(name, None)

    spec = importlib.util.spec_from_file_location("dmos_ia", APP)
    dmos_ia = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dmos_ia)
    if (APP.parent / "llama-run").exists():
        dmos_ia.RUN = str(APP.parent / "llama-run")
    # Until the part about the model on this computer, the answers come from NVIDIA's stand-in.
    dmos_ia.CONFIG.mkdir(mode=0o700, parents=True, exist_ok=True)
    dmos_ia.SETTINGS_FILE.write_text('{"source": "nvidia"}')
    shipped = list(dmos_ia.MODELS)
    dmos_ia.MODELS = [("ensaio/primeiro", "Primeiro", "nota", "note", {}), ("ensaio/retirado", "Retirado", "nota", "note", {}),
                      ("ensaio/terceiro", "Terceiro", "nota", "note", {"reasoning_effort": "low"}),
                      ("ensaio/ausente", "Ausente", "nota", "note", {})]

    app = dmos_ia.QApplication(sys.argv[:1])
    backend = dmos_ia.Backend()
    for name in SIGNALS:
        getattr(backend, name).connect(lambda *args, name=name: log.append((name, args)))
    backend.warmUp()  # what the window does as it opens
    spin(lambda: False, timeout=0.5)
    check("NVIDIA is used when the settings say so, although this computer could answer",
          backend.source == "nvidia" and backend.localProblem == "" and not backend._local.running())

    # ---- What the app is made of, and whom it talks to ----
    check("the models it ships are well formed", shipped and len({entry[0] for entry in shipped}) == len(shipped) and all(
        len(entry) == 5 and dmos_ia.MODEL_ID.fullmatch(entry[0]) and all(entry[1:4]) and isinstance(entry[4], dict)
        for entry in shipped), shipped)
    check("no SDK is loaded: the standard library does the talking",
          not [name for name in sys.modules if name.split(".")[0] in ("anthropic", "openai", "httpx", "httpx2", "requests")])
    check("only a stand-in on this machine can replace the API", dmos_ia.API_URL == SERVER
          and all(dmos_ia.api_url() == dmos_ia.NVIDIA == "https://integrate.api.nvidia.com/v1"
                  for os.environ["DMOS_IA_BASE_URL"] in
                  ("https://example.org", "http://192.168.1.10:8000", "http://127.0.0.1.example.org", "nonsense", "",
                   "http://evil.example@127.0.0.1:8377", "http://evil.example@localhost", "https://127.0.0.1:8377")))
    os.environ["DMOS_IA_BASE_URL"] = SERVER
    check("the stand-in is reached directly, never through a proxy named in the environment",
          not [handler for handler in dmos_ia.OPENER.handlers if isinstance(handler, urllib.request.ProxyHandler)],
          dmos_ia.OPENER.handlers)
    check("the window is told when it talks to a stand-in", backend.testServer == SERVER)

    # ---- Text that comes back is not trusted ----
    html = dmos_ia.render('Antes ![rasto](http://example.org/a.png?d=1) meio <img src="http://example.org/b.png"> '
                          'fim\n\n![ref][r]\n\n[r]: http://example.org/c.png\n\n**negrito** e [ligação](https://example.org/)')
    check("no picture survives rendering, however it is written", "<img" not in html.lower() and "example.org/a.png" not in html
          and "example.org/c.png" not in html, html[-600:])
    check("the description of a picture stays, and so do ordinary links and bold", "rasto" in html
          and 'href="https://example.org/"' in html and re.search(r"font-weight:\s*[6-9]00", html), html[-600:])

    steps = ("* Atualize a lista:\n    ```bash\n    sudo apt update\n    ```\n* Instale o pacote (troque `nome` pelo nome real):\n"
             "    ```bash\n    sudo apt install nome\n    ```\n\nDepois, reinicie.")
    html = dmos_ia.render(steps)
    boxes = [re.sub(r"<[^>]+>", "", part) for part in re.findall(r"<pre\b[^>]*background-color[^>]*>.*?</pre>", html, re.S)]
    check("a command written inside a list is shown as a command, and the step after it as a step",
          any("sudo apt update" in box for box in boxes) and any("sudo apt install nome" in box for box in boxes)
          and not any("Instale o pacote" in box or "Depois" in box for box in boxes), boxes)
    check("text with no such command, or with one that is still being written, is left as it was",
          dmos_ia.unnest("Um\n\n```sh\n  ls\n```\nDois") == "Um\n\n```sh\n  ls\n```\nDois"
          and dmos_ia.unnest("- Corra:\n  ```\n  ls -la") == "- Corra:\n\n```\nls -la"
          and dmos_ia.unnest("````\n```\nls\n```\n````\nfim") == "````\n```\nls\n```\n````\nfim")

    # ---- What a reasoning model thinks is not part of its answer ----
    def through(pieces):
        thoughts = dmos_ia.Thoughts()
        return "".join(thoughts.answer(piece) for piece in pieces) + thoughts.rest()

    check("reasoning between tags is dropped, however the stream splits it",
          through("<think>a pensar</think>A resposta.") == "A resposta." and through(["<th", "ink>x</thi", "nk>A ", "resposta."]) == "A resposta."
          and through("<think>um</think>\n<think>dois</think>Resposta") == "\nResposta")
    check("text that only looks like the start of a tag is kept", through("a < b e <thin") == "a < b e <thin"
          and through(["2 <", " 3"]) == "2 < 3")
    check("reasoning that never ends leaves no answer", through("<think>sem fim") == "")
    about_tags = "Para as tirar use `sed 's/<think>.*//'` e reinicie o serviço."
    check("an answer that mentions the tag itself is not cut there",
          through(about_tags) == about_tags and through(["Use <th", "ink> assim ", "e </think> assim."]) == "Use <think> assim e </think> assim.")

    # ---- What may be sent as a key ----
    check("a key pasted with something around it is taken out of it",
          dmos_ia.clean_key(' export NVIDIA_API_KEY="nvapi-abc123" ') == "nvapi-abc123" and dmos_ia.clean_key("Bearer nvapi-x\n") == "nvapi-x"
          and dmos_ia.clean_key("nvapi-AAAA\nBBBB\n") == "nvapi-AAAABBBB")
    check("the key of another service is not one, nor is text that could not be sent",
          dmos_ia.clean_key("sk-ant-api03-abc") == "" and dmos_ia.clean_key("chavé") == "" and dmos_ia.clean_key("nvapi-a\x00b") == "")

    # ---- API key ----
    save_key("")
    check("an empty key is refused without asking anyone", seen("keyRejected") == [("empty",)] and not requests())
    save_key("chavé")
    check("a key that could not be sent is refused", seen("keyRejected") == [("invalid",)] and not requests())
    save_key("sk-ant-api03-chave-de-outro-servico")
    check("the key of another service is refused and sent nowhere",
          seen("keyRejected") == [("foreign",)] and not requests() and not fetch("/_catalogue"), (seen("keyRejected"), fetch("/_catalogue")))
    save_key("nvapi-chave-invalida")
    check("a wrong key is rejected", seen("keyRejected") == [("invalid",)], seen("keyRejected"))
    check("and is not stored", not dmos_ia.KEY_FILE.exists())
    save_key("nvapi-chave-proibida")
    check("a key that NVIDIA knows but gives no access to is told apart, and not stored",
          seen("keyRejected") == [("forbidden",)] and not dmos_ia.KEY_FILE.exists(), seen("keyRejected"))
    save_key("nvapi-chave-servico")
    check("a server error says nothing about the key, which is not stored",
          seen("keyRejected") == [("service",)] and not dmos_ia.KEY_FILE.exists() and not backend.checkingKey, seen("keyRejected"))
    save_key("nvapi-chave-desvio")
    check("a redirect is not followed: the key goes to the API and nowhere else",
          seen("keyRejected") == [("service",)] and not fetch("/_hits"), (seen("keyRejected"), fetch("/_hits")))
    count = len(requests())
    save_key("  nvapi-teste\n")
    check("a good key is accepted, although the environment names a proxy that does not exist", backend.hasKey, seen("keyRejected"))
    check("the window is told: the key is there, the check began and ended, the models changed",
          len(seen("hasKeyChanged")) == 1 and len(seen("checkingKeyChanged")) == 2 and len(seen("modelsChanged")) == 1,
          [event for event, args in log])
    asked = requests()[count:]
    probe = asked[-1]["body"] if asked else {}
    check("the key is checked with an answer one token long, from a model that exists",
          probe.get("max_tokens") == 1 and not probe.get("stream") and probe.get("model") == "ensaio/primeiro"
          and len(asked) == 1, asked)
    check("the key that is checked is the one that was pasted",
          asked and asked[-1]["headers"].get("authorization") == "Bearer nvapi-teste"
          and fetch("/_catalogue")[-1] == "Bearer nvapi-teste", (asked, fetch("/_catalogue")))
    check("a model that NVIDIA no longer lists is not offered",
          [model["id"] for model in backend.models] == ["ensaio/primeiro", "ensaio/retirado", "ensaio/terceiro"]
          and backend.models[0] == {"id": "ensaio/primeiro", "name": "Primeiro", "pt": "nota", "en": "note"}, backend.models)
    mode = stat.S_IMODE(dmos_ia.KEY_FILE.stat().st_mode) if dmos_ia.KEY_FILE.exists() else None
    check("the key file is private (0600), in a folder that is private too (0700)",
          mode == 0o600 and stat.S_IMODE(dmos_ia.CONFIG.stat().st_mode) == 0o700, oct(mode or 0))
    check("the key is stored without the pasted spaces", dmos_ia.KEY_FILE.read_text().strip() == "nvapi-teste")
    os.chmod(dmos_ia.KEY_FILE, 0o644)
    dmos_ia.store_key("nvapi-teste")
    check("a key file left readable by others is closed again", stat.S_IMODE(dmos_ia.KEY_FILE.stat().st_mode) == 0o600)
    decoy = Path(config) / "outro-ficheiro"
    decoy.write_text("intacto")
    dmos_ia.KEY_FILE.unlink()
    dmos_ia.KEY_FILE.symlink_to(decoy)
    try:
        dmos_ia.store_key("nvapi-teste")
        refused = False
    except OSError:
        refused = True
    check("the key is never written through a link", refused and decoy.read_text() == "intacto")
    dmos_ia.KEY_FILE.unlink()
    dmos_ia.store_key("nvapi-teste")
    dmos_ia.KEY_FILE.write_bytes(b"\xff\xfe not text")
    check("a key file that is not text does not stop the app from starting", dmos_ia.load_key() == "")
    dmos_ia.KEY_FILE.write_text("sk-ant-api03-deixada-pela-versao-1.2\n")
    check("a key left there by DMOS IA 1.2, which was Anthropic's, is not taken for NVIDIA's", dmos_ia.load_key() == "")
    dmos_ia.KEY_FILE.write_text("nvapi-AAAA\nBBBB\n")
    check("a key file broken over two lines cannot put a line break in what is sent", dmos_ia.load_key() == "nvapi-AAAABBBB")
    dmos_ia.store_key("nvapi-teste")

    # ---- What else a key check can meet (on a window of its own, so the first keeps its key) ----
    other = dmos_ia.Backend()
    verdicts = []
    other.keyRejected.connect(verdicts.append)

    def check_key(key):
        other._key = ""
        other.saveKey(key)
        spin(lambda: not other.checkingKey, 20)
        return other._key == key

    kept = [ending for ending in ("limite", "saldo", "esquema", "pendente", "catalogo401", "catalogohtml")
            if check_key("nvapi-chave-" + ending)]
    check("a key that NVIDIA recognises is kept when what fails is the pace, the credit, the request or the list of models",
          len(kept) == 6 and not verdicts, (kept, verdicts))
    other._model = "outro/avariado"
    check("a model that is unwell does not stop a key from being checked: the next one is asked",
          check_key("nvapi-teste") and other.model == "ensaio/primeiro", (other.model, verdicts))
    other._model, dmos_ia.KEY_PATIENCE = "outro/calado", 1
    check("nor does a model that says nothing", check_key("nvapi-teste") and other.model == "ensaio/primeiro", (other.model, verdicts))
    dmos_ia.KEY_PATIENCE = 60
    count = len(requests())
    other.saveKey("nvapi-teste")
    other.saveKey("nvapi-teste")
    spin(lambda: not other.checkingKey, 20)
    check("a key is not checked twice at the same time", len(requests()) - count == 1, len(requests()) - count)
    dmos_ia.store_key("nvapi-teste")

    # ---- An answer ----
    text = ask("o que e o dmos")
    check("an answer arrives", "resposta de teste" in text and seen("answerFinished") == [("",)],
          (text[:80], seen("answerFinished"), seen("answerFailed")))
    check("thinking, then writing, is reported", [args[0] for args in seen("answerStatus")] == ["thinking", "writing"],
          seen("answerStatus"))
    check("the window is told when the answer begins and when it is over", len(seen("busyChanged")) == 2 and not backend.busy)
    check("Markdown is laid out: bold, list, heading, code, link",
          re.search(r"font-weight:\s*[6-9]00", text) and "<li" in text and "<h2" in text and "sudo apt install vlc" in text
          and 'href="https://flathub.org/pt"' in text, text)
    check("the answer is drawn as it arrives, not only at the end", len(seen("answerText")) >= 3, len(seen("answerText")))

    sent = requests()[-1]
    body = sent["body"]
    check("request: the chosen model, streamed, with a limit on its length and nothing else",
          body["model"] == "ensaio/primeiro" and body.get("stream") is True and body.get("max_tokens") == dmos_ia.MAX_TOKENS
          and sorted(body) == ["max_tokens", "messages", "model", "stream"], sorted(body))
    check("request: instructions with today's date, then the question",
          [m["role"] for m in body["messages"]] == ["system", "user"] and date.today().isoformat() in body["messages"][0]["content"]
          and "pt-PT" in body["messages"][0]["content"] and body["messages"][1]["content"] == "o que e o dmos", body["messages"])
    check("request: asks for a stream, says which program it is, and carries the stored key",
          sent["headers"].get("accept") == "text/event-stream" and sent["headers"].get("user-agent") == "dmos-ia"
          and sent["headers"].get("authorization") == "Bearer nvapi-teste", sent["headers"])

    # Text arriving in a burst, as from a fast model: fifty pieces, one layout.
    del log[:]
    for piece in range(50):
        backend._on_report(backend._run, "text", "palavra ")
    at_once = len(seen("answerText"))
    spin(lambda: seen("answerText"), 2)
    spin(lambda: False, timeout=0.3)
    check("text that arrives in a burst is laid out once, not once per piece",
          at_once == 0 and len(seen("answerText")) == 1, (at_once, len(seen("answerText"))))

    # ---- A follow-up carries the conversation ----
    class Tomorrow:
        @staticmethod
        def today():
            return date.today() + timedelta(days=1)

    dmos_ia.date = Tomorrow  # midnight passes between the two questions
    ask("e mais?")
    dmos_ia.date = date
    messages = requests()[-1]["body"]["messages"]
    check("the follow-up sends the earlier question and its answer, as the model wrote it",
          [m["role"] for m in messages] == ["system", "user", "assistant", "user"]
          and "**resposta de teste**" in messages[2]["content"] and messages[3]["content"] == "e mais?", messages[1:])
    check("the instructions do not change within a conversation, even past midnight",
          messages[0] == requests()[-2]["body"]["messages"][0])

    # ---- Things that go wrong ----
    fails_with("ha sobrecarga", "overloaded")
    fails_with("ha limite", "rate")
    fails_with("sem saldo", "credit")
    fails_with("pedido proibido", "permission")
    fails_with("pedido invalido", "request")
    fails_with("conversa comprida", "full")
    fails_with("modelo degradado", "overloaded")  # a model that is unwell, announced with a 400
    fails_with("pedido pendente", "overloaded")   # queued instead of answered
    fails_with("uma interrupcao", "overloaded")   # an error inside an answer that had started
    fails_with("um problema", "overloaded")       # the same, in the shape NVIDIA gives its failures
    fails_with("uma queda", "network")            # the connection drops mid-answer
    count = len(requests())
    fails_with("uma repetida", "request")         # a 400 inside an answer that had started
    check("an answer that failed after it began is not asked for again, to be written twice",
          len(requests()) - count == 1, len(requests()) - count)
    backend._key = "nvapi-chave-invalida"
    fails_with("chave revogada", "auth")          # the key stopped being good after it was stored
    backend._key = "nvapi-teste"
    dmos_ia.PATIENCE = 1
    fails_with("pedido mudo", "network")          # no answer at all within the time allowed
    dmos_ia.PATIENCE = 180

    # ---- A model that is gone ----
    backend._model = "ensaio/retirado"
    dmos_ia.SETTINGS_FILE.unlink(missing_ok=True)
    count = len(requests())
    text = ask("pergunta ao que saiu")
    tried = [request["body"]["model"] for request in requests()[count:]]
    check("a chosen model that is gone gives way to the next one, which answers",
          "resposta de teste" in text and tried == ["ensaio/retirado", "ensaio/primeiro"]
          and backend.model == "ensaio/primeiro" and len(seen("modelChanged")) == 1,
          (tried, backend.model, seen("answerFailed")))
    check("and the model that answered is the one remembered", stored_model() == "ensaio/primeiro", stored_model())
    offered, backend._offered, backend._model = backend._offered, [], "ensaio/retirado"
    fails_with("modelo retirado", "model")        # with no other model to turn to
    backend._offered, backend._model = offered, "outro/retirado-lento"
    count = len(requests())
    del log[:]
    backend.ask("pergunta a parar")
    spin(lambda: len(requests()) > count, 5)
    backend.stop()
    spin(lambda: False, timeout=3.5)
    check("stop also ends the search for a model that answers",
          len(requests()) - count == 1 and seen("answerFinished") == [("stopped",)] and not seen("answerFailed"),
          ([request["body"]["model"] for request in requests()[count:]], seen("answerFinished"), seen("answerFailed")))
    backend._model = "ensaio/primeiro"

    # ---- Answers that end in other ways ----
    before = len(backend._messages)
    ask("uma recusa")
    check("a refusal is reported and its question leaves the conversation",
          seen("answerFinished") == [("refused",)] and len(backend._messages) == before, seen("answerFinished"))
    ask("resposta vazio")
    check("an answer without text is reported as empty and nothing is kept of it",
          seen("answerFinished") == [("empty",)] and len(backend._messages) == before, seen("answerFinished"))
    ask("tudo gasto")
    check("thinking that uses up the whole length is told apart, and nothing is kept of it",
          seen("answerFinished") == [("spent",)] and len(backend._messages) == before, seen("answerFinished"))
    ask("so brancos")
    check("blank lines after the thinking are not taken for an answer",
          seen("answerFinished") == [("spent",)] and len(backend._messages) == before, (seen("answerFinished"), last_turn()))
    ask("um corte")
    check("an answer cut by the length limit is reported and kept",
          seen("answerFinished") == [("cut",)] and last_turn().get("role") == "assistant"
          and last_turn()["content"].startswith("A resposta começa"), (seen("answerFinished"), last_turn()))
    text = ask("com raciocinio")
    check("a model's reasoning is neither shown nor kept",
          "A resposta é Y." in text and "nunca deve aparecer" not in text and "Vou responder" not in text
          and last_turn().get("content") == "A resposta é Y.", (text[-300:], last_turn()))
    ask("sinal menor")
    check("text held back in case it began a tag is not lost at the end of the answer",
          seen("answerFinished") == [("",)] and last_turn().get("content") == "Uma conta: a < b <", last_turn())
    text = ask("resposta inteira")
    check("an answer that comes all at once, not as a stream, is shown all the same",
          "Resposta inteira" in text and seen("answerFinished") == [("",)] and last_turn().get("content", "").startswith("Resposta inteira"),
          (text[-200:], seen("answerFinished"), seen("answerFailed")))
    text = ask("uma imagem")
    check("a picture named in an answer is not shown", "<img" not in text.lower() and "rasto" in text
          and "via=markdown" not in text and "via=reference" not in text and seen("answerFinished") == [("",)], text[-600:])

    # ---- Stopping ----
    del log[:]
    before = len(backend._messages)
    backend.ask("uma demora")
    spin(lambda: seen("answerStatus"))
    backend.stop()
    check("stop works while the model has said nothing yet, and the question leaves the conversation",
          seen("answerFinished") == [("stopped",)] and not backend.busy and len(backend._messages) == before, seen("answerFinished"))
    del log[:]
    backend.ask("resposta longa")
    spin(lambda: len(seen("answerText")) > 3)
    backend.stop()
    check("stop ends the answer at once", seen("answerFinished") == [("stopped",)] and not backend.busy)
    shown = len(seen("answerText"))
    spin(lambda: False, timeout=1.5)
    check("nothing more arrives after stop", len(seen("answerText")) == shown and seen("answerFinished") == [("stopped",)])
    check("what was shown stays in the conversation", last_turn().get("role") == "assistant" and "Parte 1." in last_turn()["content"])
    check("the app hangs up on an answer it no longer wants, before or after its first word",
          spin(lambda: {"uma demora", "resposta longa"} <= set(fetch("/_aborted")), 10), fetch("/_aborted"))
    text = ask("continua")
    check("the conversation goes on after a stop", "resposta de teste" in text, seen("answerFailed"))
    roles = [m["role"] for m in requests()[-1]["body"]["messages"]]
    check("questions and answers still alternate in what is sent",
          roles[0] == "system" and all(role == ("user", "assistant")[index % 2] for index, role in enumerate(roles[1:])), roles)
    count, before = len(requests()), len(backend._messages)
    del log[:]
    backend.ask("primeira de duas")
    backend.ask("segunda de duas")
    spin(lambda: seen("answerFinished") or seen("answerFailed"))
    check("a question asked while an answer is under way is not sent",
          len(requests()) - count == 1 and len(backend._messages) == before + 2 and len(seen("answerStarted")) == 1,
          (len(requests()) - count, len(backend._messages) - before))

    # ---- A long conversation ----
    check("a short conversation is not flagged", not backend.heavy)
    dmos_ia.HEAVY_CONVERSATION = 200
    ask("mais uma")
    check("a very long conversation is flagged, and the window is told", backend.heavy and len(seen("heavyChanged")) == 1)
    dmos_ia.HEAVY_CONVERSATION = 120_000

    # ---- A new conversation while an answer is under way ----
    del log[:]
    backend.ask("resposta longa")
    spin(lambda: len(seen("answerText")) > 2)
    backend.newConversation()
    shown = len(seen("answerText"))
    spin(lambda: False, timeout=1.5)
    check("a new conversation drops the answer under way, and nothing of it arrives later",
          not seen("answerFinished") and not seen("answerFailed") and len(seen("answerText")) == shown and not backend.busy
          and not backend._messages and not backend.heavy and len(seen("conversationCleared")) == 1,
          (seen("answerFinished"), seen("answerFailed"), len(seen("answerText")) - shown))

    # ---- Another model ----
    ask("antes de mudar")
    del log[:]
    check("another of the app's models can be chosen, and the window is told",
          backend.setModel("ensaio/terceiro") and backend.modelName == "Terceiro" and len(seen("modelChanged")) == 1)
    check("changing the model starts a new conversation", seen("conversationCleared") and not backend._messages and not backend.heavy)
    ask("pergunta ao terceiro")
    body = requests()[-1]["body"]
    check("the next question goes to that model, alone, with what the app sets for it",
          body["model"] == "ensaio/terceiro" and len(body["messages"]) == 2 and body.get("reasoning_effort") == "low"
          and body.get("max_tokens") == dmos_ia.MAX_TOKENS, body)
    check("the chosen model is remembered", dmos_ia.load_model() == "ensaio/terceiro")
    check("a model the app does not know can be named by hand", backend.setModel(" outro/extra ") and backend.model == "outro/extra"
          and backend.modelName == "extra" and dmos_ia.load_model() == "outro/extra")
    check("a name NVIDIA does not have is refused, and so is one that is no name at all",
          not backend.setModel("nao/existe") and not backend.setModel("ensaio/ausente") and not backend.setModel("sem barra")
          and not backend.setModel("") and backend.model == "outro/extra")
    dmos_ia.MODELS.append(("outro/sem-limite", "Sem limite", "nota", "note", {"reasoning_effort": "low"}))
    backend.setModel("outro/sem-limite")
    count = len(requests())
    text = ask("pergunta curta")
    shapes = [(request["body"].get("reasoning_effort"), request["body"].get("max_tokens")) for request in requests()[count:]]
    check("a model that rejects a field is asked again with a plainer request, until it answers",
          "resposta de teste" in text and shapes == [("low", dmos_ia.MAX_TOKENS), (None, dmos_ia.MAX_TOKENS), (None, None)],
          (shapes, seen("answerFailed")))
    dmos_ia.MODELS.pop()

    # ---- A model that was retired since it was chosen ----
    dmos_ia.store_settings("ensaio/ausente", "nvidia")
    later = dmos_ia.Backend()
    check("on the next start a model that is no longer listed gives way to the best one left",
          spin(lambda: later.model == "ensaio/primeiro", 15) and len(later.models) == 3, (later.model, later.models))
    later._use_models({"outro/extra"})
    check("when NVIDIA lists none of the app's models the choice empties, and a model can still be named by hand",
          later.models == [] and later.model == "ensaio/primeiro" and later.setModel("outro/extra"), (later.models, later.model))
    dmos_ia.SETTINGS_FILE.write_text('{"model": 5}')
    check("settings that make no sense fall back to the first model", dmos_ia.load_model() == "ensaio/primeiro")

    # ---- Forgetting the key ----
    ask("antes de esquecer")
    del log[:]
    backend.forgetKey()
    check("forgetting the key removes it, ends the conversation, and the window is told",
          not backend.hasKey and not dmos_ia.KEY_FILE.exists() and not backend._messages and len(seen("hasKeyChanged")) == 1)
    backend.saveKey("nvapi-teste")
    backend.forgetKey()
    spin(lambda: False, timeout=2)
    check("a check still running when the key is forgotten does not bring it back",
          not backend.hasKey and not dmos_ia.KEY_FILE.exists() and not backend.checkingKey)

    # ---- What checking a key finds out about the models ----
    dmos_ia.store_settings("ensaio/retirado", "nvidia")
    fresh = dmos_ia.Backend()
    rejected = []
    fresh.keyRejected.connect(rejected.append)
    fresh._offered = []
    fresh.saveKey("nvapi-teste")
    check("a key is kept even when every model the app knows is gone: another can then be named in the settings",
          spin(lambda: fresh.hasKey, 20) and not rejected and fresh.model == "ensaio/retirado", (rejected, fresh.model))
    fresh.forgetKey()
    fresh._offered = list(dmos_ia.MODELS)
    fresh.saveKey("nvapi-teste")
    check("checking a key settles on a model that answers, although NVIDIA still lists the one that is gone",
          spin(lambda: fresh.hasKey, 20) and fresh.model == "ensaio/primeiro" and stored_model() == "ensaio/primeiro",
          (fresh.model, stored_model(), rejected))
    fresh.forgetKey()
    check("nothing in the tests made the app follow a redirect", fetch("/_hits") == [], fetch("/_hits"))

    # ---- The model on this computer ----
    def on_socket(path):
        with dmos_ia.call(path, "", None, 5, here.opener, "http://localhost") as response:
            return json.load(response)

    count, listed = len(requests()), len(fetch("/_catalogue"))
    dmos_ia.SETTINGS_FILE.unlink(missing_ok=True)
    dmos_ia.store_key("nvapi-teste")  # a key given earlier: this computer has no use for it
    backend = dmos_ia.Backend()
    here = backend._local
    for name in SIGNALS:
        getattr(backend, name).connect(lambda *args, name=name: log.append((name, args)))
    check("with nothing chosen, the answers come from this computer and no key is needed",
          backend.source == "local" and backend.hasKey and backend.modelName == "Modelo de ensaio"
          and backend.localModel == {"name": "Modelo de ensaio", "by": "Ninguém", "licence": "Apache-2.0", "ram": 1},
          (backend.source, backend.localProblem, backend.localModel))
    check("the model is not loaded before it is needed", not here.running())
    os.environ.update(LLAMA_ARG_PORT="8080", GGML_ENSAIO="1")  # what the person's session may carry
    backend.warmUp()
    backend.warmUp()
    check("the window can have it got ready ahead of the first question", spin(lambda: here.running(), 5))
    text = ask("o que e o dmos")
    check("an answer arrives from the model on this computer", "resposta de teste" in text and seen("answerFinished") == [("",)],
          (text[:80], seen("answerFinished"), seen("answerFailed")))
    check("the window is told that the model is being got ready, then thinks, then writes",
          [args[0] for args in seen("answerStatus")] == ["loading", "thinking", "writing"], seen("answerStatus"))
    sent = on_socket("/_requests")[-1]
    check("request: no key, a stream, the instructions and the question, and what the model's description adds",
          "authorization" not in sent["headers"] and sent["body"].get("stream") is True and sent["body"].get("temperature") == 0.7
          and [m["role"] for m in sent["body"]["messages"]] == ["system", "user"]
          and sorted(sent["body"]) == ["messages", "model", "stream", "temperature"], sent)
    check("nothing went to NVIDIA: not the question, not a look at its models",
          len(requests()) == count and len(fetch("/_catalogue")) == listed)
    check("however many asked for it, one program was started", len(os.listdir(runtime)) == 1, os.listdir(runtime))
    check("it gets neither the session's settings for llama.cpp nor the folder the app was started in",
          on_socket("/_surroundings") == ["/", []], on_socket("/_surroundings"))
    for name in ("LLAMA_ARG_PORT", "GGML_ENSAIO"):
        os.environ.pop(name)
    started_with = on_socket("/_arguments")
    place = started_with[started_with.index("--host") + 1] if "--host" in started_with else ""
    check("the model listens on a socket in a folder of this user's alone, not on a port",
          place.startswith(runtime) and place.endswith(".sock") and stat.S_IMODE(os.stat(os.path.dirname(place)).st_mode) == 0o700
          and "--port" not in started_with, started_with)
    check("it is started without a web page, without the network, and with what its description asks for",
          all(word in started_with for word in ("--no-ui", "--offline", "--reasoning", "--cache-ram"))
          and started_with[started_with.index("-c") + 1] == "2048" and "--sleep-idle-seconds" not in started_with, started_with)

    def word(flag):
        return started_with[started_with.index(flag) + 1] if flag in started_with[:-1] else None

    check("it serves one conversation, on the real cores, keeps no cache of its own and shows no monitoring page",
          word("-np") == "1" and word("-t") == str(dmos_ia.cores()) and word("--cache-ram") == "0"
          and "--no-slots" in started_with and word("-m") == str(models / "bom" / "modelo.gguf"), started_with)
    program, folder = on_socket("/_pid"), os.path.dirname(place)
    check("it runs at a lower priority than the desktop",
          os.getpriority(os.PRIO_PROCESS, program) >= min(19, os.getpriority(os.PRIO_PROCESS, 0) + 10))
    check("the app looks at the clock by itself, at least once a minute",
          backend._idle.isActive() and backend._idle.interval() <= 60_000)
    here.rest()
    check("a model that was just used stays in memory", here.running())
    here.used -= dmos_ia.IDLE + 1
    backend._rest()
    check("after ten minutes without a question it leaves the memory",
          spin(lambda: not here.running() and not alive(program) and not os.path.exists(folder), 10))
    check("and the next question brings it back", "resposta de teste" in ask("depois do descanso") and here.running(),
          seen("answerFailed"))
    here.rest()
    check("a question is use: the model is not sent away again right after it", here.running())
    started_with = on_socket("/_arguments")
    place = started_with[started_with.index("--host") + 1]
    check("a follow-up carries the conversation to it",
          [m["role"] for m in on_socket("/_requests")[-1]["body"]["messages"]] == ["system", "user", "assistant", "user"])
    del log[:]
    backend.ask("resposta longa")
    spin(lambda: len(seen("answerText")) > 1)
    here.used -= dmos_ia.IDLE + 1
    backend._rest()
    spin(lambda: False, timeout=0.5)
    check("a model that is answering is not sent away, however long the answer takes", here.running() and backend.busy)
    backend.stop()
    fails_with("conversa comprida", "full")       # in llama.cpp's own words
    fails_with("ha sobrecarga", "local")          # whatever else it answers is its own failure, not NVIDIA's
    dmos_ia.PATIENCE, program = 1, on_socket("/_pid")
    fails_with("pedido mudo", "local")            # it stops answering
    dmos_ia.PATIENCE = 180
    check("a program that stopped answering is ended", spin(lambda: not alive(program), 10))
    ask("de novo")
    first = on_socket("/_pid")
    fails_with("o programa morre", "local")       # the program dies in the middle of an answer
    text = ask("e agora?")
    check("after the program dies, the next question starts it again and is answered",
          "resposta de teste" in text and on_socket("/_pid") != first, (text[:80], seen("answerFailed")))

    turns = [{"role": ("user", "assistant")[index % 2], "content": "x" * 100} for index in range(21)]
    kept = dmos_ia.recent(turns, 1000)
    check("a conversation too long for the model keeps its end, from a question on",
          kept[-1] is turns[-1] and kept[0]["role"] == "user" and len(kept) % 2 == 1 and 300 < sum(len(m["content"]) for m in kept) <= 600
          and dmos_ia.recent(turns[:9], 1000) == turns[:9], len(kept))
    check("and a question that is too long by itself is still sent, alone", dmos_ia.recent(turns[:2] + [{"role": "user", "content": "y" * 5000}], 1000)
          == [{"role": "user", "content": "y" * 5000}])

    backend._messages = [{"role": ("user", "assistant")[index % 2], "content": "x" * 1000} for index in range(20)]
    ask("e depois de tanto?")
    sent = on_socket("/_requests")[-1]["body"]["messages"]
    check("a long conversation reaches the model on this computer without its beginning, and the window is told that it is long",
          [m["role"] for m in sent[:2]] == ["system", "user"] and sent[-1]["content"] == "e depois de tanto?" and len(sent) < 22
          and sum(len(m["content"]) for m in sent[1:]) <= here.context * 2 and backend.heavy, (len(sent), backend.heavy))
    ask("e a seguir?")
    after = on_socket("/_requests")[-1]["body"]["messages"]
    check("the next question goes on from the same place: what the model has read is the beginning of what it is sent",
          after[:len(sent)] == sent and len(after) == len(sent) + 2 and after[-1]["content"] == "e a seguir?",
          (len(sent), len(after)))
    check("figures and signs weigh more than prose: the model reads them one by one",
          dmos_ia.weight("uma frase simples") == 17 and dmos_ia.weight("12:34") == 15
          and len(dmos_ia.recent(turns[:8] + [{"role": "user", "content": "1" * 100}], 1000)) < 9
          and len(dmos_ia.recent(turns[:9], 1000)) == 9)
    backend.newConversation()
    check("a new conversation is sent from its own beginning", backend._sent_from == 0 and not backend.heavy)

    # A model that takes its time to load.
    program, place = on_socket("/_pid"), on_socket("/_arguments")
    place = place[place.index("--host") + 1]
    backend.shutdown()
    check("closing the app ends the program and removes its socket", not here.running() and not alive(program)
          and not os.path.exists(os.path.dirname(place)) and not backend._idle.isActive())
    backend._local = dmos_ia.Local(stand_in(models / "morto", "#!/bin/sh\nkill -9 $$\n"))
    fails_with("falta memoria", "local-memory")   # the system killed the program as it read the model
    backend._local = here = dmos_ia.Local(stand_in(models / "lento", arguments=["--load-seconds", "2"]))
    del log[:]
    before = list(backend._messages)
    backend.ask("uma pergunta")
    spin(lambda: seen("answerStatus") and here.process is not None, 5)
    loading = here.process
    backend.stop()
    check("stop works while the model is still being got ready, and the question leaves the conversation",
          seen("answerFinished") == [("stopped",)] and [args[0] for args in seen("answerStatus")] == ["loading"]
          and not backend.busy and backend._messages == before, (seen("answerFinished"), seen("answerStatus")))
    text = ask("depois de parar")
    check("the model went on loading meanwhile, and answers the next question",
          "resposta de teste" in text and loading is not None and here.process is loading, seen("answerFailed"))

    # The other source, and back.
    program = on_socket("/_pid")
    del log[:]
    check("NVIDIA can be chosen instead: the conversation ends, the choice is kept, the window is told",
          backend.setSource("nvidia") and backend.source == "nvidia" and stored("source") == "nvidia"
          and len(seen("sourceChanged")) == 1 and seen("conversationCleared") and not backend._messages)
    check("and the model leaves the memory", spin(lambda: not here.running() and not alive(program), 10))
    backend.forgetKey()
    backend.ask("pergunta sem chave")
    check("without a key nothing is asked of NVIDIA", not backend.busy and len(requests()) == count)
    check("a source that does not exist is refused", not backend.setSource("lua") and backend.source == "nvidia")
    backend._messages = [{"role": "user", "content": "dito à NVIDIA"}, {"role": "assistant", "content": "e respondido"}]
    backend.saveKey("nvapi-teste")  # a key is being checked when this computer is chosen after all
    check("this computer can be chosen again: the conversation ends, and the model is got ready at once",
          backend.checkingKey and backend.setSource("local") and backend.source == "local" and stored("source") == "local"
          and not backend._messages and spin(lambda: here.running(), 5))
    # The one request that may already be on its way carries the key and the word "ok", no more.
    check("the key that was being checked is dropped: whatever NVIDIA says of it, it is not kept",
          not backend.checkingKey and not spin(lambda: backend.hasKey, 2) and not dmos_ia.KEY_FILE.exists()
          and len(requests()) <= count + 1, (backend.hasKey, len(requests()), count))
    count = len(requests())
    text = ask("de volta")
    check("and answers again", "resposta de teste" in text, seen("answerFailed"))
    again = dmos_ia.Backend()
    check("the choice is remembered on the next start", again.source == "local")

    # When the app is gone, however it went.
    program, folder = on_socket("/_pid"), here.place
    here.process.stdin.close()
    check("when the app goes away the program that runs the model ends too, and its folder goes with it",
          spin(lambda: not alive(program) and not os.path.exists(folder), 10), (alive(program), os.path.exists(folder)))
    backend.shutdown()

    # Computers that cannot run it.
    check("a system without the model says so", dmos_ia.Local(models / "nenhum").problem() == "missing")
    (models / "partido").mkdir()
    (models / "partido" / "model.json").write_text("{ not json")
    check("and so does one whose description of the model cannot be read", dmos_ia.Local(models / "partido").problem() == "missing")
    check("a computer with too little memory for the model says so",
          dmos_ia.Local(stand_in(models / "grande", ram=10 ** 9)).problem() == "memory" and dmos_ia.memory_mb() > 256)
    dmos_ia.LOCAL = models / "grande"
    dmos_ia.SETTINGS_FILE.unlink(missing_ok=True)
    small = dmos_ia.Backend()
    check("there, NVIDIA is what the app offers, and this computer cannot be chosen",
          small.source == "nvidia" and small.localProblem == "memory" and not small.setSource("local") and small.source == "nvidia")
    # A key from before, on a computer that could run the model when it was chosen and no longer can.
    dmos_ia.store_key("nvapi-teste")
    dmos_ia.store_settings(dmos_ia.MODELS[0][0], "local")
    count, listed = len(requests()), len(fetch("/_catalogue"))
    moved = dmos_ia.Backend()
    spin(lambda: False, timeout=0.5)
    moved.ask("isto fica aqui")
    check("whoever chose this computer is not moved to NVIDIA with the key behind their back: nothing is sent",
          moved.source == "nvidia" and not moved.hasKey and not moved.busy
          and len(requests()) == count and len(fetch("/_catalogue")) == listed, (moved.hasKey, len(requests()), count))
    dmos_ia.store_settings(dmos_ia.MODELS[0][0], "nvidia")
    check("and whoever chose NVIDIA there goes on using the key", dmos_ia.Backend().hasKey)
    dmos_ia.KEY_FILE.unlink()
    dmos_ia.SETTINGS_FILE.unlink()
    dmos_ia.LOCAL = models / "bom"

    def start_fails(name, program):
        try:
            dmos_ia.Local(stand_in(models / name, program)).start()
        except dmos_ia.LocalError as error:
            return error.code, str(error)
        return None, ""

    check("a program killed by the system for want of memory is reported as that",
          start_fails("morto", "#!/bin/sh\nkill -9 $$\n")[0] == "local-memory")
    code, said = start_fails("avariado", "#!/bin/sh\necho 'nao consegui abrir o modelo' >&2\nexit 3\n")
    check("a program that fails to start is reported with what it said", code == "local" and "nao consegui abrir" in said, (code, said))
    check("the number of threads the model computes on is sensible", 1 <= dmos_ia.cores() <= 8)
    check("the model never takes every processor, when there are three or more, nor a hyper-thread, nor more than eight threads",
          [dmos_ia.threads(real, logical) for real, logical in ((4, 4), (6, 6), (8, 8), (8, 16), (16, 32), (4, 8), (2, 4), (3, 3))]
          == [3, 5, 7, 8, 8, 4, 2, 2])
    check("on one or two processors it keeps a thread on each", [dmos_ia.threads(1, 1), dmos_ia.threads(2, 2), dmos_ia.threads(1, 2)] == [1, 2, 1])
    check("a model file that was cut short is not taken for the model",
          dmos_ia.Local(stand_in(models / "cortado", size=5)).problem() == "missing"
          and dmos_ia.Local(stand_in(models / "inteiro", size=4)).problem() == "")
    gone = stand_in(models / "sem-programa")
    (gone / "programa").unlink()
    check("a system without the program that runs the model says so too", dmos_ia.Local(gone).problem() == "missing")
    check("a program that says it could not get the memory is reported as that",
          start_fails("apertado", "#!/bin/sh\necho 'failed to allocate buffer for kv cache' >&2\nexit 1\n")[0] == "local-memory")

    slow, gave_up = dmos_ia.Local(stand_in(models / "vagaroso", arguments=["--load-seconds", "30"])), []

    def load():
        try:
            slow.start()
        except dmos_ia.LocalError as error:
            gave_up.append(error.code)

    dmos_ia.threading.Thread(target=load, daemon=True).start()
    spin(lambda: slow.running(), 5)
    began = time.monotonic()
    slow.stop()
    check("closing the app while the model is still being read does not wait for it",
          time.monotonic() - began < 5 and not slow.running() and spin(lambda: gave_up == ["local"], 5),
          (time.monotonic() - began, gave_up))
    dmos_ia.LOAD_PATIENCE = 1
    load()
    dmos_ia.LOAD_PATIENCE = 240
    check("a model that takes too long to load is given up on, and its program ended",
          gave_up == ["local", "local"] and not slow.running(), gave_up)
    slow.stop()

    # In the live session the model's file is on the medium; after an installation it is in the system.
    system = models / "sistema"
    system.mkdir()
    (system / "model.json").write_text((models / "bom" / "model.json").read_text())
    kept = os.environ.pop("DMOS_IA_LOCAL")
    dmos_ia.LOCAL, dmos_ia.LIVE = system, models / "bom"
    check("a system that does not have the model's file takes it from what it was started from",
          dmos_ia.Local().model == models / "bom" / "modelo.gguf", dmos_ia.Local().model)
    (system / "modelo.gguf").write_bytes(b"GGUF")
    check("an installed system uses its own, and only a test names the program",
          dmos_ia.Local().model == system / "modelo.gguf" and dmos_ia.Local().program == dmos_ia.LLAMA)
    os.environ["DMOS_IA_LOCAL"], dmos_ia.LOCAL = kept, models / "bom"

    # ---- No network at all ----
    server.terminate()
    server.wait(10)
    fresh.saveKey("nvapi-teste")
    check("with nothing to connect to, the key is neither accepted nor called wrong",
          spin(lambda: rejected, 20) and rejected == ["network"] and not fresh.hasKey, rejected)
finally:
    if server and server.poll() is None:
        server.terminate()
    for name in ("config", "runtime", "models"):  # nothing of the test stays behind
        if name in globals():
            shutil.rmtree(str(globals()[name]), ignore_errors=True)

print("\n%s" % ("ALL PASSED" if not failures else "%d FAILED" % failures))
sys.exit(1 if failures else 0)
