// Unit tests of the editor's pure helpers: node --test tests/interfaces/web/
/// <reference types="node" />
import assert from "node:assert/strict";
import { test } from "node:test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { MarkdownPreview } from "../../../motif/interfaces/web/src/editor/markdown.ts";
import { getDefaultFormState } from "@rjsf/utils";
import validator from "@rjsf/validator-ajv8";
import {
  attempt, difference, type Finding, formDefaults, isNewKey, itemLabel, normalize, ordered, place, specificationViews, summarize, tabsFor, uiFor, within,
  withConstants, withoutConstants,
} from "../../../motif/interfaces/web/src/editor/schema.ts";

test("normalize merges a pattern-constraint allOf so named fields are not free-form keys", () => {
  const schema = normalize({
    type: "object",
    properties: {
      sections: { allOf: [{ type: "object" }, { additionalProperties: false, properties: { intro: { type: "object" } } }] },
    },
  });
  const sections = schema.properties.sections;
  assert.equal(sections.allOf, undefined);
  assert.equal(sections.additionalProperties, false);
  assert.deepEqual(Object.keys(sections.properties), ["intro"]);
  assert.equal(sections.properties.intro.title, "Intro");
  assert.equal(sections.title, "Sections");
});

test("normalize leaves unions and references alone", () => {
  const union = { allOf: [{ $ref: "#/$defs/A" }, { type: "object" }] };
  assert.deepEqual(normalize(union).allOf, union.allOf);
});

test("item labels come from declared titles or names, then overrides, never name-index", () => {
  assert.equal(itemLabel("workstreams", { name: "Data" }, 3), "Data");
  assert.equal(itemLabel("milestones", { title: "Draft circulated" }, 0), "Draft circulated");
  assert.equal(itemLabel("rows", { x: 1 }, 4), "Item 5");
  assert.equal(itemLabel("variables", { name: "a", label: "Age" }, 0, { variables: "label" }), "Age");
  assert.equal(itemLabel("variables", { name: "a" }, 1, { variables: (v, i) => `${i}: ${v.name}` }), "1: a");
  assert.ok(itemLabel("x", { title: "y".repeat(200) }, 0).length <= 80);
});

test("uiFor keeps written order, uses text areas for multi-line text and labels items", () => {
  const ui = uiFor({ title: "T", objective: "a\nb", workstreams: [{ name: "Data", milestones: [{ title: "M" }] }], tags: ["x"] });
  assert.deepEqual(ui["ui:order"], ["title", "objective", "workstreams", "tags", "*"]);
  assert.equal(ui.objective["ui:widget"], "textarea");
  assert.equal(ui.workstreams.items({ name: "Data" }, 0)["ui:title"], "Data");
  assert.equal(ui.workstreams.items({ name: "Data" }, 0).milestones.items({ title: "M" }, 0)["ui:title"], "M");
  assert.equal(ui.tags.items["ui:label"], false);
});

test("uiFor orders array items by the document as loaded, not by the item RJSF passes back", () => {
  // As written (CUE declaration order); RJSF hands items back rebuilt in schema (alphabetical) order.
  const loaded = { workstreams: [
    { name: "Data", objective: "o", milestones: [{ title: "A", due: "2027-03-15", done: true, evidence: "v0.2" }, { title: "B" }] },
    { name: "Writing", objective: "w", milestones: [{ title: "C", due: "2027-05-31" }], notes: [] },
  ] };
  const ui = uiFor(loaded);
  const workstream = ui.workstreams.items({ milestones: [], name: "Writing", notes: [], objective: "w" }, 1);
  assert.deepEqual(workstream["ui:order"], ["name", "objective", "milestones", "notes", "*"]);
  assert.equal(workstream["ui:title"], "Writing");
  const milestone = workstream.milestones.items({ done: false, due: "2027-05-31", title: "C" }, 0);
  assert.deepEqual(milestone["ui:order"], ["title", "due", "done", "evidence", "*"]);
  assert.equal(milestone["ui:title"], "C");
});

test("uiFor merges items whose optional fields differ, as long as they agree on shape", () => {
  const ui = uiFor({ variables: [
    { name: "a", label: "A", type: "string", definition: "d" },
    { name: "b", label: "B", type: "numeric", definition: "d", unit: "km" },
    { name: "c", label: "C", type: "category", definition: "d", categories: [{ code: 1, label: "Car" }] },
  ] });
  const variable = ui.variables.items({ categories: [], definition: "d", label: "A", name: "a", type: "string" }, 0);
  assert.deepEqual(variable["ui:order"], ["name", "label", "type", "definition", "unit", "categories", "*"]);
  assert.deepEqual(variable.categories.items({ label: "Car", code: 1 }, 0)["ui:order"], ["code", "label", "*"]);
});

