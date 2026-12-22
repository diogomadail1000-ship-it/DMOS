#!/usr/bin/env python3
"""DMOS IA: the assistant of the DMOS desktop.

Questions are answered by a language model that runs on this computer: no account, no key,
no internet, and nothing that is written leaves the machine. The model comes with the system
(see /usr/share/dmos-ia/model) and is run by llama.cpp's server, which the app starts for
itself and reaches through a socket that only this user can open.

For better answers there is a second source, chosen in the settings: models hosted by NVIDIA,
free of charge. For that, every user brings their own (free) NVIDIA API key: it is kept in
~/.config/dmos/ia.key, readable by that user only, and is sent nowhere but to NVIDIA's API.

Neither source searches the web. Only the standard library talks to the network: no SDK.

Usage: dmos-ia [--ask "question"]
A question given with --ask can be read by the other accounts of this computer in the list of
processes, for as long as the window is open. The Hub passes it in DMOS_IA_ASK instead.
"""
import http.client
import json
import os
import re
import resource
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from PySide6.QtCore import Property, QLocale, QObject, Qt, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QColor, QFont, QIcon, QTextCharFormat, QTextCursor, QTextDocument, QTextFormat
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication

QML = "/usr/share/dmos/ia/Main.qml"
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "dmos"
KEY_FILE = CONFIG / "ia.key"
SETTINGS_FILE = CONFIG / "ia.json"
NVIDIA = "https://integrate.api.nvidia.com/v1"
# The model that runs on this computer: a folder with model.json and the file it names. A
# test names another folder, whose model.json may also name the program to run instead.
LOCAL = Path(os.environ.get("DMOS_IA_LOCAL") or "/usr/share/dmos-ia/model")
LLAMA = "/usr/lib/dmos-ia/llama/llama-server"
RUN = "/usr/lib/dmos-ia/llama-run"
# Seconds a model may take to load from the disk before the app gives up on it. A live
# session reads it from a USB stick.
# In the demonstration session the model is read from the disc or the pen itself: it is not
# inside the compressed system, so that it is in memory once and no file passes 4 GB.
LIVE = Path("/run/live/medium/dmos-ia")
LOAD_PATIENCE = 240
IDLE = 600  # seconds without a question after which the model leaves the memory

# The models the window offers at NVIDIA, best first: id at NVIDIA, name, a note in Portuguese and in
# English, and what else its requests carry. These were the general models with a free
# endpoint on build.nvidia.com on 22 December 2026. NVIDIA retires hosted models within
# months, so the app does not depend on this list: one that stops answering gives way to the
# next, and any other can be named by hand in the settings.
#
# All four think before they answer. How much is asked for here, with the values each one
# accepts, because the default is the most and makes for a long wait.
MODELS = [
    ("nvidia/nemotron-3-ultra-550b-a55b", "Nemotron 3 Ultra",
     "O mais capaz da NVIDIA. Recomendado.", "NVIDIA's most capable. Recommended.", {"reasoning_effort": "medium"}),
    ("nvidia/nemotron-3.5-super-vl-120b-a12b", "Nemotron 3.5 Super",
     "Mais leve e mais rápido.", "Lighter and faster.", {"reasoning_effort": "low"}),
    ("thinkingmachines/inkling-2-small", "Inkling 2 Small",
     "De outro fabricante, a Thinking Machines.", "From another maker, Thinking Machines.", {"reasoning_effort": "low"}),
    ("moonshotai/kimi-k3.1-pro", "Kimi K3.1 Pro",
     "Da Moonshot AI.", "From Moonshot AI.", {"reasoning_effort": "low"}),
]
MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._:/-]*")
# Seconds without a single byte from the API before a request is given up: a model that
# thinks can take most of a minute to say its first word. Checking a key waits less, and
# the list of models, which is the same for everyone, less still.
PATIENCE = 180
KEY_PATIENCE = 60
CATALOGUE_PATIENCE = 20
# An answer may be this long, in tokens. On some models the thinking counts towards it.
MAX_TOKENS = 8192
# Every question sends the whole conversation again, and a model only reads so much. Past
# this many characters the window suggests starting a new conversation.
HEAVY_CONVERSATION = 120_000

# Every sentence here was measured on the model that runs on the computer, which is small: the
# word pairs keep its Portuguese European, the facts keep it from guessing how DMOS works, and
# the sentence on who it is keeps it from introducing itself in every answer.
SYSTEM = """\
You are DMOS IA, the assistant built into DMOS, a Linux desktop (Debian 13, KDE Plasma 6). \
When you are asked who or what you are, or whether you are a person, say that you are DMOS \
IA, an artificial intelligence, not a person; say it only then. Never begin an answer by \
introducing yourself.

Always answer in the same language as the question: English question, English answer; \
Portuguese question, Portuguese answer. Your Portuguese is European Portuguese (pt-PT), never \
Brazilian Portuguese: "ficheiro" not "arquivo", "ecrã" not "tela", "utilizador" not "usuário".

You cannot search the web or see the person's files. If a question needs recent facts (news, \
results, prices, latest versions), say you cannot check them, then give what you know. Never \
invent sources, links or quotations. If you do not know, say so.

Give the answer first, then only the detail it needs. Be brief, but when you are asked to \
write something (a text, an email, a recipe, a story), write it in full. Use Markdown: short \
paragraphs, lists for steps. No tables, no images, no LaTeX.

Facts about DMOS, to use only when the question is about them: programs are opened from the \
application menu ("menu de aplicações"); apps are installed with Discover, where Flathub is \
already enabled; updates are installed in Discover too, or with `sudo apt update && sudo apt \
full-upgrade`; the terminal is Konsole; the file manager ("gestor de ficheiros") is Dolphin; \
PDFs open in Okular; screenshots are taken with Spectacle (Print Screen key); the system \
monitor is "Monitor do Sistema"; settings are in System Settings ("Definições do Sistema"), \
and the light or dark theme is there under "Tema Global". DMOS is Linux, not Windows: never \
suggest an antivirus or defragmenting.

Today's date is {today}."""


