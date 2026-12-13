"""Registries: scoped environments associating names with values, information and associations.

R(name) = (value, information), plus associations. A registry is callable at
the definition and returns the function unchanged; it registers non-callables
too. Everything declared that lifts to Information is information about the
value (effects, input, output, preserves, ...); a declaration that is itself a
native object (describe, transform, ...) is associated with it; a malformed
declaration raises. An application adds a declaration by using it: the
foundation keeps no list.

Composition has no implicit overrides. An entry's effective information is
signature ∧ scope ∧ declared ∧ discovered: unification, so a conflict is ⊥
and is refused when used, never resolved by precedence. Associations are a
disjoint union of the scope's and the entry's: an overlap raises. A scope's
conventions (its information and associations) apply to the entries registered
in it, not to those of its bases or of registries derived from it. Discovery
reads a `<name>.cue` beside the function's module (or in the registry's
directory) once, at registration.

Registries are append-only and never shadow. A registry may have several
bases (`bases=(ideas, requests)`), which assembles independent namespaces:
`namespace.name` names a base's entry exactly, and an unqualified name resolves
when one entry answers to it (two bases defining it make it ambiguous, an
error, never a precedence). A name has one meaning along a registry's lineage
(its ancestors and every registry derived from it), whichever is extended
first; siblings, which share a descendant but not a line, never see each
other and may reuse a name. A callable has one meaning in every registry that
can reach it, siblings included, because its registration carries its effects.
Names, of entries and of registries, contain no dot.
"""

from __future__ import annotations

import inspect
import sys
import typing
import weakref
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .information import Information, Result, Unrepresentable, represent

_NOTHING = object()


@dataclass(frozen=True)
class Entry:
    """One registration: the value, information about it, native Python associated with it."""

    name: str
    value: Any
    information: Information | None
    associations: Mapping[str, Any]
    scope: Registry
    discovered: Information | None = None   # a snapshot of the discovered file

    @property
    def qualified(self) -> str:
        return f"{self.scope.name}.{self.name}"


class Registry:
    """A scoped, callable environment: `@reg`, `@reg(effects={...})`, `reg.register(name, value)`."""

    def __init__(self, name: str, *, information: Any = None, bases: tuple[Registry, ...] = (),
                 directory: str | Path | None = None, **conventions: Any) -> None:
        if "." in name:
            raise ValueError(f"{name!r}: a registry name has no dot ('.' qualifies names).")
        self.name, self.bases = name, tuple(bases)
        self.directory = None if directory is None else Path(directory)
        self.shared, self.associations = _split(information, conventions)  # every entry's
        self._entries: dict[str, Entry] = {}
        self._by_function: dict[Any, Entry] = {}
        self._derived: weakref.WeakSet[Registry] = weakref.WeakSet()
        ancestors = self._ancestors()
        named: dict[str, Registry] = {}
        for r in ancestors:
            if named.setdefault(r.name, r) is not r:
                raise ValueError(f"Two registries named {r.name!r} among the bases of {name!r}.")
        owners: dict[Any, Entry] = {}
        for r in ancestors:
            for function, entry in r._by_function.items():
                if owners.setdefault(function, entry) is not entry:
                    raise KeyError(f"{function!r} is registered as both {owners[function].qualified!r} and "
                                   f"{entry.qualified!r}: one callable, one meaning.")
        for base in self.bases:
            base._derived.add(self)

    def __call__(self, value: Any = _NOTHING, /, *, name: str | None = None, **declared: Any) -> Any:
        if value is _NOTHING:
            return lambda v: self(v, name=name, **declared)
        return self.register(name or value.__name__, value, **declared)

    def register(self, name: str, value: Any, /, *, information: Any = None, **declared: Any) -> Any:
        """Associate `name` with `value` and what is declared about it; returns `value` unchanged."""
        if "." in name:
            raise ValueError(f"{name!r}: a registered name has no dot ('.' qualifies names).")
        holder = next((r for r in self._lineage() if name in r._entries), None)
        if holder is not None:
            raise KeyError(f"{name!r} is already registered in {holder.name!r}, in the lineage of "
                           f"{self.name!r}; no shadowing.")
        same = next((r._by_function[value] for r in self._family() if callable(value) and value in r._by_function),
                    None)
        if same is not None:
            raise KeyError(f"{value!r} is already registered as {same.qualified!r}: "
                           "one callable, one meaning; register a wrapper for a second meaning.")
        known, associations = _split(information, declared)
        overlap = set(associations) & set(self.associations)
        if overlap:
            raise TypeError(f"{sorted(overlap)} already associated by the scope {self.name!r}.")
        entry = Entry(name, value, known, MappingProxyType({**self.associations, **associations}), self,
                      self._discover(name, value))
        self._entries[name] = entry
        if callable(value):
            self._by_function[value] = entry
        return value

    def _ancestors(self) -> list[Registry]:
        """This registry and its bases, transitively, each once."""
        found: list[Registry] = []
        stack = [self]
        while stack:
            current = stack.pop()
            if all(current is not r for r in found):
                found.append(current)
                stack.extend(reversed(current.bases))
        return found

    def _descendants(self) -> list[Registry]:
        """This registry and every registry derived from it, transitively."""
        found: list[Registry] = []
        stack = [self]
        while stack:
            current = stack.pop()
            if all(current is not r for r in found):
                found.append(current)
                stack.extend(current._derived)
        return found

    def _lineage(self) -> list[Registry]:
        """Where a name must not be registered twice: ancestors and descendants. Siblings,
        which share a descendant but not a line, never see each other's names."""
        return self._ancestors() + self._descendants()[1:]

    def _family(self) -> list[Registry]:
        """Where a callable must not be registered twice: every ancestor of every descendant,
        so that each registry that can reach a callable finds one meaning (one set of effects)."""
        return [a for d in self._descendants() for a in d._ancestors()]

    # Lookup: own names, then the bases'; `namespace.name` names a base's entry exactly

    def get(self, name: str) -> Any:
        """What `name` denotes; `ref(registry, name)` defers it."""
        return self.entry(name).value

    def entry(self, name: str) -> Entry:
        """The one entry `name` denotes. An unqualified name found in two bases is ambiguous and
        raises, naming the qualified alternatives; a qualified name is never ambiguous."""
        if name in self._entries:
            return self._entries[name]
        namespace, dot, local = name.partition(".")
        if dot:
            scope = next((r for r in self._ancestors() if r.name == namespace), None)
            if scope is not None and local in scope._entries:
                return scope._entries[local]
            raise LookupError(f"{name!r} is not registered in {self.name!r}.")
        found = {id(e): e for e in (r._entries[name] for r in self._ancestors() if name in r._entries)}
        if len(found) > 1:
            raise LookupError(f"{name!r} is ambiguous in {self.name!r}: "
                              + ", ".join(sorted(e.qualified for e in found.values())) + ".")
        if found:
            return next(iter(found.values()))
        raise LookupError(f"{name!r} is not registered in {self.name!r}.")

    def entry_for(self, function: Any) -> Entry | None:
        """The registration of a callable, unique across the bases by construction."""
        return next((r._by_function[function] for r in self._ancestors() if function in r._by_function), None)

    def __contains__(self, name: str) -> bool:
        """Registered and visible here (an ambiguous name exists; looking it up raises)."""
        namespace, dot, local = name.partition(".")
        return any(name in r._entries or (dot and r.name == namespace and local in r._entries)
                   for r in self._ancestors())

    def __iter__(self) -> Iterator[str]:
        """Own names as registered; the bases' names qualified, each once."""
        yield from self._entries
        for r in self._ancestors()[1:]:
            for entry in r._entries.values():
                yield entry.qualified

    # Information

    def information(self, name: str) -> Information:
        """signature ∧ scope ∧ declared ∧ discovered; nothing here runs CUE."""
        return effective(self.entry(name))

    def _discover(self, name: str, value: Any) -> Information | None:
        module = sys.modules.get(getattr(value, "__module__", "") or "")
        folder = Path(module.__file__).parent if callable(value) and getattr(module, "__file__", None) else self.directory
        candidate = folder / f"{name}.cue" if folder else None
        return Information.load(candidate) if candidate is not None and candidate.is_file() else None


