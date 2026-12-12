// Pure helpers between CUE's output and RJSF: schema clean-up, UI hints,
// findings placed under fields, and the override a presentation edit makes.
// No React here, so they are unit-tested directly with node:test.
const object = (v) => !!v && typeof v === "object" && !Array.isArray(v);
export const humanize = (name) => (name.charAt(0).toUpperCase() + name.slice(1)).replace(/_/g, " ");
/**
 * Makes CUE's JSON Schema export easier for a form: merges `allOf` parts that
 * describe one object (CUE wraps pattern-constrained structs that way, and a
 * form library then treats named fields as free-form keys, with a "Key" box),
 * and gives each property a readable title. Never changes what validates: CUE does that.
 */
export function normalize(schema, defs = schema?.$defs ?? {}) {
    if (Array.isArray(schema))
        return schema.map(s => normalize(s, defs));
    if (!object(schema))
        return schema;
    // A reference beside its own properties (CUE: a definition unified with more
    // fields): form libraries draw only one of the two, so merge them as allOf.
    if (schema.$ref && schema.properties) {
        const { $ref, ...rest } = schema;
        const target = defs[String($ref).split("/").pop()];
        if (target)
            schema = { ...rest, allOf: [target, { properties: rest.properties, required: rest.required }], properties: undefined, required: undefined };
    }
    let out = Object.fromEntries(Object.entries(schema).filter(([, v]) => v !== undefined)
        .map(([k, v]) => [k, object(v) || Array.isArray(v) ? normalize(v, defs) : v]));
    if ("const" in out && !out.readOnly)
        out.readOnly = true;
    for (const key of ["anyOf", "oneOf"])
        if (Array.isArray(out[key])) {
            out[key] = out[key].map((o) => o.$ref && !o.title ? { ...o, title: humanize(String(o.$ref).split("/").pop()) } : o);
        }
    if (out.allOf?.every((p) => object(p) && !p.$ref && (p.type ?? "object") === "object")) {
        const { allOf, ...rest } = out;
        out = allOf.reduce((a, p) => ({
            ...a, ...p,
            properties: { ...a.properties, ...p.properties },
            required: [...new Set([...(a.required ?? []), ...(p.required ?? [])])],
            additionalProperties: a.additionalProperties === false || p.additionalProperties === false ? false : p.additionalProperties ?? a.additionalProperties,
        }), rest);
        for (const k of ["properties", "required", "additionalProperties"])
            if (out[k] === undefined || (k === "required" && !out[k].length))
                delete out[k];
        if (!out.properties)
            delete out.properties;
    }
    if (object(out.properties))
        for (const [k, v] of Object.entries(out.properties)) {
            if (object(v) && !v.title && /^\w+$/.test(k))
                out.properties[k] = { ...v, title: humanize(k) };
        }
    return out;
}
/** A readable label for an array item: an override, else its declared title or name, else its position. */
export function itemLabel(path, item, index, labels = {}) {
    const override = labels[path];
    const text = typeof override === "function" ? override(item, index)
        : object(item) ? item[override ?? ""] ?? item.title ?? item.name ?? item.label ?? item.id
            ?? (typeof item.kind === "string" ? humanize(item.kind) : undefined) : undefined;
    const label = typeof text === "string" && text.trim() ? text.trim() : `Item ${index + 1}`;
    return label.length > 80 ? label.slice(0, 77) + "..." : label;
}
/**
 * RJSF UI hints from the document itself: field order as written (CUE's JSON
 * Schema export alphabetizes), text areas where text has line breaks, and
 * readable item labels. Arrays of differently shaped items (unions) get labels only.
 */
