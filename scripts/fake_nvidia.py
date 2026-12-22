#!/usr/bin/env python3
"""A stand-in for NVIDIA's model API, to try DMOS IA without an account or a key.

It speaks just enough of the chat-completions format (streaming included) for the window
to be exercised. Nothing here reaches the internet.

    python3 scripts/fake_nvidia.py [--models a,b,c] [port]       (port 0: any free one)
    DMOS_IA_BASE_URL=http://127.0.0.1:8377 dmos-ia       (then paste any text as the key)

A word in the last question decides what comes back:
    "sobrecarga"   a server error before the answer starts (HTTP 503)
    "limite"       too many requests (HTTP 429)
    "saldo"        no credit left (HTTP 402)
    "proibido"     a 403
    "invalido"     a 400 that rejects the request
    "comprida"     a 400 that says the conversation is too long for the model
    "degradado"    a 400 that says the model is unwell
    "pendente"     a request that is queued instead of answered (HTTP 202, no body)
    "mudo"         no answer at all: the connection closes after 4 seconds of silence
    "demora"       3 seconds of silence, then a short answer
    "interrupcao"  an error that arrives inside the stream, after some text
    "problema"     the same, in the shape NVIDIA gives its failures (no "error" in it)
    "repetida"     the same, as a 400: asking again would write the text twice
    "queda"        the connection drops in the middle of the answer
    "recusa"       an answer withheld by the content filter
    "longa"        a long answer, to test scrolling and the stop button
    "corte"        an answer cut by the length limit
    "vazio"        an answer with no text at all
    "gasto"        thinking that uses up the length limit before any answer
    "brancos"      the same, with the thinking between tags and only blank lines after it
    "raciocinio"   an answer from a model that thinks aloud between <think> tags
    "menor"        an answer that ends in a "<", which could be the start of a tag
    "inteira"      the whole answer in one JSON document, although a stream was asked for
    "imagem"       an answer that tries to make the window fetch a picture
    anything else: a short answer in Markdown
The end of the key decides too. Whatever is asked: "invalida" is rejected (HTTP 401),
"proibida" is known but has no access (403), "servico" gets a 500, "limite" a 429, "saldo"
a 402, "esquema" a 422 and "pendente" a 202; "desvio" is redirected to another address,
on every path.
The list of models is given to anyone, key or no key, except that a key ending in
"catalogo401" gets a 401 for it and one ending in "catalogohtml" a page that is not JSON.
With --models, the list is the models named. Any model in it is answered for, except:
"retirado" in the name gives a 404 (after 2 seconds, with "lento" in it too), "avariado" a
500, "calado" 3 seconds of silence before anything, and "sem-limite" rejects a request
that sets reasoning_effort (400) or max_tokens (422).

For tests: GET /_requests lists what the app sent, GET /_catalogue the keys that asked for
the list of models, GET /_aborted the questions whose answer the app hung up on, and
GET /_hits the addresses fetched from /pixel (there should be none).

It can also stand in for the model that runs on the computer. Started the way DMOS IA starts
llama.cpp's server, with "--host" naming a socket (a path that ends in ".sock"), it listens
there instead of on a port, asks for no key, and answers at /health and /v1/chat/completions:

    python3 scripts/fake_nvidia.py -m model.gguf --host /run/user/1000/x/llama.sock [--load-seconds N]

There, "comprida" fails in llama.cpp's own words, "morre" makes the stand-in die in the middle
of the answer, GET /_pid gives its process id and GET /_arguments what it was started with.
"""
import json
import os
import socket
import socketserver
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REQUESTS = []
CATALOGUE = []
ABORTED = []
HITS = []
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
                    "0000000d49444154789c626001000000050001a5f645400000000049454e44ae426082")
