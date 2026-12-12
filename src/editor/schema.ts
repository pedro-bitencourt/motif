// Pure helpers between CUE's output and RJSF: schema clean-up, UI hints,
// findings placed under fields, and the override a presentation edit makes.
// No React here, so they are unit-tested directly with node:test.

export type Status = "failed" | "satisfied" | "not_evaluated";

/** One finding, as Motif's Python package reports it. */
export type Finding = {
  status: Status;
  /** JSON Pointer into the document; "" is the document itself. */
  pointer: string;
  message: string;
  /** A named rule, or a plain-English requirement's id. */
  rule?: string;
  /** An outside assessment attached as data (never produced by Motif). */
  assessment?: unknown;
  /** A plain-English requirement: always not evaluated, assessed outside Motif. */
  requirement?: boolean;
};

/** Item labels by field path without indices ("workstreams/milestones"): a property name or a function. */
export type Labels = Record<string, string | ((item: any, index: number) => string)>;

type Schema = Record<string, any>;
const object = (v: unknown): v is Record<string, any> => !!v && typeof v === "object" && !Array.isArray(v);

export const humanize = (name: string) => (name.charAt(0).toUpperCase() + name.slice(1)).replace(/_/g, " ");

/**
 * Makes CUE's JSON Schema export easier for a form: merges `allOf` parts that
 * describe one object (CUE wraps pattern-constrained structs that way, and a
 * form library then treats named fields as free-form keys, with a "Key" box),
 * and gives each property a readable title. Never changes what validates: CUE does that.
 */
export function normalize(schema: Schema, defs: Schema = schema?.$defs ?? {}): Schema {
  if (Array.isArray(schema)) return schema.map(s => normalize(s, defs));
  if (!object(schema)) return schema;
  // A reference beside its own properties (CUE: a definition unified with more
  // fields): form libraries draw only one of the two, so merge them as allOf.
  if (schema.$ref && schema.properties) {
    const { $ref, ...rest } = schema;
    const target = defs[String($ref).split("/").pop()!];
    if (target) schema = { ...rest, allOf: [target, { properties: rest.properties, required: rest.required }] , properties: undefined, required: undefined };
  }
  let out: Schema = Object.fromEntries(Object.entries(schema).filter(([, v]) => v !== undefined)
    .map(([k, v]) => [k, object(v) || Array.isArray(v) ? normalize(v, defs) : v]));
  if ("const" in out && !out.readOnly) out.readOnly = true;
  for (const key of ["anyOf", "oneOf"]) if (Array.isArray(out[key])) {
    out[key] = out[key].map((o: Schema) => o.$ref && !o.title ? { ...o, title: humanize(String(o.$ref).split("/").pop()!) } : o);
  }
  if (out.allOf?.every((p: Schema) => object(p) && !p.$ref && (p.type ?? "object") === "object")) {
    const { allOf, ...rest } = out;
    out = allOf.reduce((a: Schema, p: Schema) => ({
      ...a, ...p,
      properties: { ...a.properties, ...p.properties },
      required: [...new Set([...(a.required ?? []), ...(p.required ?? [])])],
      additionalProperties: a.additionalProperties === false || p.additionalProperties === false ? false : p.additionalProperties ?? a.additionalProperties,
    }), rest);
    for (const k of ["properties", "required", "additionalProperties"]) if (out[k] === undefined || (k === "required" && !out[k].length)) delete out[k];
    if (!out.properties) delete out.properties;
  }
  if (object(out.properties)) for (const [k, v] of Object.entries(out.properties)) {
    if (object(v) && !v.title && /^\w+$/.test(k)) out.properties[k] = { ...v, title: humanize(k) };
  }
  return out;
}

/** A readable label for an array item: an override, else its declared title or name, else its position. */
export function itemLabel(path: string, item: any, index: number, labels: Labels = {}): string {
  const override = labels[path];
  const text = typeof override === "function" ? override(item, index)
    : object(item) ? item[override ?? ""] ?? item.title ?? item.name ?? item.label ?? item.id
      ?? (typeof item.kind === "string" ? humanize(item.kind) : undefined) : undefined;
  const label = typeof text === "string" && text.trim() ? text.trim() : `Item ${index + 1}`;
  return label.length > 80 ? label.slice(0, 77) + "..." : label;
}

