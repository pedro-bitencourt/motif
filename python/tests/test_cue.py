import copy
from pathlib import Path

import pytest

import motif
from motif.cue import FAILED, NOT_EVALUATED, SATISFIED, Finding, findings

FIXTURES = Path(__file__).parent / "fixtures"
GOOD = {"order": {"customer": "Ada", "lines": [{"sku": "ABC-1", "quantity": 2, "price": 10},
                                               {"sku": "XYZ-2", "quantity": 1, "price": 5}]}}


@pytest.fixture(scope="module")
def spec():
    return motif.load(FIXTURES / "order")


def changed(edit):
    data = copy.deepcopy(GOOD)
    edit(data["order"])
    return data


def by(found, status):
    return [f for f in found if f.status == status]


def test_load_finds_the_module_and_rejects_missing_paths(spec):
    assert spec.module == FIXTURES
    with pytest.raises(FileNotFoundError):
        motif.load(FIXTURES / "nothing")


def test_valid_document_satisfies_every_named_rule(spec):
    found = spec.validate(GOOD)
    assert not by(found, FAILED) and not by(found, NOT_EVALUATED)
    assert {f.rule for f in by(found, SATISFIED)} == {"unique_skus", "within_budget"}


def test_field_failure_has_path_and_pointer(spec):
    found = spec.validate(changed(lambda o: o["lines"][1].update(sku="bad")))
    failed = by(found, FAILED)
    assert [f.pointer for f in failed] == ["/order/lines/1/sku"]
    assert "does not match" in failed[0].message or "invalid value" in failed[0].message


def test_rule_failure_names_the_rule_and_others_are_still_satisfied(spec):
    found = spec.validate(changed(lambda o: o.update(budget=10)))
    assert [(f.path, f.rule) for f in by(found, FAILED)] == [("order", "within_budget")]
    assert [f.rule for f in by(found, SATISFIED)] == ["unique_skus"]
    assert not by(found, NOT_EVALUATED)  # a failed rule blocks nothing else


def test_masked_errors_are_not_evaluated_never_absent(spec):
    def edit(o):  # an element error, four lines (MaxItems 3) and a duplicate sku
        o["lines"] = [{"sku": "ABC-1", "quantity": 0, "price": 1}, *[{"sku": "ABC-1", "quantity": 1, "price": 1}] * 3]
    found = spec.validate(changed(edit))
    assert [f.pointer for f in by(found, FAILED)] == ["/order/lines/0/quantity"]  # CUE reports only this
    blocked = by(found, NOT_EVALUATED)
    assert {f.rule for f in blocked} == {"unique_skus", "within_budget", ""}
    assert any(f.path == "" and "may be incomplete" in f.message for f in blocked)


def test_partial_documents_skip_missing_fields_and_incomplete_rules(spec):
    found = spec.validate({"order": {"customer": "Ada"}}, partial=True)
    assert not by(found, FAILED)
    assert {f.rule for f in by(found, NOT_EVALUATED)} == {"unique_skus", "within_budget"}
    assert "required" in spec.validate({"order": {"customer": "Ada"}})[0].message


def test_requirements_are_carried_never_evaluated_with_assessments_attached(spec):
    found = spec.requirements("order.requirements", GOOD, [{"requirement": "tone.brief", "verdict": "met", "by": "a reviewer"}])
    assert {f.rule: f.status for f in found} == {"tone.polite": NOT_EVALUATED, "tone.brief": NOT_EVALUATED}
    assert next(f for f in found if f.rule == "tone.brief").assessment["verdict"] == "met"
    assert "/order/requirements/tone.polite" in [f.pointer for f in found]
    assert all(f.requirement and f.json()["requirement"] for f in found)
    assert not any(f.requirement for f in spec.validate(GOOD))  # rules are never requirements


def test_requirements_still_reported_when_the_document_fails(spec):
    found = spec.requirements("order.requirements", changed(lambda o: o.update(customer="")))
    assert len(found) == 2 and all(f.status == NOT_EVALUATED for f in found)


def test_conflicting_requirement_fragments_fail():
    found = motif.load(FIXTURES / "clash").validate()
    assert found[0].status == FAILED and found[0].pointer == "/requirements/tone.polite"
    assert "conflicting values" in found[0].message


def test_export_fills_defaults_and_render_uses_text_template(spec):
    order = spec.export("order", GOOD)
    assert order["budget"] == 100 and order["express"] is False
    assert spec.render("summary", GOOD).strip() == "Ada: 2 line(s)"
    with pytest.raises(motif.CueError) as error:
        spec.render("summary", changed(lambda o: o.update(customer="")))
    assert error.value.findings[0].pointer == "/order/customer"


def test_schema_is_structure_and_effective_is_a_derived_view(spec):
    schema = spec.schema("#Order")
    assert schema["required"] == ["customer", "lines"] and schema["properties"]["lines"]["maxItems"] == 3
    effective = spec.effective("order")
    assert "#rules" in effective["cue"] and effective["rules"] == ["unique_skus", "within_budget"]
    assert "lines: list of Line, at most 3 (required)" in effective["readable"]
    assert "quantity: whole number (required)" in effective["readable"]


def test_a_single_file_loads_too():
    spec = motif.load(FIXTURES / "single.cue")
    assert spec.export("greeting", {"greeting": {"name": "Ada"}})["text"] == "Hello, Ada."


def test_union_alternatives_are_reduced_to_the_one_that_matched(spec):
    note = {"title": "Notes", "blocks": [{"kind": "table", "header": ["a", "b"], "rows": [["1"]]}]}
    failed = by(spec.validate(changed(lambda o: o.update(note=note))), FAILED)
    assert [(f.pointer, f.rule) for f in failed] == [("/order/note/blocks/0", "shape")]


