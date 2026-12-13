"""The whole CUE integration: run the CLI, report findings, carry requirements.

A Spec is a CUE package directory (inside a module, so imports resolve) or a
single .cue file. Data is JSON unified at the package root: {"plan": {...}}
fills the package's `plan` field. Composition happens in CUE, never here.
"""
from __future__ import annotations

import json
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

FAILED, SATISFIED, NOT_EVALUATED = "failed", "satisfied", "not_evaluated"
BLOCKED = "Not evaluated: another value failed, and CUE does not evaluate what depends on a failed value."
INCOMPLETE = "Not evaluated: the document is incomplete."


@dataclass(frozen=True)
class Finding:
    status: str                 # failed | satisfied | not_evaluated
    path: str = ""              # CUE path ("" = the whole document)
    message: str = ""
    rule: str = ""              # a #rules name, a hidden field, or a requirement id
    assessment: Any = None      # an outside assessment, attached as data, never produced here
    requirement: bool = False   # a plain-English requirement: always not_evaluated, assessed outside Motif

    @property
    def pointer(self) -> str:   # JSON Pointer, for editors
        parts = re.findall(r'"(?:[^"\\]|\\.)*"|[^.]+', self.path)
        return "".join("/" + p.strip('"').replace("~", "~0").replace("/", "~1") for p in parts)

    def json(self) -> dict:
        return {**asdict(self), "pointer": self.pointer}


class CueError(Exception):
    def __init__(self, findings: list[Finding], stderr: str = ""):
        super().__init__("; ".join(f"{f.path}: {f.message}" if f.path else f.message for f in findings) or stderr)
        self.findings = findings


def load(path: str | Path, cue: str = "cue") -> Spec:
    path = Path(path).resolve()
    if not path.exists():
        raise FileNotFoundError(path)
    module = next((p for p in [path, *path.parents] if (p / "cue.mod").is_dir()), None)
    return Spec(path, module, cue)