class ApiError(Exception):
    """An answer from the API that is not what was asked for."""

    def __init__(self, status, message, kind=""):
        super().__init__(message or "HTTP %s" % status)
        self.status = status or 0
        self.kind = kind  # the name the API gives the failure, when it gives one


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """The key goes to the API's host and to no other: a redirect is an error, not a destination."""

    def redirect_request(self, *args, **kwargs):
        return None


# What a connection that fails or is lost looks like, before or in the middle of an answer.
NETWORK_ERRORS = (OSError, http.client.HTTPException)


def api_url():
    """NVIDIA's API, or a stand-in on this same machine when one is named for a test."""
    override = os.environ.get("DMOS_IA_BASE_URL", "")
    try:
        parts = urlsplit(override)
        # No "user@": urllib would take the whole of "user@127.0.0.1" for the name of a host.
        local = parts.scheme == "http" and parts.hostname in ("127.0.0.1", "localhost", "::1") \
            and "@" not in parts.netloc
    except ValueError:
        local = False
    return override.rstrip("/") if local else NVIDIA


API_URL = api_url()
# A stand-in on this machine is reached directly: a proxy named in the environment would
# otherwise be handed the request, key included, since it is plain HTTP.
OPENER = urllib.request.build_opener(NoRedirect) if API_URL == NVIDIA \
    else urllib.request.build_opener(NoRedirect, urllib.request.ProxyHandler({}))


def call(path, key, payload=None, patience=None, opener=None, base=None):
    """Opens a request to the API and returns the response, still unread.

    With no opener it goes to NVIDIA, with the key; the model on this computer has its own.
    """
    headers = {"Content-Type": "application/json", "User-Agent": "dmos-ia",
               "Accept": "text/event-stream" if payload and payload.get("stream") else "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    request = urllib.request.Request(
        (base or API_URL) + path, method="GET" if payload is None else "POST",
        data=None if payload is None else json.dumps(payload).encode("utf-8"), headers=headers)
    try:
        return (opener or OPENER).open(request, timeout=patience or PATIENCE)
    except urllib.error.HTTPError as error:
        raise api_error(error.code, error.read(20_000)) from None


class SocketHandler(urllib.request.HTTPHandler):
    """HTTP through a UNIX socket, which is how the model on this computer is reached.

    No port is opened: only who can open the socket's folder, this user, can talk to it.
    """

    def __init__(self, path):
        super().__init__()
        self.path = path

    def http_open(self, request):
        path = self.path

        class Connection(http.client.HTTPConnection):
            def connect(self):
                self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                self.sock.settimeout(self.timeout)
                self.sock.connect(path)

        return self.do_open(Connection, request)


class LocalError(Exception):
    """The model on this computer could not be started, or stopped answering."""

    def __init__(self, code, detail=""):
        super().__init__(detail)
        self.code = code  # "local" | "local-memory"


def memory_mb():
    """The memory this computer has, in MiB; 0 when that cannot be read."""
    try:
        for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) // 1024
    except (OSError, ValueError, IndexError):
        pass
    return 0


def threads(real, logical):
    """How many threads the model computes on, given the real cores and the processors the system sees.

    One per real core, not per hyper-thread: two threads on one core are slower for this work
    than one. And never every processor there is, when there are three or more: the threads
    wait for each other, so one that shares its processor with another program holds them all
    back. Measured on four processors beside one busy program: under 1 token a second on four
    threads, 18 on three, which alone are as fast as four.
    """
    if logical >= 3:
        real = min(real, logical - 1)
    return max(1, min(real, 8))


def cores():
    """How many threads the model computes on, on this computer."""
    cpus = os.sched_getaffinity(0)
    found = set()
    for cpu in cpus:
        try:
            found.add(Path("/sys/devices/system/cpu/cpu%d/topology/core_cpus_list" % cpu).read_text().strip())
        except OSError:
            found.add(str(cpu))
    return threads(len(found), len(cpus))


