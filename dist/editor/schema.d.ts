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
export declare const humanize: (name: string) => string;
/**
 * Makes CUE's JSON Schema export easier for a form: merges `allOf` parts that
 * describe one object (CUE wraps pattern-constrained structs that way, and a
 * form library then treats named fields as free-form keys, with a "Key" box),
 * and gives each property a readable title. Never changes what validates: CUE does that.
 */
export declare function normalize(schema: Schema, defs?: Schema): Schema;
/** A readable label for an array item: an override, else its declared title or name, else its position. */
export declare function itemLabel(path: string, item: any, index: number, labels?: Labels): string;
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
export declare function uiFor(data: unknown, labels?: Labels): Schema;
/**
 * `value` with every object's keys in the order `loaded` writes them; keys it
 * lacks follow in their own order. RJSF hands edits back in schema
 * (alphabetical) order, so a draft is reordered before the host sees it, and
 * one save never re-sorts a file.
 */
export declare function ordered(value: unknown, loaded: unknown): unknown;
/**
 * How RJSF fills defaults: an absent optional object stays absent. RJSF's own
 * default creates one for an optional field whose shape has a constant (a union
 * discriminator such as `kind`) or a required child, so a valid document would
 * open with an invented `{kind: "paragraph"}` that CUE then rejects.
 */
export declare const formDefaults: {
    readonly emptyObjectFields: "populateRequiredDefaults";
};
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
export declare function withConstants(value: unknown, schema: Schema, defs?: Schema): unknown;
/**
 * Undoes `withConstants`: `edited` without the constants `before` (the draft
 * the form was shown, before filling) lacked, and without objects created only
 * to hold them, so a save never writes a specification's constant into a
 * document that did not have it.
 */
export declare function withoutConstants(edited: unknown, before: unknown, schema: Schema, defs?: Schema): unknown;
/** A key RJSF gives a newly added map entry ("newKey", "newKey-1"): the only keys the form lets one rename. */
export declare const isNewKey: (key: string) => boolean;
/** Runs a host function, turning a throw or a rejection into a message, so the editor shows it instead of hanging. */
export declare function attempt<T>(run: () => Promise<T> | T): Promise<{
    ok: true;
    value: T;
} | {
    ok: false;
    error: string;
}>;
/** Relative pointer of a finding under `prefix`, or undefined when it is elsewhere. */
export declare function within(pointer: string, prefix?: string): string | undefined;
/**
 * The failed findings a form over `data` (the document part at `prefix`) can
 * show under their fields, as RJSF extraErrors, and which findings those are.
 * A field the form dropped (RJSF deletes emptied fields) still counts when its
 * parent exists. Everything not placed is for the document-level alert.
 */
export declare function place(findings: Finding[], data: unknown, prefix?: string): {
    errors: Schema;
    placed: Finding[];
};
/**
 * Counts by status. Plain-English requirements are counted apart: they are
 * never evaluated by design, so they do not make validation incomplete.
 * `incomplete` means a rule or constraint could not be evaluated.
 */
export type Summary = Record<Status, number> & {
    requirements: number;
    incomplete: boolean;
};
export declare function summarize(findings: Finding[]): Summary;
/** The part of `value` that differs from `base`: the override that, unified with the defaults, gives `value`. */
export declare function difference(value: unknown, base: unknown): unknown;
export type Tab = "content" | "source" | "specification" | "context" | "presentation" | "preview";
/** The tabs a document gets: each only when the host supplies what it needs. */
export declare function tabsFor(supplied: {
    content?: unknown;
    source?: unknown;
    specification?: unknown;
    presentation?: unknown;
}, host: {
    context?: unknown;
    render?: unknown;
}): Tab[];
/** The Specification tab's views: each only when supplied. Constituents are the specifications the effective one is composed from. */
export declare function specificationViews(spec: {
    readable?: string;
    cue?: string;
    constituents?: unknown[];
}): ("readable" | "cue" | "constituents")[];
export {};