/**
 * RJSF UI hints from the document itself: field order as written, text areas
 * where text has line breaks, and readable item labels. Order comes from the
 * document as loaded because CUE cannot hand it over: `cue def --out jsonschema`
 * alphabetizes, `export` needs concrete values, and RJSF rebuilds every item
 * in schema (alphabetical) order, so items are never ordered from their own keys.
 * Every object at one path, across all array items, shares one order: the union
 * of their keys, first seen first, so an item that omits an optional field still
 * places it. Arrays of differently shaped items (unions) get labels only.
 */
export function uiFor(data: unknown, labels: Labels = {}): Schema {
  return labelled(hints(data), labels, "");
}

/** Static hints: an array's `items` merges the hints of every item. */
function hints(data: unknown): Schema {
  if (Array.isArray(data)) {
    if (data.length > 0 && data.every(d => !object(d) && !Array.isArray(d))) return { items: { "ui:label": false } };
    return { items: alike(data) ? data.map(hints).reduce(mergeUi, {}) : {} };
  }
  if (object(data)) {
    const ui: Schema = { "ui:order": [...Object.keys(data), "*"] };
    for (const [k, v] of Object.entries(data)) {
      const u = hints(v);
      if (Object.keys(u).length) ui[k] = u;
    }
    return ui;
  }
  return typeof data === "string" && data.includes("\n") ? { "ui:widget": "textarea" } : {};
}

const shape = (v: unknown) => Array.isArray(v) ? "array" : v === null ? "null" : typeof v;

/**
 * Items of one shape, whose hints can merge: no two give a field values of
 * different shapes, and they do not differ in `kind` (the union discriminator).
 * Items may omit optional fields.
 */
function alike(items: unknown[]): boolean {
  const seen: Record<string, string> = {};
  for (const item of items) {
    if (!object(item)) return items.every(i => !object(i));
    for (const [k, v] of Object.entries(item)) {
      const s = k === "kind" ? `kind:${String(v)}` : shape(v);
      if ((seen[k] ??= s) !== s) return false;
    }
  }
  return true;
}

/** Turns each array's static `items` hints into a function that adds the item's label. */
function labelled(ui: Schema, labels: Labels, path: string): Schema {
  const out: Schema = {};
  for (const [k, v] of Object.entries(ui)) {
    if (k === "items" && object(v) && !("ui:label" in v)) {
      const items = labelled(v, labels, path);
      out.items = (item: unknown, index: number) => ({ ...items, "ui:title": itemLabel(path, item, index, labels) });
    } else out[k] = object(v) && !k.startsWith("ui:") ? labelled(v, labels, path ? `${path}/${k}` : k) : v;
  }
  return out;
}

function mergeUi(a: Schema, b: Schema): Schema {
  const out = { ...a };
  for (const [k, v] of Object.entries(b)) {
    out[k] = k === "ui:order" ? [...new Set([...(a[k] ?? []), ...v].filter(x => x !== "*")), "*"]
      : object(v) && object(a[k]) ? mergeUi(a[k], v) : v;
  }
  return out;
}

/** Field order as a document writes it, by path without indices; every object at a path, across array items, shares one. */
function orders(data: unknown, path = "", out: Record<string, string[]> = {}): Record<string, string[]> {
  if (Array.isArray(data)) for (const item of data) orders(item, path, out);
  else if (object(data)) {
    const keys = out[path] ??= [];
    for (const [k, v] of Object.entries(data)) {
      if (!keys.includes(k)) keys.push(k);
      orders(v, path ? `${path}/${k}` : k, out);
    }
  }
  return out;
}

/**
 * `value` with every object's keys in the order `loaded` writes them; keys it
 * lacks follow in their own order. RJSF hands edits back in schema
 * (alphabetical) order, so a draft is reordered before the host sees it, and
 * one save never re-sorts a file.
 */
