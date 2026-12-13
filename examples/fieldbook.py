"""Fieldbook on Motif's core: a codebook-described dataset, restricted, selected, estimated.

Shapes follow fieldbook.library.semantics.data (Variable, Codebook, restrict,
project) and runtime.provenance (implementation digests, input fingerprints).
The functions are ordinary pandas; meaning attaches by registration.
"""

import hashlib
import inspect
import math
from dataclasses import dataclass

import pandas as pd
from annotated_types import Ge

from motif.core import Information, Registry, Result, Runtime, bind, forget, preserve, ref


@dataclass(frozen=True)
class Variable:
    name: str
    definition: str
    unit: str = ""
    construction: str = ""
    limitation: str = ""


@dataclass(frozen=True)
class Codebook:
    population: str
    grain: str
    key: str
    variables: tuple[Variable, ...]


def codebook(book: Codebook) -> Information:
    """How Fieldbook speaks about a table: an ordinary function from its codebook."""
    return Information(population=book.population, grain=book.grain, key=book.key,
                       variables={v.name: {"definition": v.definition, "unit": v.unit} for v in book.variables})


def observe(value):
    """What can be read off a native value (α): a table's size and columns."""
    if isinstance(value, pd.DataFrame):
        return Information(rows=len(value), columns=sorted(map(str, value.columns)))
    return None


def provenance(name, value, arguments):
    """Fieldbook's describer: the implementation that ran and fingerprints of its inputs."""
    found = data.get(name.split(".", 1)[1]) if name.startswith("fieldbook.") else None
    source = inspect.getsource(found) if callable(found) else name
    inputs = {k: _fingerprint(v) for k, v in arguments.items()}
    return {"provenance": {name: {"implementation": hashlib.sha256(source.encode()).hexdigest()[:12],
                                  "inputs": inputs}}}


def _fingerprint(v):
    if isinstance(v, pd.DataFrame):
        return "frame:" + hashlib.sha256(pd.util.hash_pandas_object(v, index=True).values.tobytes()).hexdigest()[:12]
    return "value:" + hashlib.sha256(repr(v).encode()).hexdigest()[:12]


# Two scopes: the data, and the steps, whose convention is that provenance survives each one
# and that a step's subject is its `data`.

sources = Registry("sources")
data = Registry("fieldbook", bases=(sources,), preserves={"provenance"}, subject="data")


def _restricted(i, a):
    """Rows are forgotten; the population narrows, in words."""
    return forget(i["data"], "rows", "population") & {
        "population": Information.cue('"\\(p); \\(d)"', p=i["data"]["population"], d=a["description"])}


@data(effects=(), transform=_restricted)
def restrict(data: pd.DataFrame, condition: str, description: str) -> pd.DataFrame:
    """Keep the rows satisfying `condition`: a narrower population, described in words."""
    return data.query(condition)


def _selected(i, a):
    """Same rows and population; only the selected variables keep their definitions."""
    return preserve(i["data"], "population", "grain", "key", "rows") & {
        "variables": {name: i["data"]["variables"][name] for name in a["variables"]}}


@data(effects=(), transform=_selected)
def select(data: pd.DataFrame, variables: tuple[str, ...]) -> pd.DataFrame:
    """Keep only the named variables."""
    return data[list(variables)]


@data(effects=(),
      input_information={"data": {"grain": "project", "rows": Ge(30)}},   # a scientific requirement
      transform=lambda i, a: preserve(i["data"], "population", "grain") & {
          "estimand": f"difference in mean {a['outcome']} by {a['treatment']}"})
def estimate(data: pd.DataFrame, outcome: str, treatment: str) -> dict:
    """Difference in means with a Welch standard error."""
    treated, control = data[data[treatment] == 1][outcome], data[data[treatment] == 0][outcome]
    se = math.sqrt(treated.var() / len(treated) + control.var() / len(control))
    value = {"estimate": round(float(treated.mean() - control.mean()), 4), "se": round(se, 4)}
    return Result(value, Information(n=len(data), n_treated=len(treated), converged=True))


# Data: registered with its supplied meaning.

CODEBOOK = Codebook(
    population="US utility-scale solar projects, 2010-2024", grain="project", key="project_id",
    variables=(Variable("project_id", "EIA plant identifier"),
               Variable("status", "Operating status as of the last filing"),
               Variable("capacity_mw", "Nameplate capacity", unit="MW"),
               Variable("treated", "In an interconnection queue reformed under Order 2023"),
               Variable("cost", "Interconnection cost per kW", unit="USD/kW",
                        limitation="Missing for withdrawn projects")))


def projects_frame(n=120) -> pd.DataFrame:
    rows = [{"project_id": i, "status": "operating" if i % 3 else "withdrawn",
             "capacity_mw": 20 + i % 50, "treated": i % 2, "cost": 100 + 7 * (i % 2) + (i % 5)}
            for i in range(n)]
    return pd.DataFrame(rows)


sources.register("projects", projects_frame(), information=codebook(CODEBOOK))
sources.register("codebook", CODEBOOK)   # a non-executable document: the codebook itself


def pipeline():
    projects = ref(data, "projects")                                # a reference: a deferred lookup
    operating = bind(restrict, data=projects, condition="status == 'operating'",
                     description="operating projects")
    narrow = bind(select, data=operating, variables=("project_id", "treated", "cost"))
    effect = bind(estimate, data=narrow, outcome="cost", treatment="treated")
    return projects, operating, narrow, effect


runtime = Runtime(data, describe=provenance, observe=observe)