test("uiFor gives differently shaped items (unions) labels only, and empty arrays labels too", () => {
  const ui = uiFor({ blocks: [{ kind: "paragraph", text: "a" }, { kind: "table", rows: [] }], rows: [] });
  assert.deepEqual(ui.blocks.items({ kind: "table", rows: [] }, 1), { "ui:title": "Table" });
  assert.deepEqual(ui.rows.items({}, 0), { "ui:title": "Item 1" });
});

const findings: Finding[] = [
  { status: "failed", pointer: "/plan/workstreams/0/name", message: "empty" },
  { status: "failed", pointer: "/plan/workstreams/0/gone", message: "required but not present" },
  { status: "failed", pointer: "/plan", message: "too many", rule: "limit" },
  { status: "satisfied", pointer: "/plan", message: "", rule: "unique" },
  { status: "not_evaluated", pointer: "/plan/requirements/a", message: "Plain", rule: "a", requirement: true },
  { status: "failed", pointer: "/view/sections/x", message: "field not allowed" },
];

test("place puts failed findings under fields the form draws, and nothing else", () => {
  const data = { workstreams: [{ name: "" }] };
  const { errors, placed } = place(findings, data, "/plan");
  assert.deepEqual(errors.workstreams[0].name.__errors, ["empty"]);
  assert.deepEqual(errors.workstreams[0].gone.__errors, ["required but not present"]);
  assert.equal(placed.length, 2);
  assert.equal(within("/plan", "/plan"), "");
  assert.equal(within("/planned", "/plan"), undefined);
});

test("summarize counts requirements apart: they never make validation incomplete", () => {
  assert.deepEqual(summarize(findings), { failed: 4, satisfied: 1, not_evaluated: 0, requirements: 1, incomplete: false });
  const blocked: Finding = { status: "not_evaluated", pointer: "/plan", message: "Not evaluated: another value failed.", rule: "unique" };
  assert.deepEqual(summarize([...findings, blocked]), { failed: 4, satisfied: 1, not_evaluated: 1, requirements: 1, incomplete: true });
});

test("difference keeps only what differs from the defaults", () => {
  const defaults = { number_sections: false, sections: { a: { visible: true, order: 1 }, b: { visible: true, order: 2 } } };
  const edited = { number_sections: true, sections: { a: { visible: true, order: 1 }, b: { visible: false, order: 2 } } };
  assert.deepEqual(difference(edited, defaults), { number_sections: true, sections: { b: { visible: false } } });
  assert.equal(difference(defaults, defaults), undefined);
});

test("tabs appear only for what the host supplies", () => {
  assert.deepEqual(tabsFor({ source: "# Note" }, {}), ["source", "preview"]);
  assert.deepEqual(tabsFor({ content: {}, specification: {}, presentation: {} }, { context: () => 0, render: () => 0 }),
    ["content", "specification", "context", "presentation", "preview"]);
  assert.deepEqual(tabsFor({ content: {} }, {}), ["content"]);
});

test("the preview renders GitHub-flavoured tables and never raw HTML", () => {
  const html = renderToStaticMarkup(createElement(MarkdownPreview, {
    children: "| Variable | Unit |\n| --- | --- |\n| distance | km |\n\n- [x] done\n- [ ] open\n\n<script>alert(1)</script>\n\n<b>bold</b>\n",
  }));
  assert.match(html, /<input type="checkbox" disabled="" checked=""\/>/);
  assert.match(html, /<table>[\s\S]*<th>Variable<\/th>[\s\S]*<td>km<\/td>/);
  assert.doesNotMatch(html, /<script|<b>/);
});

test("ordered gives a draft the loaded document's key order, so a save never re-sorts a file", () => {
  const loaded = { title: "T", period: "P", workstreams: [{ name: "Data", objective: "o", milestones: [{ title: "A", due: "x", done: true }] }],
    requirements: { "z.last": "Z", "a.first": "A" } };
  // As RJSF hands it back: alphabetical, with a new milestone field and a new requirement.
  const edited = { period: "P", requirements: { "a.first": "A", "b.new": "B", "z.last": "Z" }, title: "T2",
    workstreams: [{ milestones: [{ done: false, evidence: "e", title: "A" }, { due: "y", title: "B" }], name: "Data", objective: "o" }] };
  const out = ordered(edited, loaded) as any;
  assert.deepEqual(Object.keys(out), ["title", "period", "workstreams", "requirements"]);
  assert.deepEqual(Object.keys(out.workstreams[0]), ["name", "objective", "milestones"]);
  assert.deepEqual(Object.keys(out.workstreams[0].milestones[0]), ["title", "done", "evidence"]);
  assert.deepEqual(Object.keys(out.workstreams[0].milestones[1]), ["title", "due"]);
  assert.deepEqual(Object.keys(out.requirements), ["z.last", "a.first", "b.new"]);
  assert.deepEqual(out, edited);  // same value, only the order differs
});