export function ordered(value: unknown, loaded: unknown): unknown {
  const order = orders(loaded);
  const walk = (v: unknown, path: string): unknown => {
    if (Array.isArray(v)) return v.map(item => walk(item, path));
    if (!object(v)) return v;
    const written = order[path] ?? [];
    const keys = [...written.filter(k => k in v), ...Object.keys(v).filter(k => !written.includes(k))];
    return Object.fromEntries(keys.map(k => [k, walk(v[k], path ? `${path}/${k}` : k)]));
  };
  return walk(value, "");
}

/**
 * How RJSF fills defaults: an absent optional object stays absent. RJSF's own
 * default creates one for an optional field whose shape has a constant (a union
 * discriminator such as `kind`) or a required child, so a valid document would
 * open with an invented `{kind: "paragraph"}` that CUE then rejects.
 */
export const formDefaults = { emptyObjectFields: "populateRequiredDefaults" } as const;

/** `schema` with a local `$ref` ("#/$defs/Name") resolved, repeatedly. */
function resolved(schema: unknown, defs: Schema): Schema | undefined {
  let s = schema, seen = 0;
  while (object(s) && typeof s.$ref === "string" && seen++ < 32) {
    const target = defs[s.$ref.split("/").pop()!];
    if (!object(target)) break;
    const { $ref, ...rest } = s;
    s = { ...target, ...rest, properties: { ...target.properties, ...rest.properties } };
  }
  return object(s) ? s : undefined;
}

/**
 * `value` with the specification's constants shown: every `const` property
 * (a requirement adopted from the specification, say) the document lacks is
 * filled in, through plain object properties only (never unions or array
 * items). An absent object is created only to hold constants, and never when
 * it has required fields (a union member such as `{kind: "paragraph", text}`
 * would otherwise appear as an invented object). For display: the
 * form's formDefaults no longer create optional objects, so these would show
 * as empty boxes. `withoutConstants` takes them out again before a draft leaves.
 */
export function withConstants(value: unknown, schema: Schema, defs: Schema = schema?.$defs ?? {}): unknown {
  const s = resolved(schema, defs);
  if (!s || !object(s.properties) || (value !== undefined && !object(value))) return value;
  if (value === undefined && s.required?.length) return value;
  const out: Record<string, unknown> = { ...(value as object | undefined) };
  let added = false;
  for (const [k, p] of Object.entries(s.properties)) {
    const ps = resolved(p, defs);
    if (!ps || k in out && !object(out[k])) continue;
    if ("const" in ps) {
      if (!(k in out)) { out[k] = ps.const; added = true; }
      continue;
    }
    const filled = withConstants(out[k], ps, defs);
    if (filled !== out[k]) { out[k] = filled; added = true; }
  }
  return added ? out : value;
}

/**
 * Undoes `withConstants`: `edited` without the constants `before` (the draft
 * the form was shown, before filling) lacked, and without objects created only
 * to hold them, so a save never writes a specification's constant into a
 * document that did not have it.
 */
export function withoutConstants(edited: unknown, before: unknown, schema: Schema, defs: Schema = schema?.$defs ?? {}): unknown {
  const s = resolved(schema, defs);
  if (!s || !object(s.properties) || !object(edited)) return edited;
  const had = object(before) ? before : {};
  const out: Record<string, unknown> = { ...edited };
  for (const [k, p] of Object.entries(s.properties)) {
    const ps = resolved(p, defs);
    if (!ps || !(k in out) || k in had && !object(had[k])) continue;
    if ("const" in ps) {
      if (!(k in had) && JSON.stringify(out[k]) === JSON.stringify(ps.const)) delete out[k];
      continue;
    }
    const v = withoutConstants(out[k], had[k], ps, defs);
    if (!(k in had) && object(v) && !Object.keys(v).length && !(object(out[k]) && !Object.keys(out[k]).length)) delete out[k];
    else out[k] = v;
  }
  return out;
}

/** A key RJSF gives a newly added map entry ("newKey", "newKey-1"): the only keys the form lets one rename. */
export const isNewKey = (key: string) => /^newKey(-\d+)?$/.test(key);

