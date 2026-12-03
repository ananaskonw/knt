import base64
import json
import os
import re
import time
import urllib.request
import urllib.error


class McpClient:
    def __init__(self, url="http://127.0.0.1:25580/mcp", cfg_path="run/config/mcpbridge.cfg"):
        self.url = url
        self.token = self._load_token(cfg_path)
        self._id = 0

    def _load_token(self, cfg_path):
        if not os.path.exists(cfg_path):
            return ""
        text = open(cfg_path, "r", encoding="utf-8").read()
        m = re.search(r"S:token=([^\s]+)", text)
        if not m:
            return ""
        tok = m.group(1).strip()
        return "" if tok == "none" else tok

    def call(self, name, args=None, timeout=180, retries=2):
        self._id += 1
        payload = {
            "jsonrpc": "2.0",
            "id": self._id,
            "method": "tools/call",
            "params": {"name": name, "arguments": args or {}},
        }
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        body = json.dumps(payload).encode("utf-8")

        last_err = None
        for attempt in range(retries + 1):
            try:
                req = urllib.request.Request(self.url, data=body, headers=headers)
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                if "error" in data:
                    raise RuntimeError(f"JSON-RPC error on {name}: {data['error']}")
                res = data["result"]
                texts = [c["text"] for c in res.get("content", []) if c.get("type") == "text"]
                images = [c for c in res.get("content", []) if c.get("type") == "image"]
                text = "\n".join(texts)
                if res.get("isError"):
                    raise RuntimeError(f"Tool error on {name}: {text}")
                return text, images
            except (urllib.error.URLError, TimeoutError, ConnectionResetError) as e:
                last_err = e
                if attempt < retries:
                    time.sleep(1.5 * (attempt + 1))
                else:
                    raise
        raise last_err

    def batch(self, steps, stop_on_error=True, timeout=240):
        return self.call("batch", {"steps": steps, "stop_on_error": stop_on_error}, timeout=timeout)

    def detail(self, origin, ops, materials=None, target="littletiles", grid=16, edit=False,
               dry_run=False, preview=None, parts=None, vars_=None, clear=False, mode=None, timeout=240):
        args = {
            "origin": list(origin),
            "target": target,
            "grid": grid,
            "ops": ops,
        }
        if materials:
            args["materials"] = materials
        if edit:
            args["edit"] = True
        if dry_run:
            args["dry_run"] = True
        if preview:
            args["preview"] = preview
        if parts:
            args["parts"] = parts
        if vars_:
            args["vars"] = vars_
        if clear:
            args["clear"] = True
        if mode:
            args["mode"] = mode
        return self.call("detail_build", args, timeout=timeout)

    def save_images(self, images, out_dir, prefix):
        os.makedirs(out_dir, exist_ok=True)
        paths = []
        for idx, img in enumerate(images):
            data = base64.b64decode(img["data"])
            ext = "png" if "png" in img.get("mimeType", "png") else "jpg"
            path = os.path.join(out_dir, f"{prefix}_{idx}.{ext}")
            with open(path, "wb") as f:
                f.write(data)
            paths.append(path)
        return paths