test("form defaults never create an optional object the document lacks", () => {
  const paragraph = { type: "object", required: ["kind", "text"], properties: { kind: { const: "paragraph" }, text: { type: "string" } } };
  const schema = { type: "object", required: ["title"], properties: {
    title: { type: "string" },
    note: paragraph,                                                   // optional, with a constant
    block: { anyOf: [paragraph, { type: "object", properties: { kind: { const: "table" } } }] }, // optional union
    meta: { type: "object", required: ["inner"], properties: { inner: { type: "object" } } },    // optional, required child
  } };
  assert.deepEqual(getDefaultFormState(validator, schema as any, { title: "T" }, schema as any, false, formDefaults), { title: "T" });
  // RJSF's own default invents all three, and CUE would then report false failures.
  const legacy = getDefaultFormState(validator, schema as any, { title: "T" }, schema as any) as any;
  assert.deepEqual(Object.keys(legacy).sort(), ["block", "meta", "note", "title"]);
});

// As CUE exports a plan adopting fragments: requirements are constants in an open map.
const adopted = normalize({
  type: "object", required: ["title"], $defs: {
    clarity: { type: "object", additionalProperties: true, properties: { "c.one": { const: "Say how to rebuild it." } } },
    Plan: { type: "object", properties: { title: { type: "string" }, requirements: { type: "object", additionalProperties: { type: "string" } },
      note: { type: "object", required: ["kind", "text"], properties: { kind: { const: "paragraph" }, text: { type: "string" } } },
      meta: { type: "object", required: ["inner"], properties: { inner: { type: "object" } } } } },
  },
  $ref: "#/$defs/Plan",
  properties: { requirements: { $ref: "#/$defs/clarity" } },
});

test("the form shows the specification's constants, even where the document has no requirements", () => {
  const shown = withConstants({ title: "T" }, adopted) as any;
  assert.deepEqual(shown.requirements, { "c.one": "Say how to rebuild it." });
  // Beside the document's own requirements too.
  const own = withConstants({ title: "T", requirements: { "x.mine": "Mine." } }, adopted) as any;
  assert.deepEqual(own.requirements, { "x.mine": "Mine.", "c.one": "Say how to rebuild it." });
  // As RJSF draws it: the constant is in the form state, read-only.
  const state = getDefaultFormState(validator, adopted as any, shown, adopted as any, false, formDefaults) as any;
  assert.equal(state.requirements["c.one"], "Say how to rebuild it.");
  assert.equal(adopted.$defs.clarity.properties["c.one"].readOnly, true);
});

test("showing constants still creates no optional object the document lacks", () => {
  const shown = withConstants({ title: "T" }, adopted);
  const state = getDefaultFormState(validator, adopted as any, shown, adopted as any, false, formDefaults) as any;
  assert.equal(state.meta, undefined);
  const saved = withoutConstants(state, { title: "T" }, adopted) as any;
  assert.deepEqual(saved, { title: "T" });   // no note, no meta, no requirements
});

test("constants never reach a saved draft unless the document had them", () => {
  const before = { title: "T" };
  const edited = { ...(withConstants(before, adopted) as any), title: "T2" };
  assert.deepEqual(withoutConstants(edited, before, adopted), { title: "T2" });
  // A requirement added beside the shown constant is kept; the constant is not.
  const added = { title: "T", requirements: { "c.one": "Say how to rebuild it.", "x.new": "New." } };
  assert.deepEqual(withoutConstants(added, before, adopted), { title: "T", requirements: { "x.new": "New." } });
  // A document that wrote the constant itself keeps it.
  const had = { title: "T", requirements: { "c.one": "Say how to rebuild it." } };
  assert.deepEqual(withoutConstants(withConstants(had, adopted), had, adopted), had);
  // A value with nothing to fill is returned as is, so the form state stays stable.
  assert.equal(withConstants(had, adopted), had);
});

test("only a newly added map entry has a renameable key", () => {
  assert.ok(isNewKey("newKey") && isNewKey("newKey-2"));
  assert.ok(!isNewKey("corridors.limitations") && !isNewKey("newKeyring"));
});

test("attempt turns a throwing or rejecting host into a message", async () => {
  assert.deepEqual(await attempt(async () => 1), { ok: true, value: 1 });
  assert.deepEqual(await attempt(() => Promise.reject(new Error("HTTP 500"))), { ok: false, error: "HTTP 500" });
  assert.deepEqual(await attempt(() => { throw "offline"; }), { ok: false, error: "offline" });
});

test("the Specification tab shows constituents when the host supplies them", () => {
  assert.deepEqual(specificationViews({ readable: "r", cue: "c" }), ["readable", "cue"]);
  assert.deepEqual(specificationViews({ readable: "r", cue: "c", constituents: [{ name: "plan", cue: "" }] }), ["readable", "cue", "constituents"]);
  assert.deepEqual(specificationViews({ cue: "c", constituents: [] }), ["cue"]);
});
