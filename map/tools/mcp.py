#!/usr/bin/env python3
"""Small client for MCP Bridge (JSON-RPC over HTTP).

Library:  from mcp import call, batch
CLI:      mcp.py <tool> ['<json args>'] [--out prefix]     images are written to <prefix>_N.jpg/png
          mcp.py --list [query]                             tool names (and schema for one exact name)
Environment: MCP_URL (default http://127.0.0.1:25580/mcp), MCP_TOKEN (default none).
"""
import base64
import http.client
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request

URL = os.environ.get("MCP_URL", "http://127.0.0.1:25580/mcp")
TOKEN = os.environ.get("MCP_TOKEN", "none")
# The game is restarted now and then (tools/watchdog.py does it when its memory runs full). A call that finds the
# bridge gone waits for it to come back and is sent again, so a build script simply pauses. game.py turns this off.
RETRY = os.environ.get("MCP_NO_RETRY") is None
RETRY_SECONDS = 900


class McpError(RuntimeError):
    pass


_next_id = 0


def rpc(method, params=None, timeout=1800):
    global _next_id
    _next_id += 1
    body = json.dumps({"jsonrpc": "2.0", "id": _next_id, "method": method, "params": params or {}}).encode("utf-8")
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json", "Accept": "application/json"})
    if TOKEN and TOKEN != "none":
        req.add_header("Authorization", "Bearer " + TOKEN)
    waited = 0
    while True:
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = json.loads(r.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            raise McpError("HTTP %s: %s" % (e.code, e.read().decode("utf-8", "replace")[:500]))
        except socket.timeout:
            raise
        except (urllib.error.URLError, ConnectionError, http.client.HTTPException) as e:
            if not RETRY or waited >= RETRY_SECONDS:
                raise
            sys.stderr.write("bridge not answering (%s): waiting for the game\n" % (getattr(e, "reason", e),))
            time.sleep(10)
            waited += 10
            while health() is None and waited < RETRY_SECONDS:
                time.sleep(5)
                waited += 5
            time.sleep(3)
    if "error" in data:
        raise McpError(json.dumps(data["error"])[:2000])
    return data.get("result")


def _save_images(images, prefix):
    paths = []
    for i, (mime, raw) in enumerate(images):
        ext = "png" if "png" in mime else "jpg"
        path = "%s_%d.%s" % (prefix, i, ext) if len(images) > 1 else "%s.%s" % (prefix, ext)
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "wb") as f:
            f.write(raw)
        paths.append(path)
    return paths


def call(tool, args=None, out=None, check=True, timeout=1800, raw=False):
    """Calls one tool. Returns the text result (parsed as JSON when possible).
    out = file prefix for returned images; the list of written paths is appended as result["_images"] when the result is a dict."""
    res = rpc("tools/call", {"name": tool, "arguments": args or {}}, timeout=timeout)
    texts, images = [], []
    for c in res.get("content", []):
        if c.get("type") == "text":
            texts.append(c.get("text", ""))
        elif c.get("type") == "image":
            images.append((c.get("mimeType", "image/png"), base64.b64decode(c["data"])))
    text = "\n".join(texts)
    if res.get("isError") and check:
        raise McpError("%s: %s" % (tool, text[:3000]))
    paths = _save_images(images, out) if (out and images) else []
    if raw:
        return text, paths
    try:
        val = json.loads(texts[0]) if texts else None
    except ValueError:
        val = text
    if isinstance(val, dict):
        if len(texts) > 1:
            val["_notes"] = texts[1:]
        if paths:
            val["_images"] = paths
    elif paths:
        val = {"text": val, "_images": paths}
    return val


def batch(steps, stop_on_error=True, timeout=1800):
    """steps = [(tool, args), ...]; one HTTP request."""
    return call("batch", {"steps": [{"tool": t, "args": a} for t, a in steps], "stop_on_error": stop_on_error}, timeout=timeout)


def health(timeout=5):
    try:
        with urllib.request.urlopen(URL.rsplit("/", 1)[0] + "/health", timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--health":
        print(json.dumps(health()))
        return 0
    if argv[0] == "--list":
        tools = rpc("tools/list")["tools"]
        q = argv[1] if len(argv) > 1 else None
        for t in tools:
            if q and t["name"] == q:
                print(t["description"])
                print(json.dumps(t.get("inputSchema"), indent=1))
                return 0
        for t in tools:
            if not q or q in t["name"]:
                print(t["name"])
        return 0
    tool = argv[0]
    args, out = {}, None
    rest = argv[1:]
    while rest:
        a = rest.pop(0)
        if a == "--out":
            out = rest.pop(0)
        elif a.startswith("@"):
            with open(a[1:]) as f:
                args = json.load(f)
        else:
            args = json.loads(a)
    text, paths = call(tool, args, out=out, raw=True, check=False)
    print(text)
    for p in paths:
        print("image:", p)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