export function uiFor(data, labels = {}, path = "") {
    if (Array.isArray(data)) {
        const keys = data.map(d => new Set(object(d) ? Object.keys(d) : []));
        const alike = keys.some(k => keys.every(o => [...o].every(x => k.has(x))));
        const child = alike ? data.map(d => uiFor(d, labels, path)).reduce(mergeUi, {}) : {};
        const primitive = data.length > 0 && data.every(d => !object(d) && !Array.isArray(d));
        // Each item keeps its own written order; alike items also share the union of fields.
        return {
            items: (item, index) => {
                if (primitive)
                    return { ...child, "ui:label": false };
                const own = uiFor(item, labels, path);
                const order = [...new Set([...(own["ui:order"] ?? []), ...(child["ui:order"] ?? [])].filter(x => x !== "*")), "*"];
                return { ...child, ...own, "ui:order": order, "ui:title": itemLabel(path, item, index, labels) };
            },
        };
    }
    if (object(data)) {
        const ui = { "ui:order": [...Object.keys(data), "*"] };
        for (const [k, v] of Object.entries(data)) {
            const u = uiFor(v, labels, path ? `${path}/${k}` : k);
            if (Object.keys(u).length)
                ui[k] = u;
        }
        return ui;
    }
    return typeof data === "string" && data.includes("\n") ? { "ui:widget": "textarea" } : {};
}
function mergeUi(a, b) {
    const out = { ...a };
    for (const [k, v] of Object.entries(b)) {
        out[k] = k === "ui:order" ? [...new Set([...(a[k] ?? []), ...v].filter(x => x !== "*")), "*"]
            : object(v) && object(a[k]) ? mergeUi(a[k], v) : v;
    }
    return out;
}
/** Relative pointer of a finding under `prefix`, or undefined when it is elsewhere. */
export function within(pointer, prefix = "") {
    if (pointer === prefix)
        return "";
    return pointer.startsWith(prefix + "/") ? pointer.slice(prefix.length) : undefined;
}
const decode = (part) => part.replace(/~1/g, "/").replace(/~0/g, "~");
/**
 * The failed findings a form over `data` (the document part at `prefix`) can
 * show under their fields, as RJSF extraErrors, and which findings those are.
 * A field the form dropped (RJSF deletes emptied fields) still counts when its
 * parent exists. Everything not placed is for the document-level alert.
 */
export function place(findings, data, prefix = "") {
    const errors = {};
    const placed = [];
    for (const f of findings) {
        const rel = f.status === "failed" ? within(f.pointer, prefix) : undefined;
        const parts = rel ? rel.split("/").slice(1).map(decode) : [];
        let parent = data;
        if (!parts.length || !parts.slice(0, -1).every(p => (parent = parent?.[p]) !== undefined))
            continue;
        let node = errors;
        for (const p of parts)
            node = node[p] ??= {};
        (node.__errors ??= []).push(f.rule ? `${f.message} (${f.rule})` : f.message);
        placed.push(f);
    }
    return { errors, placed };
}
export function summarize(findings) {
    const count = (s) => findings.filter(f => f.status === s).length;
    const notEvaluated = count("not_evaluated");
    return { failed: count("failed"), satisfied: count("satisfied"), not_evaluated: notEvaluated, incomplete: notEvaluated > 0 };
}
/** The part of `value` that differs from `base`: the override that, unified with the defaults, gives `value`. */
export function difference(value, base) {
    if (object(value) && object(base)) {
        const out = Object.fromEntries(Object.entries(value).map(([k, v]) => [k, difference(v, base[k])]).filter(([, v]) => v !== undefined));
        return Object.keys(out).length ? out : undefined;
    }
    return JSON.stringify(value) === JSON.stringify(base) ? undefined : value;
}
/** The tabs a document gets: each only when the host supplies what it needs. */
export function tabsFor(supplied, host) {
    const tabs = [
        ["content", supplied.content], ["source", supplied.source !== undefined], ["specification", supplied.specification],
        ["context", host.context], ["presentation", supplied.presentation],
        ["preview", host.render || supplied.source !== undefined],
    ];
    return tabs.filter(([, ok]) => ok).map(([tab]) => tab);
}