def _split(information: Any, declared: Mapping[str, Any]) -> tuple[Information | None, dict]:
    """Information about the value, and native objects associated with it. A declaration is
    native only when it is itself a native object; one that holds a native object is malformed."""
    known, associations = {}, {}
    for key, value in declared.items():
        try:
            known[key] = Information(value)
        except Unrepresentable as error:
            if error.value is not value:
                raise TypeError(f"{key}= is malformed: {error}") from None
            associations[key] = value
    parts = ([] if information is None else [Information(information)]) + ([Information(known)] if known else [])
    return (None if not parts else parts[0] if len(parts) == 1 else parts[0] & parts[1]), associations


def effective(entry: Entry) -> Information:
    parts = []
    if callable(entry.value):
        doc = inspect.getdoc(entry.value)
        parts += [signature(entry.value), Information(name=entry.qualified)]
        if doc:
            parts.append(Information.cue("{description: *d | string}", d=doc.split("\n\n")[0]))
    parts += [p for p in (entry.scope.shared, entry.information, entry.discovered) if p is not None]
    return Information(*parts)


def signature(function: Callable) -> Information:
    """A function's calling convention as a constraint on values: `{input: {...}, output: ...}`.
    A native annotation (DataFrame, Connection) constrains nothing CUE can see: ⊤. The strings
    in `Annotated[T, "..."]` describe a parameter (`input_descriptions`) or the result
    (`output_description`), as defaults a declaration may replace, so an interface (a
    command line, a form) can be derived from the information alone."""
    try:
        hints = typing.get_type_hints(function, include_extras=True)
    except Exception:
        hints = {}   # annotations Python itself cannot resolve
    fields: dict[str, Any] = {}
    described: dict[str, Any] = {}
    for p in inspect.signature(function).parameters.values():
        if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
            continue
        kind = _lift_or_top(hints.get(p.name, Any))
        default = None if p.default is p.empty else represent(p.default)
        if default is not None:
            kind = Information.cue("*d | k", d=default, k=kind)
        fields[p.name] = kind
        if (text := _description(hints.get(p.name))) is not None:
            described[p.name] = text
    returned = hints.get("return", Any)
    parts = [Information(input=fields, output=_lift_or_top(Any if returned is Result else returned))]
    if described:
        parts.append(Information(input_descriptions=described))
    if (text := _description(returned)) is not None:
        parts.append(Information(output_description=text))
    return Information(*parts)


def _description(annotation: Any) -> Information | None:
    """The strings of an `Annotated[...]`, joined, as an overridable default; None if none."""
    if typing.get_origin(annotation) is not typing.Annotated:
        return None
    texts = [m for m in typing.get_args(annotation)[1:] if isinstance(m, str)]
    return Information.cue("*d | string", d=" ".join(texts)) if texts else None


def _lift_or_top(annotation: Any) -> Information:
    try:
        return Information(annotation)
    except Unrepresentable:
        return Information()
