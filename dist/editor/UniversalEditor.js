import { Fragment as _Fragment, jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
// UniversalEditor: one editor for any document, showing only the tabs the host
// supplies what for. It knows no domain: the host loads the document, checks
// and renders drafts (CUE behind a server, typically) and saves with its own
// authority. Motif never persists anything.
import { Alert, Badge, Button, Code, Flex, Group, Paper, ScrollArea, SegmentedControl, Select, Stack, Table, Tabs, Text, Textarea, TextInput, Title, } from "@mantine/core";
import Form from "@rjsf/mantine";
import { ADDITIONAL_PROPERTY_FLAG, buttonId } from "@rjsf/utils";
import { customizeValidator } from "@rjsf/validator-ajv8";
import Ajv2020 from "ajv/dist/2020.js";
import { useEffect, useMemo, useRef, useState } from "react";
import { Facts } from "../Facts";
import { MarkdownPreview } from "./markdown";
import { attempt, difference, formDefaults, isNewKey, normalize, ordered, place, summarize, specificationViews, tabsFor, uiFor, withConstants, withoutConstants, } from "./schema";
// CUE exports JSON Schema draft 2020-12; RJSF's default Ajv knows draft-07.
// RJSF never validates here (noValidate): CUE is the only judge.
const validator = customizeValidator({ AjvClass: Ajv2020 });
const TAB_LABELS = {
    content: "Content", source: "Source", specification: "Specification", context: "Context",
    presentation: "Presentation", preview: "Preview",
};
const STATUS = {
    failed: { label: "failed", color: "red" },
    satisfied: { label: "satisfied", color: "green" },
    not_evaluated: { label: "not evaluated", color: "gray" },
};
export function UniversalEditor({ host, labels, debounce = 350 }) {
    const [doc, setDoc] = useState();
    const [draft, setDraft] = useState({});
    const [findings, setFindings] = useState([]);
    const [preview, setPreview] = useState("");
    const [context, setContext] = useState();
    const [status, setStatus] = useState("");
    const [tab, setTab] = useState(null);
    // A host function that throws or rejects shows here, never as a silent hang.
    const [loadError, setLoadError] = useState("");
    const [hostError, setHostError] = useState("");
    const [saving, setSaving] = useState(false);
    const timer = useRef(undefined);
    const call = async (what, run, then) => {
        const r = await attempt(run);
        if (r.ok)
            then(r.value);
        else
            setHostError(`${what} failed: ${r.error}`);
        return r.ok;
    };
    useEffect(() => {
        attempt(host.load).then(r => {
            if (!r.ok)
                return setLoadError(r.error);
            const d = r.value;
            setDoc(d);
            setFindings(d.findings ?? []);
            setTab(tabsFor(d, host)[0] ?? null);
            if (host.render)
                call("Rendering", () => host.render({}), setPreview);
        });
        if (host.context)
            call("Loading the context", host.context, setContext);
    }, [host]);
    const edit = (change) => {
        const next = { ...draft, ...change };
        setDraft(next);
        setStatus("");
        clearTimeout(timer.current);
        timer.current = setTimeout(() => {
            setHostError("");
            if (host.check)
                call("Checking", () => host.check(next), setFindings);
            if (host.render)
                call("Rendering", () => host.render(next), setPreview);
        }, debounce);
    };
    const save = async () => {
        setSaving(true);
        setHostError("");
        await call("Saving", () => host.save(draft), r => setStatus(r || "Saved"));
        setSaving(false);
    };
    if (loadError)
        return _jsx(Alert, { color: "red", title: "The document could not be loaded", className: "motif-editor-error", children: _jsx(Text, { size: "sm", children: loadError }) });
    if (!doc)
        return _jsx(Text, { c: "dimmed", children: "Loading\u2026" });
    const tabs = tabsFor(doc, host);
    const content = draft.content ?? doc.content?.value;
    const contentPlaced = doc.content ? place(findings, content, doc.content.pointer) : { errors: {}, placed: [] };
    const presentationValue = doc.presentation?.value;
    const summary = summarize(findings);
    const documentLevel = findings.filter(f => !contentPlaced.placed.includes(f));
    return _jsxs(Stack, { gap: "sm", className: "motif-editor", children: [_jsxs(Group, { justify: "space-between", wrap: "nowrap", children: [_jsx(Title, { order: 3, children: doc.title }), _jsxs(Group, { gap: "xs", children: [Object.keys(STATUS).map(s => summary[s] ? _jsxs(Badge, { color: STATUS[s].color, variant: "light", children: [summary[s], " ", STATUS[s].label] }, s) : null), summary.requirements > 0 && _jsxs(Badge, { color: "gray", variant: "outline", title: "Not evaluated: assessed outside Motif", children: [summary.requirements, " ", summary.requirements === 1 ? "requirement" : "requirements"] }), status && _jsx(Text, { size: "xs", c: "dimmed", children: status }), host.save && _jsx(Button, { size: "xs", onClick: save, loading: saving, children: "Save" })] })] }), hostError && _jsx(Alert, { color: "red", p: "xs", className: "motif-editor-error", withCloseButton: true, onClose: () => setHostError(""), children: _jsx(Text, { size: "sm", children: hostError }) }), summary.incomplete && _jsx(Alert, { color: "yellow", p: "xs", className: "motif-editor-incomplete", children: _jsxs(Text, { size: "sm", children: ["Validation may be incomplete: ", summary.not_evaluated, " ", summary.not_evaluated === 1 ? "item was" : "items were", " not evaluated, because a failure or a missing value keeps CUE from evaluating what depends on it. Fix it and check again."] }) }), documentLevel.some(f => f.status === "failed") && _jsx(Alert, { color: "red", p: "xs", className: "motif-editor-failures", children: _jsx(Stack, { gap: 2, children: documentLevel.filter(f => f.status === "failed").map((f, i) => _jsxs(Text, { size: "sm", children: [f.rule && _jsx(Code, { children: f.rule }), " ", f.pointer && _jsx(Code, { children: f.pointer }), " ", f.message] }, i)) }) }), _jsxs(Tabs, { value: tab, onChange: setTab, children: [_jsx(Tabs.List, { children: tabs.map(t => _jsx(Tabs.Tab, { value: t, children: TAB_LABELS[t] }, t)) }), doc.content && _jsx(Tabs.Panel, { value: "content", pt: "md", children: _jsx(SchemaEditor, { schema: doc.content.schema, value: content, loaded: doc.content.value, errors: contentPlaced.errors, labels: labels, onChange: value => edit({ content: value }) }) }), doc.source !== undefined && _jsx(Tabs.Panel, { value: "source", pt: "md", children: _jsx(Textarea, { autosize: true, minRows: 16, value: draft.source ?? doc.source, onChange: e => edit({ source: e.currentTarget.value }), styles: { input: { fontFamily: "var(--mantine-font-family-monospace)" } } }) }), doc.specification && _jsx(Tabs.Panel, { value: "specification", pt: "md", children: _jsx(Specification, { ...doc.specification, findings: documentLevel }) }), host.context && _jsx(Tabs.Panel, { value: "context", pt: "md", children: _jsxs(Stack, { gap: "xs", children: [_jsx(Text, { size: "sm", c: "dimmed", children: "Supplied by the host application; read-only here." }), _jsx(Facts, { entries: Object.entries(context ?? {}).map(([label, value]) => ({ label, value: String(value) })) })] }) }), doc.presentation && _jsx(Tabs.Panel, { value: "presentation", pt: "md", children: _jsx(Presentation, { ...doc.presentation, value: presentationValue, labels: labels, errors: place(findings, presentationValue, doc.presentation.pointer).errors, onChange: override => edit({ presentation: override }) }) }), _jsx(Tabs.Panel, { value: "preview", pt: "md", children: _jsx(Paper, { withBorder: true, p: "lg", className: "motif-editor-preview", children: _jsx(MarkdownPreview, { children: host.render ? preview : draft.source ?? doc.source ?? "" }) }) })] })] });
}
function SchemaEditor({ schema, value, loaded, errors, labels, onChange }) {
    const normalized = useMemo(() => normalize(schema), [schema]);
    // Hints come from the document as loaded (field order as written), so the
    // layout stays put while the person edits; RJSF's own output is alphabetical.
    const ui = useMemo(() => uiFor(loaded, labels), [loaded, labels]);
    // The specification's constants (adopted requirements) are shown, read-only,
    // but leave with an edit only where the draft already had them.
    const shown = useMemo(() => withConstants(value, normalized), [value, normalized]);
    // Edits go back in the loaded document's key order (RJSF returns schema order).
    return _jsx(Form, { schema: normalized, uiSchema: ui, validator: validator, formData: shown, extraErrors: errors, templates: { WrapIfAdditionalTemplate }, experimental_defaultFormStateBehavior: formDefaults, showErrorList: false, noHtml5Validate: true, noValidate: true, onChange: e => onChange(ordered(withoutConstants(e.formData, value, normalized), loaded)), children: _jsx(_Fragment, {}) });
}
/**
 * An entry of an open map (additionalProperties, a pattern constraint): its key
 * is the field's label, not an editable "Key" box. Only an entry just added
 * (RJSF names it "newKey") gets a box to name it.
 */
function WrapIfAdditionalTemplate(props) {
    const { id, classNames, style, label, schema, readonly, disabled, onKeyRenameBlur, onRemoveProperty, registry, uiSchema, children } = props;
    if (!(ADDITIONAL_PROPERTY_FLAG in schema))
        return _jsx("div", { className: classNames, style: style, children: children });
    const { RemoveButton } = registry.templates.ButtonTemplates;
    return _jsx("div", { className: classNames, style: style, children: _jsxs(Flex, { gap: "xs", align: "end", children: [isNewKey(label) && _jsx(TextInput, { w: 220, label: "Key", defaultValue: label, id: `${id}-key`, name: `${id}-key`, disabled: disabled || readonly, onBlur: readonly ? undefined : onKeyRenameBlur }), _jsx("div", { style: { flex: 1, minWidth: 0 }, children: children }), _jsx(RemoveButton, { id: buttonId(id, "remove"), iconType: "sm", disabled: disabled || readonly, onClick: onRemoveProperty, uiSchema: uiSchema, registry: registry })] }) });
}
function Presentation({ value, defaults, schema, errors, labels, onChange }) {
    const [form, setForm] = useState(value);
    const [override, setOverride] = useState(difference(value, defaults) ?? {});
    return _jsxs(Group, { align: "flex-start", wrap: "nowrap", children: [_jsx("div", { style: { flex: 1, minWidth: 0 }, children: _jsx(SchemaEditor, { schema: schema, value: form, loaded: value, errors: errors, labels: labels, onChange: v => {
                        setForm(v);
                        const o = difference(v, defaults) ?? {};
                        setOverride(o);
                        onChange(o);
                    } }) }), _jsxs(Stack, { w: 260, gap: 4, children: [_jsx(Text, { fw: 600, size: "sm", children: "Override" }), _jsx(Text, { size: "xs", c: "dimmed", children: "Only what differs from the defaults is saved; CUE unifies it with them." }), _jsx(Code, { block: true, children: JSON.stringify(override, null, 1) })] })] });
}
const VIEWS = { readable: "Readable", cue: "CUE", constituents: "Constituents" };
function Specification({ readable, cue, constituents = [], findings }) {
    const views = specificationViews({ readable, cue, constituents });
    const [view, setView] = useState(views[0] ?? "readable");
    const [part, setPart] = useState(constituents[0]?.name ?? "");
    const rules = findings.filter(f => !f.requirement), requirements = findings.filter(f => f.requirement);
    return _jsxs(Stack, { children: [_jsx(Text, { size: "sm", c: "dimmed", children: view === "constituents"
                    ? `Composed from ${constituents.length} ${constituents.length === 1 ? "specification" : "specifications"}: its own source and what it imports. The effective specification is their unification.`
                    : "The effective specification, after composition. Derived, never edited here." }), views.length > 1 && _jsx(SegmentedControl, { w: 110 * views.length, value: view, onChange: setView, data: views.map(v => ({ value: v, label: VIEWS[v] })) }), view === "constituents" && _jsx(Select, { w: 420, value: part, onChange: v => setPart(v ?? part), allowDeselect: false, data: constituents.map(c => c.name), "aria-label": "Constituent", className: "motif-editor-constituent" }), _jsx(ScrollArea.Autosize, { mah: 420, children: _jsx(Code, { block: true, children: view === "cue" ? cue : view === "constituents"
                        ? constituents.find(c => c.name === part)?.cue || "Source not available locally." : readable }) }), rules.length > 0 && _jsxs(_Fragment, { children: [_jsx(Text, { fw: 600, size: "sm", children: "Rules" }), _jsx(Findings, { findings: rules })] }), requirements.length > 0 && _jsxs(_Fragment, { children: [_jsx(Text, { fw: 600, size: "sm", children: "Requirements" }), _jsx(Text, { size: "xs", c: "dimmed", children: "Plain English: not evaluated, assessed outside Motif. They do not make validation incomplete." }), _jsx(Findings, { findings: requirements, className: "motif-editor-requirements" })] })] });
}
function Findings({ findings, className = "motif-editor-findings" }) {
    return _jsx(Table, { className: className, children: _jsx(Table.Tbody, { children: findings.map((f, i) => _jsxs(Table.Tr, { children: [_jsx(Table.Td, { style: { width: 140 }, children: _jsx(Badge, { color: STATUS[f.status].color, variant: "light", style: { overflow: "visible" }, children: STATUS[f.status].label }) }), _jsx(Table.Td, { children: f.rule ? _jsx(Code, { children: f.rule }) : f.pointer ? _jsx(Code, { children: f.pointer }) : "document" }), _jsxs(Table.Td, { children: [f.message, f.assessment !== undefined && f.assessment !== null &&
                                _jsxs(Text, { size: "xs", c: "dimmed", children: ["Assessment: ", JSON.stringify(f.assessment)] })] })] }, i)) }) });
}