@dataclass(frozen=True)
class Spec:
    path: Path
    module: Path | None = None
    cue: str = "cue"

    def run(self, *args: str, data: Any = None) -> tuple[str, str, int]:
        cwd = self.module or (self.path if self.path.is_dir() else self.path.parent)
        target = "./" + str(self.path.relative_to(cwd)) if self.path.is_dir() else str(self.path)
        extra = ["json:", "-"] if data is not None else []
        r = subprocess.run([self.cue, *args, target, *extra], cwd=cwd, capture_output=True, text=True,
                           input=None if data is None else json.dumps(data))
        return r.stdout, r.stderr, r.returncode

    def _export(self, expression: str | None, data: Any = None, out: str = "json") -> Any:
        stdout, stderr, code = self.run("export", "--out", out, *(["-e", expression] if expression else []), data=data)
        if code:
            raise CueError(findings(stderr), stderr)
        return json.loads(stdout) if out == "json" else stdout

    def export(self, expression: str | None = None, data: Any = None) -> Any:
        """The concrete value, defaults filled in, as JSON."""
        return self._export(expression, data)

    def render(self, expression: str, data: Any = None) -> str:
        """A text field, typically produced by CUE's text/template."""
        return self._export(expression, data, out="text")

    def schema(self, definition: str) -> dict:
        """JSON Schema of a definition: structure for an editor, never the contract."""
        stdout, stderr, code = self.run("def", "-e", definition, "--out", "jsonschema")
        if code:
            raise CueError(findings(stderr), stderr)
        return json.loads(stdout)

    def effective(self, definition: str, data: Any = None) -> dict:
        """The composed definition: raw CUE, plus a readable outline. A derived view, never edited.

        The outline lists fields in the order the document at `definition` in
        `data` writes them, as the editor's form does; fields it lacks follow,
        alphabetically (CUE's JSON Schema export gives no declaration order).
        """
        stdout, stderr, code = self.run("eval", "-e", definition)
        if code:
            raise CueError(findings(stderr), stderr)
        rules = self.rules(definition)
        readable = outline(self.schema(definition), _value(data, definition))
        if rules:
            readable += "\nRules (checked by CUE): " + ", ".join(rules) + "\n"
        return {"cue": stdout, "readable": readable, "rules": rules, "constituents": self.constituents()}

    def constituents(self) -> list[dict]:
        """The specification's own CUE and each package it imports, transitively, that resolves to local files.

        Each is `{"name", "cue"}`: the package (relative to the module) or import
        path, and its files' source. CUE's standard library is left out; an import
        whose source is not local (a registry module) is listed with empty `cue`.
        """
        root = self.module
        text = (root / "cue.mod" / "module.cue").read_text() if root else ""
        module = (re.search(r'module:\s*"([^"@]+)', text) or [None, None])[1]

        def resolve(path: str) -> Path | None:
            if module and (path == module or path.startswith(module + "/")):
                return root / path[len(module):].lstrip("/")
            return next((d for d in (root / "cue.mod" / s / path for s in ("pkg", "gen", "usr")) if d.is_dir()), None) if root else None

        own = self.path.relative_to(root) if root else Path(self.path.name)
        out, queue, seen = [], [(str(own), self.path)], {str(own)}
        while queue:
            name, where = queue.pop(0)
            files = [] if where is None else sorted(f for f in where.glob("*.cue") if not f.name.endswith("_test.cue")) \
                if where.is_dir() else [where]
            sources = [(f.name, f.read_text()) for f in files]
            out.append({"name": name, "cue": "\n".join(f"// {n}\n{t}" for n, t in sources)})
            for _, source in sources:
                for path in _imports(source):
                    if path not in seen and "." in path.split("/")[0]:  # not the standard library
                        seen.add(path)
                        queue.append((path, resolve(path)))
        return out

    def rules(self, expression: str) -> list[str]:
        """Names of the rules under `expression.#rules` (empty when it has none)."""
        try:
            return self._export(f"[for k, _ in ({expression}).#rules {{k}}]")
        except CueError:
            return []

    def validate(self, data: Any = None, partial: bool = False) -> list[Finding]:
        """Every failure CUE reports, and a status for each named rule of each root in `data`.

        A rule not reported as failed is satisfied only when nothing it may depend
        on failed; otherwise it is not evaluated, never silently absent.
        """
        _, stderr, _ = self.run("eval", "-E", f"-c={str(not partial).lower()}", data=data)
        failed = findings(stderr)
        blocking = any(not f.rule for f in failed)
        out = list(failed)
        for root in data if isinstance(data, dict) else ():
            for rule in self.rules(root):
                if any(f.rule == rule and f.path == root for f in failed):
                    continue
                status, message = (NOT_EVALUATED, BLOCKED) if blocking else (SATISFIED, "")
                if partial and not blocking:
                    try:
                        self._export(f"{root}.#rules.{rule}", data)
                    except CueError:
                        status, message = NOT_EVALUATED, INCOMPLETE
                out.append(Finding(status, root, message, rule))
        if blocking:
            out.append(Finding(NOT_EVALUATED, "", "Validation may be incomplete: constraints that depend on a "
                               "failed value were not evaluated. Fix the failures and check again."))
        return out

    def requirements(self, expression: str, data: Any = None, assessments: list[dict] = ()) -> list[Finding]:
        """Plain-English requirements at `expression`, each not evaluated, with any outside assessment attached."""
        try:
            found = self._export(expression, data)
        except CueError:
            # Any failure in the enclosing value, even an unrelated rule, makes CUE
            # export nothing under it. Report the specification's own requirements
            # and the data's, as written; a conflict between them is validate's to report.
            try:
                found = self._export(expression)
            except CueError:
                found = {}
            for id, text in _at(data, expression).items():
                found.setdefault(id, text)
        by_id = {a["requirement"]: a for a in assessments}
        return [Finding(NOT_EVALUATED, f'{expression}."{id}"', text, id, by_id.get(id), requirement=True)
                for id, text in found.items()]


_IMPORT = re.compile(r'^import\s*(?:\(([^)]*)\)|(\w+\s+)?("[^"]*"))', re.M)


def _imports(source: str) -> list[str]:
    """Import paths in a CUE file, without a version suffix or package qualifier."""
    specs = "".join((m[1] or "") + (m[3] or "") for m in _IMPORT.finditer(source))
    return [re.sub(r"@v\d+|:\w+$", "", p) for p in re.findall(r'"([^"]+)"', specs)]


def _value(data: Any, path: str) -> Any:
    """The value at a CUE path in plain JSON data, or None."""
    for part in re.findall(r'"(?:[^"\\]|\\.)*"|[^.]+', path):
        data = data.get(part.strip('"')) if isinstance(data, dict) else None
    return data


def _at(data: Any, path: str) -> dict:
    """The value at a CUE path in plain JSON data, when it is a map of texts; else empty."""
    data = _value(data, path)
    return {k: v for k, v in data.items() if isinstance(v, str)} if isinstance(data, dict) else {}


def _orders(data: Any, path: str = "", out: dict | None = None) -> dict[str, list[str]]:
    """Field order as a document writes it, by path without indices ("lines/sku" -> ...).

    Every object at one path, across all list items, shares one order: the union
    of their keys, first seen first. The editor's form orders fields the same way.
    """
    out = {} if out is None else out
    if isinstance(data, list):
        for item in data:
            _orders(item, path, out)
    elif isinstance(data, dict):
        keys = out.setdefault(path, [])
        for k, v in data.items():
            if k not in keys:
                keys.append(k)
            _orders(v, f"{path}/{k}" if path else k, out)
    return out


def fmt(source: str, cue: str = "cue") -> str:
    r = subprocess.run([cue, "fmt", "-"], input=source, capture_output=True, text=True)
    if r.returncode:
        raise CueError([Finding(FAILED, "", r.stderr.strip())], r.stderr)
    return r.stdout