/** Runs a host function, turning a throw or a rejection into a message, so the editor shows it instead of hanging. */
export async function attempt<T>(run: () => Promise<T> | T): Promise<{ ok: true; value: T } | { ok: false; error: string }> {
  try {
    return { ok: true, value: await run() };
  } catch (e) {
    return { ok: false, error: e instanceof Error ? e.message || e.name : String(e) || "unknown error" };
  }
}

/** Relative pointer of a finding under `prefix`, or undefined when it is elsewhere. */
export function within(pointer: string, prefix = ""): string | undefined {
  if (pointer === prefix) return "";
  return pointer.startsWith(prefix + "/") ? pointer.slice(prefix.length) : undefined;
}

const decode = (part: string) => part.replace(/~1/g, "/").replace(/~0/g, "~");

/**
 * The failed findings a form over `data` (the document part at `prefix`) can
 * show under their fields, as RJSF extraErrors, and which findings those are.
 * A field the form dropped (RJSF deletes emptied fields) still counts when its
 * parent exists. Everything not placed is for the document-level alert.
 */
export function place(findings: Finding[], data: unknown, prefix = "") {
  const errors: Schema = {};
  const placed: Finding[] = [];
  for (const f of findings) {
    const rel = f.status === "failed" ? within(f.pointer, prefix) : undefined;
    const parts = rel ? rel.split("/").slice(1).map(decode) : [];
    let parent: any = data;
    if (!parts.length || !parts.slice(0, -1).every(p => (parent = parent?.[p]) !== undefined)) continue;
    let node = errors;
    for (const p of parts) node = node[p] ??= {};
    (node.__errors ??= []).push(f.rule ? `${f.message} (${f.rule})` : f.message);
    placed.push(f);
  }
  return { errors, placed };
}

/**
 * Counts by status. Plain-English requirements are counted apart: they are
 * never evaluated by design, so they do not make validation incomplete.
 * `incomplete` means a rule or constraint could not be evaluated.
 */
export type Summary = Record<Status, number> & { requirements: number; incomplete: boolean };

export function summarize(findings: Finding[]): Summary {
  const checked = findings.filter(f => !f.requirement);
  const count = (s: Status) => checked.filter(f => f.status === s).length;
  const notEvaluated = count("not_evaluated");
  return { failed: count("failed"), satisfied: count("satisfied"), not_evaluated: notEvaluated,
    requirements: findings.length - checked.length, incomplete: notEvaluated > 0 };
}

/** The part of `value` that differs from `base`: the override that, unified with the defaults, gives `value`. */
export function difference(value: unknown, base: unknown): unknown {
  if (object(value) && object(base)) {
    const out = Object.fromEntries(Object.entries(value).map(([k, v]) => [k, difference(v, base[k])]).filter(([, v]) => v !== undefined));
    return Object.keys(out).length ? out : undefined;
  }
  return JSON.stringify(value) === JSON.stringify(base) ? undefined : value;
}

export type Tab = "content" | "source" | "specification" | "context" | "presentation" | "preview";

/** The tabs a document gets: each only when the host supplies what it needs. */
export function tabsFor(supplied: { content?: unknown; source?: unknown; specification?: unknown; presentation?: unknown },
  host: { context?: unknown; render?: unknown }): Tab[] {
  const tabs: [Tab, unknown][] = [
    ["content", supplied.content], ["source", supplied.source !== undefined], ["specification", supplied.specification],
    ["context", host.context], ["presentation", supplied.presentation],
    ["preview", host.render || supplied.source !== undefined],
  ];
  return tabs.filter(([, ok]) => ok).map(([tab]) => tab);
}

/** The Specification tab's views: each only when supplied. Constituents are the specifications the effective one is composed from. */
export function specificationViews(spec: { readable?: string; cue?: string; constituents?: unknown[] }): ("readable" | "cue" | "constituents")[] {
  return ([["readable", spec.readable], ["cue", spec.cue], ["constituents", spec.constituents?.length]] as const)
    .filter(([, ok]) => ok).map(([view]) => view);
}