ERRORS = {
    "sobrecarga": (503, "Service Unavailable", "The service is overloaded"),
    "limite": (429, "Too Many Requests", ""),
    "saldo": (402, "Payment Required", "Account 'x': Cloud credits expired"),
    "proibido": (403, "Forbidden", "Authorization failed"),
    "invalido": (400, "Bad Request", "messages: unexpected content"),
    "comprida": (400, "Bad Request", "This model's maximum context length is 4096 tokens"),
    "degradado": (400, "Bad Request", "Function id 'abc': DEGRADED function cannot be invoked"),
}
KEY_ERRORS = {
    "invalida": (401, "Unauthorized", "Authentication failed"),
    "proibida": (403, "Forbidden", "Authorization failed"),
    "servico": (500, "Internal Server Error", ""),
    "limite": (429, "Too Many Requests", ""),
    "saldo": (402, "Payment Required", "Account 'x': Cloud credits expired"),
    "esquema": (422, "Unprocessable Entity", "body: extra fields not permitted"),
}
# What the stand-in pretends to host, when --models says so. Empty: whatever is asked for.
MODELS = []
# Standing in for the model on the computer: when the model is "loaded", or None for NVIDIA.
LOADED = None


class SocketServer(ThreadingHTTPServer):
    """The same server, on a UNIX socket instead of a port."""
    address_family = socket.AF_UNIX

    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = "localhost", 0