_LINE = re.compile(r"(\S+): (.*?):?$")
_RULE = re.compile(r"\.#rules\.(\w+)(?:\.\d+)*$|(?:^|\.)(_\w+)(?:\.\d+)*$")
_BIG = re.compile(r"invalid value (\[.*\]|\{.*\}) \(")


def findings(stderr: str) -> list[Finding]:
    """CUE's error text as failed findings: one per path and message, cascades dropped."""
    found: list[Finding] = []
    for line in stderr.splitlines():
        m = _LINE.match(line)
        if not m or line.startswith(" ") or re.search(r"errors? in empty disjunction|error in call to", m[2]):
            continue  # position lines and CUE's own summaries of cascades
        path, message = m[1], _BIG.sub(lambda v: f"invalid {'list' if v[1][0] == '[' else 'struct'} (", m[2])
        rule = _RULE.search(path)
        f = Finding(FAILED, path[: rule.start()] if rule else path, message, (rule[1] or rule[2]) if rule else "")
        if f not in found:
            found.append(f)
    # A failed disjunction reports each alternative. Keep the alternative that got
    # furthest: drop "field not allowed" over a deeper failure, and discriminator
    # conflicts at a path whose parent has a failure of its own.
    def deeper(p):
        return any(g.path.startswith(p + ".") for g in found)

    def alternative(f):
        parent = f.path.rpartition(".")[0]
        siblings = [g for g in found if g.path == f.path and g.message.startswith("conflicting values")]
        return (not f.rule and len(siblings) > 1 and f in siblings
                and any(g not in siblings and (g.path == parent or g.path.startswith(parent + ".")) for g in found))
    return [f for f in found if not (f.message == "field not allowed" and deeper(f.path)) and not alternative(f)]


def outline(schema: dict, document: Any = None) -> str:
    """A readable outline of a JSON Schema: one line per field, nested by indentation.

    Fields follow their order in `document` (an instance, as written); the rest
    keep the schema's alphabetical order after them.
    """
    defs = schema.get("$defs", {})
    lines: list[str] = []
    orders = _orders(document)

    def resolve(s):
        s = dict(s)
        parts = s.pop("allOf", [])
        if "$ref" in s:
            parts = [defs.get(s.pop("$ref").rsplit("/", 1)[-1], {}), *parts]
        for part in map(resolve, parts):
            s = {**part, **s, "properties": {**part.get("properties", {}), **s.get("properties", {})},
                 "required": [*part.get("required", []), *s.get("required", [])]}
        return s

    def kind(s):
        if "$ref" in s:
            return s["$ref"].rsplit("/", 1)[-1]
        s = resolve(s)
        if "enum" in s:
            return "one of " + ", ".join(json.dumps(v) for v in s["enum"])
        if "const" in s:
            return json.dumps(s["const"])
        if "anyOf" in s or "oneOf" in s:
            return "either " + " | ".join(kind(a) for a in s.get("anyOf", s.get("oneOf")))
        t = s.get("type", "any")
        if t == "array":
            bounds = [f"at least {s['minItems']}" if "minItems" in s else "", f"at most {s['maxItems']}" if "maxItems" in s else "",
                      "unique" if s.get("uniqueItems") else ""]
            return "list of " + kind(s.get("items", {})) + "".join(f", {b}" for b in bounds if b)
        if t == "string":
            return "text" + (", non-empty" if s.get("minLength") else "") + (f", matching {s['pattern']}" if "pattern" in s else "")
        return {"object": "record", "integer": "whole number", "number": "number", "boolean": "yes/no"}.get(t, str(t))

    def walk(s, depth, seen, path=""):
        s = resolve(s)
        while s.get("type") == "array":
            s = resolve(s.get("items", {}))
        written = orders.get(path, [])
        properties = sorted(s.get("properties", {}).items(),
                            key=lambda p: written.index(p[0]) if p[0] in written else len(written))
        for name, sub in properties:
            req = " (required)" if name in s.get("required", []) else ""
            desc = f" - {resolve(sub)['description']}" if resolve(sub).get("description") else ""
            lines.append(f"{'  ' * depth}{name}: {kind(sub)}{req}{desc}")
            ref = sub.get("$ref") or sub.get("items", {}).get("$ref")
            if ref not in seen:
                walk(sub, depth + 1, seen | {ref} if ref else seen, f"{path}/{name}" if path else name)
        extra = s.get("additionalProperties")
        if isinstance(extra, dict) and not s.get("properties"):
            lines.append(f"{'  ' * depth}any name: {kind(extra)}")

    walk(schema, 0, frozenset())
    named = [f"{name}: {kind(resolve(d))}" for name, d in sorted(defs.items()) if not resolve(d).get("properties")]
    if named:
        lines += ["", "Where " + "; ".join(named)]
    return "\n".join(lines) + "\n"
