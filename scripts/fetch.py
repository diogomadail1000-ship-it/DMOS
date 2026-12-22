#!/usr/bin/env python3
"""Downloads a file and checks its SHA-256; carries on from a download that was cut short.

    fetch.py URL SHA256 DESTINATION

The build uses it for what is too big for the repository, such as the model that DMOS IA runs
on the computer. Only a file with the expected hash is ever left at the destination.
"""
import hashlib
import os
import sys
import urllib.request

url, wanted, destination = sys.argv[1:4]


def digest(path):
    sha = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


if os.path.exists(destination) and digest(destination) == wanted:
    print("already there:", destination)
    sys.exit(0)
os.makedirs(os.path.dirname(destination), exist_ok=True)
partial = destination + ".part"
for attempt in range(8):
    have = os.path.getsize(partial) if os.path.exists(partial) else 0
    request = urllib.request.Request(url, headers={"User-Agent": "dmos-build", "Range": "bytes=%d-" % have})
    try:
        with urllib.request.urlopen(request, timeout=60) as answer, open(partial, "ab" if answer.status == 206 else "wb") as out:
            for block in iter(lambda: answer.read(1 << 20), b""):
                out.write(block)
            if answer.length:  # the connection closed early without an error: ask for the rest
                raise OSError("connection closed with %d bytes still to come" % answer.length)
        break
    except Exception as error:  # a dropped connection: carry on from where it stopped
        if getattr(error, "code", None) == 416:
            break  # nothing left to ask for
        print("attempt %d: %s" % (attempt + 1, error), flush=True)
else:
    sys.exit("could not download " + url)
found = digest(partial)
if found != wanted:
    os.remove(partial)
    sys.exit("SHA-256 of %s is %s, not %s" % (url, found, wanted))
os.replace(partial, destination)
print("fetched: %s (%d bytes)" % (destination, os.path.getsize(destination)))