class Local:
    """The model that runs on this computer.

    llama.cpp's server is started when first needed, with the model that came with the
    system, and listens on a socket in a folder of this user's alone. It lets go of the
    memory after ten minutes without a question, and ends with the app.
    """

    def __init__(self, folder=None):
        self.folder = Path(folder or LOCAL)
        try:
            about = json.loads((self.folder / "model.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            about = None
        self.about = about if isinstance(about, dict) and isinstance(about.get("file"), str) else {}
        name = os.path.basename(self.about.get("file", "model.gguf"))
        self.model = self.folder / name
        if folder is None and not os.environ.get("DMOS_IA_LOCAL") and not self.model.is_file():
            self.model = LIVE / name  # not installed yet: the model is on what the system started from
        # Only a test, which names its own folder, may name the program too.
        self.program = str(self.about.get("program") or LLAMA) if os.environ.get("DMOS_IA_LOCAL") else LLAMA
        self.used = time.monotonic()  # when the model was last needed
        self.lock = threading.Lock()  # one start at a time
        self.halt = threading.Event()  # the app is closing, or the answers now come from NVIDIA
        self.process = None
        self.place = None    # the folder of the socket and of the server's log
        self.opener = None

    @property
    def name(self):
        return str(self.about.get("name") or self.model.stem)

    @property
    def context(self):
        size = self.about.get("context")
        return size if isinstance(size, int) and size >= 1024 else 4096

    def problem(self):
        """Why this computer cannot run the model: "" | "missing" | "memory"."""
        if not self.about or not self.model.is_file() or not os.access(self.program, os.X_OK) \
                or not os.access(RUN, os.X_OK):
            return "missing"
        size = self.about.get("size")
        if isinstance(size, int) and size != self.model.stat().st_size:
            return "missing"  # a file that was cut short would only fail later, and worse
        needed, has = self.about.get("ram", 0), memory_mb()
        return "memory" if isinstance(needed, int) and 0 < has < needed else ""

    def running(self):
        process = self.process  # read once: another thread may be ending the program
        return process is not None and process.poll() is None

    def _loaded(self):
        try:
            with call("/health", "", None, 3, self.opener, "http://localhost") as response:
                response.read()
                return response.status == 200
        except (ApiError, *NETWORK_ERRORS):
            return False  # no socket yet, or the model is still being read from the disk

    def _launch(self):
        base = os.environ.get("XDG_RUNTIME_DIR")
        # A folder that only this user can open: so is the socket in it, whatever its own mode.
        self.place = tempfile.mkdtemp(prefix="dmos-ia-", dir=base if base and os.path.isdir(base) else None)
        path = os.path.join(self.place, "llama.sock")
        self.opener = urllib.request.build_opener(SocketHandler(path), NoRedirect, urllib.request.ProxyHandler({}))
        extra = self.about.get("arguments")
        count = cores()
        # No web page, no network, and one conversation at a time.
        command = [RUN, self.program, "-m", str(self.model), "--host", path, "--alias", "local",
                   "--no-ui", "--no-slots", "--offline", "-np", "1", "-c", str(self.context),
                   "-t", str(count), "--cache-ram", "0"]
        command += [str(word) for word in extra] if isinstance(extra, list) else []
        # The program takes settings from the environment and looks for its parts in the
        # folder it is started in: it gets neither from whoever started the app.
        clean = {name: value for name, value in os.environ.items() if not name.startswith(("LLAMA_", "GGML_"))}
        clean["DMOS_IA_PLACE"] = self.place  # llama-run removes it if the app is killed and cannot
        if count >= len(os.sched_getaffinity(0)):
            # One or two processors, and a thread on each: a thread that waits for the others
            # sleeps instead of spinning, so the one that was pushed aside can take its place.
            # Measured on two processors beside a busy program: 3.6 tokens a second against 0.2.
            clean["OMP_WAIT_POLICY"] = "passive"
        try:
            with open(os.path.join(self.place, "llama.log"), "wb") as log:
                # Its standard input is a pipe from here: when the app goes away, however it
                # goes, the pipe closes and llama-run ends the server.
                self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT,
                                                start_new_session=True, cwd="/", env=clean)
        except OSError as error:
            self._end()
            raise LocalError("local", str(error)) from None

    def start(self, cancel=None):
        """Starts the server, if it is not running, and waits until the model is loaded."""
        with self.lock:
            if not self.running():  # one that is still loading is waited for, not started again
                self._end()
                self._launch()
            started = self.used = time.monotonic()
            while not self._loaded():
                if not self.running():
                    code, said = self.process.returncode, self._last_words()
                    self._end()
                    # Killed by the system (9), or it said so itself: not enough memory.
                    short = code in (-9, 137) or "alloc" in said.lower() or "out of memory" in said.lower()
                    raise LocalError("local-memory" if short else "local", said)
                if time.monotonic() - started > LOAD_PATIENCE:
                    self._end()
                    raise LocalError("local", "the model took too long to load")
                if self.halt.is_set():
                    self._end()
                    raise LocalError("local", "the model was stopped while it was loading")
                if cancel is not None and cancel.is_set():
                    return  # it goes on loading: the next question finds it further along
                time.sleep(0.15)

    def ask(self, payload):
        opener = self.opener  # read once: another thread may be ending the program
        if opener is None:
            raise LocalError("local", "the model is not running")
        return call("/v1/chat/completions", "", payload, None, opener, "http://localhost")

    def _last_words(self):
        try:
            with open(os.path.join(self.place, "llama.log"), "rb") as log:
                lines = log.read()[-4000:].decode("utf-8", "replace").strip().splitlines()
        except (OSError, TypeError):
            return ""
        return " ".join(" ".join(lines[-3:]).split())[:300]

    def _end(self):
        process, place = self.process, self.place
        self.process = self.place = self.opener = None
        if process is not None:
            try:
                process.stdin.close()  # llama-run ends the server when this closes
                process.wait(3)
            except (OSError, subprocess.TimeoutExpired):
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait(3)  # collected here, or it stays in the process list until the next start
                except (OSError, subprocess.TimeoutExpired):
                    pass
        if place:
            shutil.rmtree(place, ignore_errors=True)

    def stop(self):
        self.halt.set()  # a start that is waiting for the model gives up at once
        with self.lock:
            self._end()
            self.halt.clear()

    def rest(self, idle=IDLE):
        """Ends the program, and so frees the memory, when it was not needed for that long.

        The next question starts it again. It is ended rather than told to sleep: a program
        that is not running has nothing in memory and nothing that can go wrong.
        """
        with self.lock:
            if self.running() and time.monotonic() - self.used >= idle:
                self._end()


def weight(text):
    """Roughly how much of the model's reading a text takes, in characters of plain prose.

    The model counts in tokens. A word of prose is a token or two, but every digit and every
    sign is one of its own, and so is nearly every character of Chinese or Japanese: a
    listing copied from a terminal takes twice the room of prose of the same length.
    A long run of letters that are not words (an encoded file) cannot be told from prose
    here; the model then says itself that it is too much, and the window passes that on.
    """
    return len(text) + 2 * sum(1 for char in text if not (char.isspace() or char.isalpha() and char < "\u2e80"))


def recent(messages, budget):
    """The end of a conversation that fits in so much reading (see weight), starting at a question.

    The model on this computer reads far less than a hosted one. Rather than refuse a long
    conversation, it is given the latest part of it. Much more than is needed is dropped at
    once: whoever asks goes on from that same place (see Backend.ask) until it is too much
    again, so that for several questions the model has already read all but the last one.
    """
    if sum(weight(message["content"]) for message in messages) <= budget:
        return messages
    kept = len(messages) - 1
    size = weight(messages[kept]["content"])
    for index in range(len(messages) - 3, -1, -2):
        size += weight(messages[index]["content"]) + weight(messages[index + 1]["content"])
        if size > budget * 0.6:
            break
        kept = index
    return messages[kept:]


def timed_out(error):
    """Whether a failed connection was one that got no answer in time."""
    return isinstance(error, TimeoutError) or isinstance(getattr(error, "reason", None), TimeoutError)


def api_error(status, body):
    """The API's own account of a failure, in whichever of its shapes it comes."""
    text = body.decode("utf-8", "replace") if isinstance(body, bytes) else str(body)
    message = kind = ""
    try:
        data = json.loads(text)
        problem = data.get("error", data) if isinstance(data, dict) else data
        if isinstance(problem, dict):
            said = problem.get("message") or problem.get("detail") or problem.get("title") or ""
            message = said if isinstance(said, str) else json.dumps(said, ensure_ascii=False)
            kind = problem.get("type") if isinstance(problem.get("type"), str) else ""
        elif isinstance(problem, str):
            message = problem
    except ValueError:
        message = text
    return ApiError(status, " ".join(message.split())[:300], kind)


def classify(error):
    """Which of the window's messages fits an API error."""
    status, said = error.status, str(error).lower()
    if status == 401:
        return "auth"
    if status == 402:
        return "credit"
    if status == 403:
        return "permission"
    if status in (404, 410):
        return "model"
    if status == 413:
        return "full"
    if status == 429:
        return "rate"
    if status >= 500 or "degraded" in said:  # a model that is unwell is announced with a 400
        return "overloaded"
    if status in (400, 422):
        # llama.cpp, which runs the model on this computer, names this failure outright.
        too_long = error.kind == "exceed_context_size_error" \
            or "context" in said and any(word in said for word in ("length", "window", "token"))
        return "full" if too_long else "request"
    return "other"


def requests_for(model, messages):
    """What to send for an answer: the request the app prefers, then plainer ones.

    Each model at NVIDIA takes its own set of fields and rejects a request with any other
    (HTTP 422 or 400), and a model named by hand is one the app knows nothing about.
    """
    plain = {"model": model, "messages": messages, "stream": True}
    limited = dict(plain, max_tokens=MAX_TOKENS)
    extras = extras_for(model)
    return [dict(limited, **extras), limited, plain] if extras else [limited, plain]


def extras_for(model):
    """The fields the app adds for one of its own models; nothing for a model named by hand."""
    return next((entry[4] for entry in MODELS if entry[0] == model), {})


def whole_answer(body):
    """The text and the ending of an answer that came as one JSON document instead of a stream."""
    try:
        data = json.loads(body)
    except ValueError:
        data = None
    choices = data.get("choices") if isinstance(data, dict) else None
    first = choices[0] if isinstance(choices, list) and choices else None
    if not isinstance(first, dict):
        # Not an answer: most likely a failure sent with the status of a success.
        status = data.get("status") if isinstance(data, dict) else None
        raise api_error(status if isinstance(status, int) and status >= 400 else 502, body)
    message = first.get("message")
    text = message.get("content") if isinstance(message, dict) else None
    return text if isinstance(text, str) else "", first.get("finish_reason") or "stop"


def stream_problem(chunk):
    """The status of the failure that a line of a stream reports in place of text, or None."""
    problem, status = chunk.get("error"), chunk.get("status")
    if problem:
        status = status or (problem.get("code") if isinstance(problem, dict) else None)
    elif "choices" in chunk or not (chunk.get("object") == "error" or isinstance(status, int) and status >= 400):
        return None
    else:
        status = status or chunk.get("code")  # NVIDIA's own shape for a failure has no "error"
    return status if isinstance(status, int) and status >= 400 else 503


def clean_key(text):
    """The key in a pasted or stored text, or "" when that text must not be sent to NVIDIA.

    NVIDIA's keys begin with "nvapi-", and one pasted with something around it (quotes, the
    name of a variable) is taken out of it. A text of another shape is still tried, in case
    NVIDIA changes its keys, unless it is plainly the key of another service: those begin
    with "sk-", and DMOS IA 1.2 kept an Anthropic key in this same file.
    """
    key = "".join(text.split())
    if not key.isascii() or not key.isprintable():
        return ""
    at = key.find("nvapi-")
    if at >= 0:
        return key[at:].rstrip("\"'`;,")
    return "" if key.lower().startswith("sk-") else key


def load_key():
    try:
        return clean_key(KEY_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):  # missing, unreadable, or not text
        return ""


def store_key(key):
    CONFIG.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        # The mode given to open() only applies to a new file: tighten an old one before writing.
        os.fchmod(fd, 0o600)
        file.write(key + "\n")


def load_settings():
    try:
        settings = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        settings = None
    return settings if isinstance(settings, dict) else {}


def load_model():
    model = load_settings().get("model")
    return model if isinstance(model, str) and MODEL_ID.fullmatch(model) else MODELS[0][0]


def store_settings(model, source):
    CONFIG.mkdir(mode=0o700, parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps({"model": model, "source": source}) + "\n", encoding="utf-8")


FENCE = re.compile(r"^([ \t]*)(`{3,}|~{3,})(.*)$")


def unnest(markdown):
    """Takes the boxes of commands out of the lists they are written in.

    Qt reads a fenced block inside a list item as more of the list, and the item after it as
    more of the block: the next step of an answer would be shown as if it were a command. At
    the left margin, with an empty line on each side, the block is read as what it is.
    """
    out, indent, mark = [], None, ""
    for line in markdown.split("\n"):
        if indent is None:
            found = FENCE.match(line)
            if found:
                indent, mark = found.group(1), found.group(2)
                out += ([""] if indent else []) + [mark + found.group(3)]
            else:
                out.append(line)
            continue
        text = line[len(indent):] if line.startswith(indent) else line.lstrip(" \t")
        end = text.strip()
        if len(end) >= len(mark) and not end.strip(mark[0]):  # the line that closes the block
            out += [mark] + ([""] if indent else [])
            indent = None
        else:
            out.append(text)
    return "\n".join(out)


def render(markdown):
    """An answer's Markdown as rich text for the window.

    The text comes from a model, so it is not trusted: embedded HTML is not interpreted and
    images are taken out. The window would fetch an image from whatever address the text
    names, without a click, and that address can carry the conversation away.

    Qt lays Markdown out with no space at all between paragraphs, so the space is added here.
    """
    document = QTextDocument()
    font = QFont("Inter")
    font.setPixelSize(15)
    document.setDefaultFont(font)
    features = QTextDocument.MarkdownFeature
    document.setMarkdown(unnest(markdown), features.MarkdownDialectGitHub | features.MarkdownNoHTML)

    # An image is one "object" character in the text. Its description stays, the picture goes.
    found = document.find("\ufffc")
    while not found.isNull():
        style = found.charFormat()
        if style.isImageFormat():
            found.insertText(style.stringProperty(QTextFormat.Property.ImageAltText.value), QTextCharFormat())
        found = document.find("\ufffc", found)

    def is_code(block):
        return block.blockFormat().hasProperty(QTextFormat.Property.BlockCodeFence.value) \
            or block.charFormat().fontFixedPitch()

    cursor = QTextCursor(document)
    block = document.begin()
    while block.isValid():
        following = block.next()
        layout = block.blockFormat()
        if layout.headingLevel():
            layout.setTopMargin(12 if block.blockNumber() else 0)
            layout.setBottomMargin(6)
        elif is_code(block):
            layout.setBackground(QColor(128, 128, 128, 46))
            layout.setBottomMargin(0 if following.isValid() and is_code(following) else 10)
        elif block.textList() is not None:
            layout.setBottomMargin(3 if following.isValid() and following.textList() is not None else 10)
        else:
            layout.setBottomMargin(10)
        if not following.isValid():
            layout.setBottomMargin(0)
        cursor.setPosition(block.position())
        cursor.setBlockFormat(layout)
        block = following
    # Whatever the steps above may have missed: no image element leaves this function.
    return re.sub(r"<img\b[^>]*>", "", document.toHtml(), flags=re.IGNORECASE)


class Thoughts:
    """Separates what a reasoning model thinks from what it answers.

    Some models send their reasoning in a field of its own; others write it into the answer
    between <think> and </think>, before the answer proper. Only the answer is shown and kept.
    Once the answer has begun, a tag is text like any other: the answer may be about such tags.
    """

    def __init__(self):
        self.inside = False
        self.answered = False  # the answer proper has begun
        self.held = ""         # the end of the text so far, when it may be the start of a tag

    def answer(self, text):
        text, out = self.held + text, []
        self.held = ""
        while text:
            if self.answered:
                out.append(text)
                break
            tag = "</think>" if self.inside else "<think>"
            at = text.find(tag)
            if at >= 0 and not self.inside and text[:at].strip():
                self.answered = True
                continue
            if at >= 0:
                if not self.inside:
                    out.append(text[:at])
                self.inside = not self.inside
                text = text[at + len(tag):]
                continue
            # No whole tag: hold back an ending that could be the beginning of one.
            keep = next((n for n in range(min(len(tag) - 1, len(text)), 0, -1) if tag.startswith(text[-n:])), 0)
            if not self.inside:
                out.append(text[:len(text) - keep])
                self.answered = bool(text[:len(text) - keep].strip())
            self.held = text[len(text) - keep:]
            text = ""
        return "".join(out)

    def rest(self):
        """What was held back at the very end, which turned out to be plain text."""
        held, self.held = self.held, ""
        return "" if self.inside else held


class Backend(QObject):
    sourceChanged = Signal()
    hasKeyChanged = Signal()
    checkingKeyChanged = Signal()
    modelChanged = Signal()
    modelsChanged = Signal()
    busyChanged = Signal()
    heavyChanged = Signal()

    # "empty" | "foreign" | "invalid" | "forbidden" | "network" | "service" | "check:…" | "storage:…"
    keyRejected = Signal(str)
    conversationCleared = Signal()
    answerStarted = Signal()
    answerText = Signal(str)            # the answer so far, as rich text
    answerStatus = Signal(str)          # "loading" | "thinking" | "writing"
    answerFinished = Signal(str)        # "" | "cut" | "spent" | "empty" | "refused" | "stopped"
    answerFailed = Signal(str, str)     # error code, detail

    # Worker threads report here; the queued connection moves each report to the GUI thread.
    _report = Signal(int, str, object)

    def __init__(self):
        super().__init__()
        self._local = Local()
        # Where the answers come from: the model on this computer, unless the person chose
        # NVIDIA or this computer cannot run it.
        chosen, usable = load_settings().get("source"), not self._local.problem()
        self._source = "nvidia" if chosen == "nvidia" or not usable else "local"
        # Whoever chose this computer, on a computer that can no longer run the model, is not
        # moved to NVIDIA behind their back: a key kept from before stays unused until the
        # window, which says what is wrong, is given it again.
        self._key = load_key() if chosen == "nvidia" or usable else ""
        self._model = load_model()
        self._offered = list(MODELS)  # the app's models that exist at NVIDIA, once it has said
        self._available = set()       # every model NVIDIA hosts, once it has said
        self._busy = False
        self._checking = False
        self._heavy = False
        self._messages = []
        self._sent_from = 0  # where what the model on this computer is given begins (see recent)
        self._system = ""
        self._partial = ""   # the answer under way, as the model wrote it
        self._drawn = ""     # what of it the window already has
        self._run = 0        # which answer is under way; reports of older ones are dropped
        self._check = 0      # the same for key checks
        self._cancel = threading.Event()
        self._report.connect(self._on_report, Qt.QueuedConnection)
        # Laying an answer out again costs more the longer it gets: once per interval is enough.
        self._draw = QTimer(self)
        self._draw.setSingleShot(True)
        self._draw.setInterval(80)
        self._draw.timeout.connect(self._draw_answer)
        # The model on this computer leaves the memory after ten minutes without a question.
        self._idle = QTimer(self)
        self._idle.setInterval(60_000)
        self._idle.timeout.connect(self._rest)
        self._idle.start()
        # NVIDIA is not contacted at all while the answers come from this computer.
        if self._key and self._source == "nvidia":
            threading.Thread(target=self._find_models, args=(self._check, self._key), daemon=True).start()

    # ---- State shown by the window ----

    @Property(str, notify=sourceChanged)
    def source(self):
        """ "local": the model on this computer; "nvidia": the models NVIDIA hosts."""
        return self._source

    @Property(str, constant=True)
    def localProblem(self):
        """Why this computer cannot run its own model: "" | "missing" | "memory"."""
        return self._local.problem()

    @Property("QVariantMap", constant=True)
    def localModel(self):
        """What the window says about the model on this computer."""
        about = self._local.about
        return {"name": self._local.name, "by": str(about.get("by") or ""), "licence": str(about.get("licence") or ""),
                "ram": -(-about.get("ram", 0) // 1024) if isinstance(about.get("ram"), int) else 0}

    def _ready(self):
        return self._source == "local" or bool(self._key)

    def _store(self):
        try:
            store_settings(self._model, self._source)
        except OSError:
            pass

    @Slot(str, result=bool)
    def setSource(self, source):
        """Changes where the answers come from. False when this computer cannot run the model."""
        if source == self._source:
            return True
        if source not in ("local", "nvidia") or (source == "local" and self._local.problem()):
            return False
        self.newConversation()
        if source == "local" and self._checking:
            # A key that was being checked is dropped: what NVIDIA says of it no longer
            # counts, and no further model is asked.
            self._check += 1
            self._set_checking(False)
        self._source = source
        self._store()
        self.sourceChanged.emit()
        self.modelChanged.emit()
        if source == "local":
            self.warmUp()
        else:
            # The model leaves the memory, and NVIDIA is asked which models it has today.
            threading.Thread(target=self._local.stop, daemon=True).start()
            if self._key:
                threading.Thread(target=self._find_models, args=(self._check, self._key), daemon=True).start()
        return True

    @Slot()
    def warmUp(self):
        """Loads the model on this computer ahead of the first question."""
        if self._source == "local":
            threading.Thread(target=self._warm, daemon=True).start()

    def _warm(self):
        try:
            self._local.start()
        except Exception:  # the question that needs the model will say what is wrong
            pass

    def _rest(self):
        if self._busy:
            self._local.used = time.monotonic()  # an answer under way is use
        elif self._local.running():
            threading.Thread(target=self._local.rest, daemon=True).start()

    @Slot()
    def shutdown(self):
        """The window is closing: the model on this computer ends with it."""
        self._cancel.set()
        self._idle.stop()
        self._local.stop()

    @Property(bool, notify=hasKeyChanged)
    def hasKey(self):
        return bool(self._key)

    @Property(bool, notify=checkingKeyChanged)
    def checkingKey(self):
        return self._checking

    @Property(str, notify=modelChanged)
    def model(self):
        return self._model

    @Property(str, notify=modelChanged)
    def modelName(self):
        """The chosen model as the window names it."""
        if self._source == "local":
            return self._local.name
        return next((name for model, name, *notes in MODELS if model == self._model), self._model.rsplit("/", 1)[-1])

    @Property("QVariantList", notify=modelsChanged)
    def models(self):
        return [{"id": model, "name": name, "pt": pt, "en": en} for model, name, pt, en, extras in self._offered]

    @Property(bool, notify=busyChanged)
    def busy(self):
        return self._busy

    @Property(bool, notify=heavyChanged)
    def heavy(self):
        return self._heavy

    @Property(str, constant=True)
    def testModel(self):
        """The folder of a stand-in for the model on this computer, when a test names one; else ""."""
        return os.environ.get("DMOS_IA_LOCAL", "")

    @Property(str, constant=True)
    def testServer(self):
        """The stand-in server the app is talking to, when it is not NVIDIA's API."""
        return "" if API_URL == NVIDIA else API_URL

    def _set_busy(self, busy):
        if busy != self._busy:
            self._busy = busy
            self.busyChanged.emit()

    def _set_checking(self, checking):
        if checking != self._checking:
            self._checking = checking
            self.checkingKeyChanged.emit()

    def _set_heavy(self, heavy):
        if heavy != self._heavy:
            self._heavy = heavy
            self.heavyChanged.emit()

    # ---- API key ----

    @Slot(str)
    def saveKey(self, key):
        pasted, key = "".join(key.split()), clean_key(key)
        if not pasted:
            self.keyRejected.emit("empty")
        elif not key:
            # Not sent anywhere: it is the key of another service, or cannot be a key at all.
            self.keyRejected.emit("foreign" if pasted.isascii() and pasted.isprintable() else "invalid")
        elif not self._checking:
            self._check += 1
            self._set_checking(True)
            threading.Thread(target=self._check_key, args=(self._check, key, self._candidates()), daemon=True).start()

    def _candidates(self):
        """The chosen model, then the app's other ones: what to fall back on when a model is gone."""
        return [self._model] + [model for model, *rest in self._offered if model != self._model]

    def _check_key(self, check, key, models):
        """Asks for an answer one token long: only that shows whether NVIDIA accepts a key.

        The list of models is no test: it is the catalogue, given whatever the key can do, and
        the check goes on without it. A model that is gone, refused or unwell says nothing
        about the key either, so the next one is asked.
        """
        try:
            available = self._list_models(key, CATALOGUE_PATIENCE)
        except Exception:
            available = set()
        verdict, failed, started = None, set(), time.monotonic()
        try:
            for model in models:
                if check != self._check:
                    return  # no longer wanted: the key was forgotten, or this computer chosen
                if failed and time.monotonic() - started > KEY_PATIENCE * 1.5:
                    break  # someone is waiting for this: no further model is tried
                question = dict({"model": model, "max_tokens": 1, "stream": False,
                                 "messages": [{"role": "user", "content": "ok"}]}, **extras_for(model))
                try:
                    with call("/chat/completions", key, question, KEY_PATIENCE) as response:
                        response.read()
                except ApiError as error:
                    if error.status == 401:
                        raise
                    if error.status not in (400, 402, 422, 429):
                        failed.add("gone" if error.status in (404, 410) else "refused" if error.status == 403 else "unwell")
                        continue
                    # The key was recognised: what failed is the request, the credit or the pace.
                except NETWORK_ERRORS as error:
                    if not timed_out(error):
                        raise  # no connection at all: the same whatever the model
                    failed.add("silent")
                    continue
                verdict = ("key-ok", (key, available, model))
                break
            if verdict is None and "gone" in failed:
                # NVIDIA took the key and has none of these models for it. The key is kept:
                # the settings, where another model can be named, only open with one.
                verdict = ("key-ok", (key, available, models[0]))
            elif verdict is None:
                verdict = ("key-bad", "forbidden" if "refused" in failed else "service" if "unwell" in failed else "network")
        except ApiError:
            verdict = ("key-bad", "invalid")
        except NETWORK_ERRORS:
            verdict = ("key-bad", "network")
        except Exception as error:  # a worker thread must always report back
            verdict = ("key-bad", "check:%s: %s" % (type(error).__name__, error))
        self._report.emit(check, *verdict)

    @staticmethod
    def _list_models(key, patience=KEY_PATIENCE):
        with call("/models", key, None, patience) as response:
            listed = json.load(response)
        entries = listed.get("data") if isinstance(listed, dict) else None
        return {entry["id"] for entry in entries or [] if isinstance(entry, dict) and isinstance(entry.get("id"), str)}

    def _find_models(self, check, key):
        """In the background, finds out which models NVIDIA hosts today."""
        try:
            self._report.emit(check, "models", self._list_models(key))
        except Exception:  # the list is a convenience: without it the app offers its own
            pass

    def _use_models(self, available):
        """Keeps to the models that exist. A chosen model that is gone gives way to the best one left."""
        if not available:
            return
        self._available = available
        # None of them left: the list empties, and a model can still be named by hand.
        offered = [entry for entry in MODELS if entry[0] in available]
        if offered != self._offered:
            self._offered = offered
            self.modelsChanged.emit()
        if self._model not in available and offered:
            self._adopt(offered[0][0])

    def _adopt(self, model):
        """Moves to the model that answered, when the chosen one did not."""
        if model != self._model:
            self._model = model
            self._store()
            self.modelChanged.emit()

    @Slot()
    def forgetKey(self):
        self.newConversation()
        self._check += 1  # a check still under way must not bring the key back
        self._set_checking(False)
        try:
            KEY_FILE.unlink()
        except OSError:
            pass
        self._key = ""
        self.hasKeyChanged.emit()

    # ---- Conversation ----

    @Slot(str, result=bool)
    def setModel(self, model):
        """Changes the model. False when NVIDIA has no model of that name."""
        model = model.strip()
        if model == self._model:
            return True
        if not MODEL_ID.fullmatch(model) or (self._available and model not in self._available):
            return False
        # A different model answers differently: the conversation starts over.
        self.newConversation()
        self._model = model
        self._store()
        self.modelChanged.emit()
        return True

    @Slot()
    def newConversation(self):
        if self._busy:
            self._cancel.set()
            self._run += 1
            self._draw.stop()
            self._set_busy(False)
        self._messages = []
        self._sent_from = 0
        self._set_heavy(False)
        self.conversationCleared.emit()

    @Slot(str)
    def ask(self, question):
        question = question.strip()
        if not question or self._busy or not self._ready():
            return
        if not self._messages:
            # Written once per conversation: the model reads it again with every question.
            self._system = SYSTEM.replace("{today}", date.today().isoformat())
        self._messages.append({"role": "user", "content": question})
        self._partial = self._drawn = ""
        self._run += 1
        self._cancel = threading.Event()
        self._set_busy(True)
        self.answerStarted.emit()
        system = [{"role": "system", "content": self._system}]
        if self._source == "local":
            # The model is given the conversation from the same place as last time, and that
            # place only moves when what follows it has grown too long: what it has already
            # read is then still the beginning of what it is sent, and it reads only the rest.
            start = min(self._sent_from, len(self._messages) - 1)
            kept = recent(self._messages[start:], self._long())
            self._sent_from = len(self._messages) - len(kept)
            job = (self._run, self._cancel, "", ["local"], system + kept, self._local)
        else:
            job = (self._run, self._cancel, self._key, self._candidates(), system + self._messages)
        threading.Thread(target=self._answer, daemon=True, args=job).start()

    def _long(self):
        """How much reading makes a conversation long for the model that answers.

        For NVIDIA's models, characters. For the model on this computer, what weight() gives:
        prose, listings, code and logs all come to two units per token or more, so half of
        its context, at the least, is left for the instructions and the answer.
        """
        return self._local.context * 2 if self._source == "local" else HEAVY_CONVERSATION

    def _size(self):
        """How long the conversation is, in what _long() counts."""
        measure = weight if self._source == "local" else len
        return sum(measure(message["content"]) for message in self._messages)

    @Slot()
    def stop(self):
        if not self._busy:
            return
        self._cancel.set()
        self._run += 1  # anything the stopped run still reports is ignored
        self._draw_answer()
        self._keep_what_was_shown()
        self._set_busy(False)
        self.answerFinished.emit("stopped")

    def _keep_what_was_shown(self):
        """Ends the turn under way with the text the window shows, or without the question if there is none."""
        partial = self._partial.rstrip()
        if partial:
            self._messages.append({"role": "assistant", "content": partial})
        else:
            self._messages.pop()

    def _draw_answer(self):
        self._draw.stop()
        if self._partial != self._drawn:
            self._drawn = self._partial
            self.answerText.emit(render(self._partial))

    def _on_report(self, run, kind, payload):
        if kind in ("key-ok", "key-bad", "models"):
            if run != self._check:
                return
            if kind == "models":
                self._use_models(payload)
                return
            self._set_checking(False)
            if kind == "key-bad":
                self.keyRejected.emit(payload)
                return
            key, available, answered = payload
            try:
                store_key(key)
            except OSError as error:
                self.keyRejected.emit("storage:" + str(error))
                return
            self._key = key
            self._use_models(available)
            self._adopt(answered)
            self._store()  # NVIDIA is now this person's choice, on a computer that was only offered it too
            self.hasKeyChanged.emit()
        elif run != self._run:
            return
        elif kind == "model":
            self._adopt(payload)
        elif kind == "text":
            self._partial += payload
            if not self._draw.isActive():
                self._draw.start()
        elif kind == "status":
            self.answerStatus.emit(payload)
        elif kind == "done":
            self._draw_answer()
            self._keep_what_was_shown()
            self._set_heavy(self._size() > self._long())
            self._set_busy(False)
            self.answerFinished.emit(payload)
        elif kind == "error":
            self._draw_answer()
            self._messages.pop()
            self._set_busy(False)
            self.answerFailed.emit(*payload)

    # ---- Worker thread ----

    def _answer(self, run, cancel, key, models, messages, local=None):
        shown = False  # some of the answer has reached the window

        def report(kind, payload=None):
            nonlocal shown
            shown = shown or kind == "text"
            self._report.emit(run, kind, payload)

        try:
            chosen = models[0]
            if local is None:
                requests = requests_for(chosen, messages)

                def send(payload):
                    return call("/chat/completions", key, payload)
            else:
                report("status", "loading")
                local.start(cancel)
                wanted = local.about.get("request")
                requests = [dict({"model": "local", "messages": messages, "stream": True},
                                 **(wanted if isinstance(wanted, dict) else {}))]
                send = local.ask
            while True:
                if cancel.is_set():
                    return  # stopped while a request was failing: nothing more is sent
                try:
                    ending = self._stream(send, requests[0], cancel, report)
                    break
                except ApiError as error:
                    if shown:
                        raise  # asking again would write a second answer after the first
                    if error.status in (404, 410) and len(models) > 1:
                        models = models[1:]  # gone, or not for this account: the next one may be
                        requests = requests_for(models[0], messages)
                    elif error.status in (400, 422) and classify(error) == "request" and len(requests) > 1:
                        requests = requests[1:]  # perhaps a field this model does not take
                    else:
                        raise
            if ending is not None:  # None: stopped by the user, who has been answered already
                if models[0] != chosen:
                    report("model", models[0])
                report("done", ending)
        except LocalError as error:
            report("error", (error.code, str(error)))
        except ApiError as error:
            code = classify(error)
            # From the model on this computer only one failure is the conversation's doing.
            report("error", (code if local is None or code == "full" else "local", str(error)))
        except NETWORK_ERRORS as error:
            if local is not None:
                local.stop()  # it died or hung: the next question starts it afresh
            report("error", ("network" if local is None else "local", str(error)))
        except Exception as error:  # a worker thread must always report back
            report("error", ("other", "%s: %s" % (type(error).__name__, error)))

    @staticmethod
    def _stream(send, payload, cancel, report):
        """Streams one answer. Returns how it ended, as the window is told, or None when the user stopped it."""
        thoughts = Thoughts()
        pending = []
        flushed = time.monotonic()
        wrote = False
        reason = None

        def flush():
            nonlocal flushed
            if pending:
                report("text", "".join(pending))
                pending.clear()
            flushed = time.monotonic()

        def write(text):
            nonlocal wrote
            if not wrote and text.strip():  # blank lines ahead of the answer are not the answer
                wrote = True
                report("status", "writing")
            if wrote and text:
                pending.append(text)

        report("status", "thinking")
        with send(payload) as response:
            if response.status == 202:
                # NVIDIA took the request but has no answer yet, and holds it for later collection.
                raise ApiError(503, "the request was queued instead of answered")
            if response.headers.get_content_type() == "application/json":
                # Not a stream: the whole answer at once, or a failure sent as a success.
                said, reason = whole_answer(response.read(8_000_000))
                write(thoughts.answer(said))
            else:
                for raw in response:
                    if cancel.is_set():
                        return None
                    line = raw.decode("utf-8", "replace").strip()
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                    except ValueError:
                        continue
                    if not isinstance(chunk, dict):
                        continue
                    failure = stream_problem(chunk)
                    if failure:
                        # A failure that arrives inside an answer that had already started.
                        flush()
                        raise api_error(failure, data)
                    for choice in chunk.get("choices") or []:
                        if not isinstance(choice, dict):
                            continue
                        delta = choice.get("delta")
                        said = delta.get("content") if isinstance(delta, dict) else None
                        if isinstance(said, str):
                            write(thoughts.answer(said))
                            if pending and time.monotonic() - flushed > 0.05:
                                flush()
                        reason = choice.get("finish_reason") or reason
                else:
                    if reason is None:
                        # The connection closed without the API saying that the answer was over.
                        flush()
                        raise ConnectionError("the answer ended before it was complete")
        if cancel.is_set():
            return None
        write(thoughts.rest())
        flush()
        if reason == "content_filter":
            return "refused"
        if not wrote:
            # Thinking counts towards the length allowed, and can use it all up.
            return "spent" if reason == "length" else "empty"
        return "cut" if reason == "length" else ""


def main():
    # A crash leaves no copy of the memory on the disk: it would hold the key and the
    # conversation. The program that runs the model inherits this.
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    except (OSError, ValueError):
        pass
    # Ctrl+C in a terminal ends the app: Python's own handler never runs inside Qt's loop.
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    # Read before Qt sees the arguments: it takes the ones it knows for itself, and a
    # question may look like one of them.
    arguments = sys.argv[1:]
    question = os.environ.pop("DMOS_IA_ASK", "")
    if "--ask" in arguments[:-1]:
        question = arguments[arguments.index("--ask") + 1]

    app = QApplication(sys.argv[:1])
    app.setApplicationName("dmos-ia")
    # The same rule as the window: Portuguese by default, English in any other session.
    app.setApplicationDisplayName("DMOS IA" if QLocale().name().startswith("pt") else "DMOS AI")
    app.setDesktopFileName("org.dmos.ia")
    app.setWindowIcon(QIcon.fromTheme("dmos-ia"))

    backend = Backend()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("backend", backend)
    engine.rootContext().setContextProperty("firstQuestion", question)
    engine.load(QUrl.fromLocalFile(QML))
    if not engine.rootObjects():
        return 1
    app.aboutToQuit.connect(backend.shutdown)
    backend.warmUp()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