def last_question(body):
    for message in reversed(body.get("messages", [])):
        if message.get("role") == "user":
            return str(message.get("content", ""))
    return ""


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, pattern, *args):
        sys.stderr.write("fake_nvidia: " + pattern % args + "\n")

    def send(self, status, kind, data, **headers):
        self.send_response(status)
        if kind:
            self.send_header("content-type", kind)
        for name, value in headers.items():
            self.send_header(name.replace("_", "-"), value)
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def reply(self, status, payload):
        self.send(status, "application/json", json.dumps(payload).encode())

    def error(self, status, title, detail):
        """A failure in the shape NVIDIA's API gives it: a "problem details" object."""
        problem = {"type": "about:blank", "title": title, "status": status}
        if detail:
            problem["detail"] = detail
        self.reply(status, problem)

    def queued(self):
        """Taken, but not answered: the result would have to be collected later."""
        self.send(202, "", b"", nvcf_reqid="fake-request", nvcf_status="pending-evaluation")

    def here(self):
        return "http://127.0.0.1:%d" % (0 if LOADED is not None else self.server.server_address[1])

    def bad_key(self, catalogue=False):
        if LOADED is not None:
            return False  # the model on the computer asks for no key
        key = self.headers.get("authorization", "")
        if key.endswith("desvio"):
            # Sends the caller elsewhere. The app must not follow, or its key would travel too.
            self.send(302, "", b"", location=self.here() + "/pixel?via=redirect")
            return True
        if catalogue:
            if key.endswith("catalogo401"):
                self.error(401, "Unauthorized", "Authentication failed")
            elif key.endswith("catalogohtml"):
                self.send(200, "text/html", b"<html><body>Down for maintenance</body></html>")
            return key.endswith(("catalogo401", "catalogohtml"))
        if not key.startswith("Bearer "):
            self.error(401, "Unauthorized", "Authentication failed")
            return True
        for ending, failure in KEY_ERRORS.items():
            if key.endswith(ending):
                self.error(*failure)
                return True
        if key.endswith("pendente"):
            self.queued()
            return True
        return False

    def do_GET(self):
        if self.path in ("/_requests", "/_catalogue", "/_aborted", "/_hits", "/_pid", "/_arguments", "/_surroundings"):
            self.reply(200, {"/_requests": REQUESTS, "/_catalogue": CATALOGUE, "/_aborted": ABORTED, "/_hits": HITS,
                             "/_pid": os.getpid(), "/_arguments": sys.argv[1:],
                             "/_surroundings": [os.getcwd(), sorted(name for name in os.environ
                                                                    if name.startswith(("LLAMA_", "GGML_")))]}[self.path])
        elif self.path == "/health" and LOADED is not None:
            if time.monotonic() < LOADED:
                self.reply(503, {"error": {"code": 503, "message": "Loading model", "type": "unavailable_error"}})
            else:
                self.reply(200, {"status": "ok"})
        elif self.path.startswith("/pixel"):
            # A picture named in an answer, or where a redirect leads. The app must never ask for it.
            HITS.append(self.path)
            self.send(200, "image/png", PNG)
        elif self.path == "/models":
            CATALOGUE.append(self.headers.get("authorization", ""))
            if not self.bad_key(catalogue=True):
                self.reply(200, {"object": "list", "data": [{"id": model, "object": "model"} for model in MODELS]})
        elif not self.bad_key():
            self.error(404, "Not Found", self.path)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
        if LOADED is not None and time.monotonic() < LOADED:
            # llama.cpp's server answers nothing but this until the model is in memory.
            self.reply(503, {"error": {"code": 503, "message": "Loading model", "type": "unavailable_error"}})
            return
        if self.bad_key():
            return
        if self.path != ("/chat/completions" if LOADED is None else "/v1/chat/completions"):
            self.error(404, "Not Found", self.path)
            return
        REQUESTS.append({"headers": {name.lower(): value for name, value in self.headers.items()
                                     if name.lower() in ("accept", "authorization", "content-type", "user-agent")},
                         "body": body})
        model = str(body.get("model"))
        if LOADED is not None and "comprida" in last_question(body).lower():
            # What llama.cpp says when the conversation does not fit in the model's context.
            self.reply(400, {"error": {"code": 400, "message": "the request exceeds the available context size, try increasing it",
                                       "type": "exceed_context_size_error", "n_prompt_tokens": 5000, "n_ctx": 4096}})
            return
        if "calado" in model:
            time.sleep(3)
        if "retirado" in model or (MODELS and model not in MODELS):
            if "lento" in model:
                time.sleep(2)
            self.error(404, "Not Found", "Function not found for account")
            return
        if "avariado" in model:
            self.error(500, "Internal Server Error", "Inference connection error")
            return
        if "sem-limite" in model and "reasoning_effort" in body:
            self.error(400, "Bad Request", "Unsupported parameter: reasoning_effort")
            return
        if "sem-limite" in model and "max_tokens" in body:
            self.error(422, "Unprocessable Entity", "body: extra fields not permitted")
            return
        question = last_question(body).lower()
        if "pendente" in question:
            self.queued()
            return
        if "mudo" in question:
            time.sleep(4)
            self.close_connection = True
            return
        if "demora" in question:
            time.sleep(3)
        for word, failure in ERRORS.items():
            if word in question:
                self.error(*failure)
                return
        if not body.get("stream") or "inteira" in question:
            # The one-token answer the app asks for to find out whether a key is good, or a
            # model that answers all at once whatever it was asked.
            whole = "inteira" in question
            self.reply(200, {"id": "chatcmpl-fake", "object": "chat.completion", "model": model, "choices": [
                {"index": 0, "message": {"role": "assistant", "content": "Resposta inteira, de uma só vez." if whole else "ok"},
                 "finish_reason": "stop" if whole else "length"}]})
            return

        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("cache-control", "no-cache")
        self.send_header("connection", "close")
        self.end_headers()
        self.close_connection = True
        try:
            self.stream(body, question)
        except (BrokenPipeError, ConnectionResetError):
            ABORTED.append(question)  # the app stopped the answer

    def event(self, payload):
        self.wfile.write(("data: %s\n\n" % json.dumps(payload)).encode())
        self.wfile.flush()

    def chunk(self, delta=None, finish=None, **extra):
        self.event({"id": "chatcmpl-fake", "object": "chat.completion.chunk", "model": "fake",
                    "choices": [{"index": 0, "delta": delta or {}, "finish_reason": finish}], **extra})

    def say(self, text, pause=0.03):
        for word in text.split(" "):
            time.sleep(pause)
            self.chunk({"content": word + " "})

    def stream(self, body, question):
        here = self.here()
        self.chunk({"role": "assistant", "content": ""})
        time.sleep(0.8)  # the model "thinks" before the first word
        finish = "stop"
        if "morre" in question and LOADED is not None:
            self.say("Este texto chega antes de o programa morrer.")
            time.sleep(0.2)
            os._exit(1)  # the program that runs the model is gone, as when the system kills it
        if "recusa" in question:
            finish = "content_filter"
        elif "vazio" in question:
            pass
        elif "longa" in question:
            paragraph = ("Este é um parágrafo de enchimento, para ver como a janela acompanha uma "
                         "resposta longa e se o botão de parar funciona a meio.")
            for number in range(1, 41):
                self.say("**Parte %d.** %s\n\n" % (number, paragraph))
        elif any(word in question for word in ("interrupcao", "problema", "repetida", "queda")):
            self.say("Este texto chega antes de a ligação falhar.")
            time.sleep(0.2)  # long enough for the app to have shown it
            if "queda" in question:
                self.wfile.flush()
                self.connection.close()  # no [DONE], no finish_reason: the stream just ends
            elif "problema" in question:
                self.event({"type": "about:blank", "title": "Internal Server Error", "status": 500,
                            "detail": "Inference connection error"})
            elif "repetida" in question:
                self.event({"error": {"message": "CUDA out of memory", "type": "BadRequestError", "code": 400}})
            else:
                self.event({"error": {"type": "service_unavailable", "message": "Overloaded"}, "status": 503})
            return
        elif "corte" in question:
            self.say("A resposta começa, mas o limite de tamanho chega antes do")
            finish = "length"
        elif "gasto" in question:
            for piece in ("A pessoa quer saber X. ", "Ainda estou a pensar nisso."):
                time.sleep(0.05)
                self.chunk({"reasoning_content": piece})
            finish = "length"
        elif "brancos" in question:
            for piece in ("<think>a pensar</think>", "\n\n"):
                time.sleep(0.05)
                self.chunk({"content": piece})
            finish = "length"
        elif "raciocinio" in question:
            # Reasoning inside the answer, with the tags split across chunks, and in a field of its own.
            self.chunk({"reasoning_content": "isto nunca deve aparecer"})
            for piece in ("<th", "ink>A pessoa quer saber X. ", "Vou responder Y.</thi", "nk>", "A resposta ", "é Y."):
                time.sleep(0.05)
                self.chunk({"content": piece})
        elif "menor" in question:
            self.chunk({"content": "Uma conta: a < b <"})
        elif "imagem" in question:
            self.say("Antes da imagem ![rasto](%s/pixel?via=markdown) e depois dela.\n\n" % here)
            self.say('HTML embutido: <img src="%s/pixel?via=html"> fim.\n\n![por referência][r]\n\n[r]: %s/pixel?via=reference\n'
                     % (here, here))
        else:
            self.say("Esta é uma **resposta de teste**, vinda do servidor de ensaio e não de um modelo.\n\n")
            self.say("O DMOS assenta no Debian 13 «trixie». O ambiente de trabalho é o KDE Plasma 6:\n\n"
                     "- painel superior flutuante\n- dock ao centro\n- tema claro e escuro\n\n## Aplicações\n\n")
            self.say("As aplicações extra chegam pelo [Flathub](https://flathub.org/pt).\n\n"
                     "Para instalar pela linha de comandos:\n\n```\nsudo apt install vlc\n```\n")
        self.chunk(finish=finish)
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()


def main():
    global LOADED
    arguments = sys.argv[1:]
    place = arguments[arguments.index("--host") + 1] if "--host" in arguments[:-1] else ""
    if place.endswith(".sock"):
        # Started as llama.cpp's server would be: every other argument is taken and ignored.
        wait = float(arguments[arguments.index("--load-seconds") + 1]) if "--load-seconds" in arguments[:-1] else 0.3
        LOADED = time.monotonic() + wait
        server = SocketServer(place, Handler)
        print("fake_nvidia: " + place, flush=True)
        server.serve_forever()
        return
    if "--models" in arguments:
        MODELS[:] = arguments[arguments.index("--models") + 1].split(",")
        del arguments[arguments.index("--models"):arguments.index("--models") + 2]
    server = ThreadingHTTPServer(("127.0.0.1", int(arguments[0]) if arguments else 8377), Handler)
    print("fake_nvidia: http://127.0.0.1:%d" % server.server_address[1], flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