def test_parser_drops_position_lines_and_cascades():
    stderr = ('a.b: 2 errors in empty disjunction:\na.b.0: field not allowed:\n    ./x.cue:1:1\n'
              'a.b.0.c: invalid value "" (out of bound !=""):\n    ./x.cue:2:2\na._n: invalid value 4 (out of bound <=3):\n')
    assert findings(stderr) == [Finding(FAILED, "a.b.0.c", 'invalid value "" (out of bound !="")'),
                                Finding(FAILED, "a", "invalid value 4 (out of bound <=3)", "_n")]
    assert Finding(FAILED, 'x."a/b~c".d').pointer == "/x/a~1b~0c/d"


def test_fmt_formats_and_reports_syntax_errors():
    assert motif.fmt("a:   1\n") == "a: 1\n"
    with pytest.raises(motif.CueError):
        motif.fmt("a: {\n")


def test_field_order_comes_from_the_document_not_the_schema(spec):
    # CUE's JSON Schema export alphabetizes, so an editor orders fields as the
    # document writes them. Export keeps a document's order when it agrees with the
    # declaration; a document written in another order comes back alphabetical.
    assert list(spec.schema("#Order")["$defs"]["Line"]["properties"]) == ["price", "quantity", "sku"]
    assert list(spec.export("order", GOOD)["lines"][0]) == ["sku", "quantity", "price"]
    shuffled = {"order": {**GOOD["order"], "lines": [{"price": 1, "sku": "ABC-1", "quantity": 1}]}}
    assert list(spec.export("order", shuffled)["lines"][0]) == ["price", "quantity", "sku"]


ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(not (ROOT / "cue").is_dir(), reason="needs the Motif repository")
def test_packaged_library_matches_the_repository_cue_library():
    packaged = {p.relative_to(motif.library()): p.read_text() for p in motif.library().rglob("*.cue")}
    source = {p.relative_to(ROOT / "cue"): p.read_text() for p in (ROOT / "cue").rglob("*.cue") if "cue.mod" not in p.parts}
    assert packaged == source, "python/src/motif/library is stale: run npm run build"


@pytest.mark.skipif(not (ROOT / "package.json").is_file(), reason="needs the Motif repository")
def test_python_and_npm_versions_agree():
    import json
    import tomllib
    npm = json.loads((ROOT / "package.json").read_text())["version"]
    assert tomllib.loads((ROOT / "python" / "pyproject.toml").read_text())["project"]["version"] == npm
    assert motif.__version__ == npm


def test_vendor_copies_the_library_into_a_module_and_cue_resolves_it(tmp_path):
    (tmp_path / "cue.mod").mkdir()
    (tmp_path / "cue.mod" / "module.cue").write_text('module: "example.com/app@v0"\nlanguage: version: "v0.18.0"\n')
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "app.cue").write_text(
        'package app\n\nimport reqs "github.com/pedro-bitencourt/motif/requirements"\n\n'
        'requirements: reqs.#Requirements & {"a": "Be brief."}\n')
    stale = tmp_path / "cue.mod" / "pkg" / "github.com" / "pedro-bitencourt" / "motif"
    stale.mkdir(parents=True)
    (stale / "old.cue").write_text("package old\n")
    target = motif.vendor(tmp_path)
    assert target == stale and not (target / "old.cue").exists()
    assert (target / "requirements" / "requirements.cue").read_text() == (motif.library() / "requirements" / "requirements.cue").read_text()
    assert motif.load(tmp_path / "app").export("requirements") == {"a": "Be brief."}
    with pytest.raises(FileNotFoundError):
        motif.vendor(tmp_path / "app")


def test_data_supplied_requirements_survive_an_unrelated_failure(spec):
    def edit(o):
        o["requirements"] = {"extra.one": "Data-supplied.", "tone.brief": "Messages fit on one screen."}
    ok = {f.rule for f in spec.requirements("order.requirements", changed(edit))}
    assert ok == {"tone.polite", "tone.brief", "extra.one"}
    for broken in (lambda o: o.update(budget=1), lambda o: o.update(customer="")):  # a rule; a field
        data = changed(lambda o: (edit(o), broken(o)))
        found = spec.requirements("order.requirements", data)
        assert {f.rule for f in found} == ok and all(f.status == NOT_EVALUATED for f in found)


def test_readable_outline_follows_the_documents_field_order(spec):
    def names(readable):
        return [line.split(":")[0] for line in readable.splitlines() if line and not line.startswith("Rules")]
    written = names(spec.effective("order", GOOD)["readable"])
    # As written first (customer, lines; sku, quantity, price), then the rest alphabetically.
    assert written[:5] == ["customer", "lines", "  sku", "  quantity", "  price"]
    assert [n for n in written if not n.startswith(" ")][:6] == ["customer", "lines", "budget", "express", "note", "requirements"]
    assert names(spec.effective("order")["readable"])[:2] == ["budget", "customer"]  # no document: alphabetical


def test_constituents_list_the_package_and_what_it_imports_transitively():
    found = motif.load(FIXTURES / "composed").constituents()
    assert [c["name"] for c in found] == ["composed", "example.com/fixtures/order",
                                          "github.com/pedro-bitencourt/motif/document",
                                          "github.com/pedro-bitencourt/motif/requirements"]
    assert found[0]["cue"].startswith("// composed.cue\n") and "order.#Order" in found[0]["cue"]
    assert "#Requirements" in found[3]["cue"] and str(FIXTURES) not in "".join(c["cue"] for c in found)
    assert motif.load(FIXTURES / "composed").effective("shop")["constituents"] == found
    assert [c["name"] for c in motif.load(FIXTURES / "single.cue").constituents()] == ["single.cue"]
