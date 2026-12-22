#!/usr/bin/env python3
"""Starts llama.cpp's server with a model, the way DMOS IA does, and asks it one thing.

    check_local_ai.py LLAMA-SERVER MODEL.gguf MODEL.json

The build runs it on what it is about to put on the ISO. It fails when the server does not
start, does not load the model, or says nothing. No port is opened and nothing leaves the machine.
"""
import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

program, model, description = sys.argv[1:4]
with open(description, encoding="utf-8") as handle:
    about = json.load(handle)
if os.path.getsize(model) != about["size"]:
    sys.exit("%s has %d bytes, not the %d that model.json says" % (model, os.path.getsize(model), about["size"]))
place = tempfile.mkdtemp(prefix="dmos-ia-check-")
path = os.path.join(place, "llama.sock")


class Connection(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(path)


def ask(method, where, body=None):
    connection = Connection("localhost", timeout=120)
    try:
        connection.request(method, where, None if body is None else json.dumps(body), {"Content-Type": "application/json"})
        answer = connection.getresponse()
        return answer.status, answer.read()
    finally:
        connection.close()


command = [program, "-m", model, "--host", path, "--alias", "local", "--no-ui", "--no-slots", "--offline",
           "-np", "1", "-c", str(about.get("context", 4096)), "-t", "4", "--cache-ram", "0"] + [str(word) for word in about.get("arguments", [])]
environment = {name: value for name, value in os.environ.items() if not name.startswith(("LLAMA_", "GGML_"))}
with open(os.path.join(place, "llama.log"), "wb") as log:
    server = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, cwd="/", env=environment)
try:
    started = time.monotonic()
    while True:
        try:
            if ask("GET", "/health")[0] == 200:
                break
        except OSError:
            pass
        if server.poll() is not None or time.monotonic() - started > 240:
            with open(os.path.join(place, "llama.log"), errors="replace") as log:
                sys.exit("llama.cpp's server did not load the model:\n" + log.read()[-3000:])
        time.sleep(0.2)
    status, body = ask("POST", "/v1/chat/completions", dict(
        {"model": "local", "max_tokens": 24, "messages": [{"role": "user", "content": "Diz apenas: bom dia"}]}, **about.get("request", {})))
    said = json.loads(body)["choices"][0]["message"]["content"].strip() if status == 200 else ""
    if not said:
        sys.exit("the model said nothing (HTTP %d): %s" % (status, body[:500]))
    print("local AI: %s loaded in %.1f s and says: %s" % (about["name"], time.monotonic() - started, " ".join(said.split())[:60]))
finally:
    server.kill()
    server.wait()
    shutil.rmtree(place, ignore_errors=True)
