"""The example host: the application's side of the universal editor, standard library only.

It owns the documents (content/), says what each one offers, runs CUE through
Motif's Python package, and saves with its own authority (to saved/, so the
examples stay untouched). Both structured documents use the same generic code
below; only the DOCUMENTS table differs.

    uv run --project ../../python python server.py      # http://127.0.0.1:61060
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import motif

HERE = Path(__file__).parent
SAVED = HERE / "saved"

# What each document is: data only. `content` and `override` name top-level
# fields of the CUE package; the content file holds all of them.
DOCUMENTS = {
    "sample-plan": {"title": "Research plan (synthetic)", "spec": "specs/sample-plan", "file": "content/sample-plan.json",
                    "content": "plan", "override": "personal", "view": "view", "render": "markdown"},
    "sample-codebook": {"title": "Codebook (synthetic)", "spec": "specs/sample-codebook", "file": "content/sample-codebook.json",
                        "content": "codebook", "override": "personal", "view": "view", "render": "markdown"},
    "weekly-note": {"title": "Weekly note (plain Markdown)", "file": "content/weekly-note.md"},
}


def stored(id):
    d = DOCUMENTS[id]
    path = SAVED / Path(d["file"]).name if (SAVED / Path(d["file"]).name).exists() else HERE / d["file"]
    return path.read_text() if "spec" not in d else json.loads(path.read_text())


def with_draft(id, draft):
    """The stored data with the editor's draft applied: content and presentation override."""
    d, data = DOCUMENTS[id], stored(id)
    if "content" in draft:
        data[d["content"]] = draft["content"]
    if "presentation" in draft:
        data[d["override"]] = draft["presentation"]
    return data


def check(id, data):
    d = DOCUMENTS[id]
    if "spec" not in d:
        return []
    spec = motif.load(HERE / d["spec"])
    found = spec.validate(data) + spec.requirements(f"{d['content']}.requirements", data)
    return [f.json() for f in found]


def load(id):
    d = DOCUMENTS[id]
    if "spec" not in d:
        return {"title": d["title"], "source": stored(id)}
    spec, data = motif.load(HERE / d["spec"]), stored(id)
    effective = spec.effective(d["content"], data)
    return {
        "title": d["title"],
        "content": {"value": data[d["content"]], "schema": spec.schema(d["content"]), "pointer": "/" + d["content"]},
        "presentation": {"value": spec.export(d["view"], data), "defaults": spec.export(d["view"], {**data, d["override"]: {}}),
                         "schema": spec.schema(d["view"]), "pointer": "/" + d["view"]},
        "specification": {k: effective[k] for k in ("readable", "cue", "constituents")},
        "findings": check(id, data),
    }


def render(id, data):
    try:
        return {"markdown": motif.load(HERE / DOCUMENTS[id]["spec"]).render(DOCUMENTS[id]["render"], data)}
    except motif.CueError as error:
        return {"markdown": "> The document cannot be rendered until its failures are fixed:\n>\n"
                + "\n".join(f"> - `{f.pointer}` {f.message}" for f in error.findings)}


def save(id, draft):
    """The host's authorized save. Here: a copy under saved/, never the original."""
    d = DOCUMENTS[id]
    SAVED.mkdir(exist_ok=True)
    out = SAVED / Path(d["file"]).name
    out.write_text(draft.get("source", stored(id)) if "spec" not in d else json.dumps(with_draft(id, draft), indent=2))
    return {"status": f"Saved to {out.relative_to(HERE)}"}


class Handler(BaseHTTPRequestHandler):
    def send(self, body, code=200):
        raw = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        url = urlparse(self.path)
        id = parse_qs(url.query).get("id", [""])[0]
        if url.path == "/api/documents":
            return self.send([{"id": k, "title": d["title"], "render": "render" in d,
                               "context": "spec" in d and "context" in stored(k)}
                              for k, d in DOCUMENTS.items()])
        if url.path == "/api/load" and id in DOCUMENTS:
            return self.send(load(id))
        if url.path == "/api/context" and id in DOCUMENTS and "spec" in DOCUMENTS[id]:
            return self.send(stored(id).get("context", {}))
        self.send({"error": "not found"}, 404)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
        id, draft = body.get("id"), body.get("draft", {})
        if id not in DOCUMENTS:
            return self.send({"error": "not found"}, 404)
        if self.path == "/api/check":
            return self.send(check(id, with_draft(id, draft)))
        if self.path == "/api/render":
            return self.send(render(id, with_draft(id, draft)))
        if self.path == "/api/save":
            return self.send(save(id, draft))
        self.send({"error": "not found"}, 404)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 61060
    print(f"example host on http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
