// UniversalEditor: one editor for any document, showing only the tabs the host
// supplies what for. It knows no domain: the host loads the document, checks
// and renders drafts (CUE behind a server, typically) and saves with its own
// authority. Motif never persists anything.
import {
  Alert, Badge, Button, Code, Flex, Group, Paper, ScrollArea, SegmentedControl, Select, Stack, Table, Tabs, Text, Textarea, TextInput,
  Title,
} from "@mantine/core";
import Form from "@rjsf/mantine";
import { ADDITIONAL_PROPERTY_FLAG, buttonId, type RJSFSchema, type WrapIfAdditionalTemplateProps } from "@rjsf/utils";
import { customizeValidator } from "@rjsf/validator-ajv8";
import Ajv2020 from "ajv/dist/2020.js";
import { useEffect, useMemo, useRef, useState } from "react";
import { Facts } from "../Facts";
import { MarkdownPreview } from "./markdown";
import {
  attempt, difference, type Finding, formDefaults, isNewKey, type Labels, normalize, ordered, place, type Status, summarize,
  specificationViews, type Tab, tabsFor, uiFor, withConstants, withoutConstants,
} from "./schema";

/** What the host loads. Each part present adds its tab; nothing else is required. */
export type Editable = {
  title: string;
  /** Structured content, edited by a form generated from its JSON Schema. `pointer`: where it sits in findings. */
  content?: { value: unknown; schema: object; pointer?: string };
  /** Plain text (Markdown), edited as source. */
  source?: string;
  /** Presentation policy: the effective value, the type's defaults, and their schema. Edits save as an override. */
  presentation?: { value: unknown; defaults: unknown; schema: object; pointer?: string };
  /**
   * The effective specification, derived and never edited: a readable form and the raw CUE;
   * and its constituents, the specifications it is composed from (its own source and what it imports).
   */
  specification?: { readable?: string; cue?: string; constituents?: { name: string; cue: string }[] };
  findings?: Finding[];
};

/** The editor's whole state: what changed. The override holds only what differs from the defaults. */
export type Draft = { content?: unknown; source?: string; presentation?: unknown };

/** The host interface: plain functions. Only `load` is required. */
export type EditorHost = {
  load: () => Promise<Editable>;
  check?: (draft: Draft) => Promise<Finding[]>;
  /** Markdown for the preview. */
  render?: (draft: Draft) => Promise<string>;
  /** The host's authorized save. Absent: no save button. Returns a status line. */
  save?: (draft: Draft) => Promise<string | void>;
  context?: () => Promise<Record<string, unknown>>;
};

export type UniversalEditorProps = {
  host: EditorHost;
  /** Item labels by field path, e.g. { "workstreams/milestones": "title" }. */
  labels?: Labels;
  /** Milliseconds between the last edit and the check. */
  debounce?: number;
};

// CUE exports JSON Schema draft 2020-12; RJSF's default Ajv knows draft-07.
// RJSF never validates here (noValidate): CUE is the only judge.
const validator = customizeValidator({ AjvClass: Ajv2020 as never });

const TAB_LABELS: Record<Tab, string> = {
  content: "Content", source: "Source", specification: "Specification", context: "Context",
  presentation: "Presentation", preview: "Preview",
};
const STATUS: Record<Status, { label: string; color: string }> = {
  failed: { label: "failed", color: "red" },
  satisfied: { label: "satisfied", color: "green" },
  not_evaluated: { label: "not evaluated", color: "gray" },
};

export function UniversalEditor({ host, labels, debounce = 350 }: UniversalEditorProps) {
  const [doc, setDoc] = useState<Editable>();
  const [draft, setDraft] = useState<Draft>({});
  const [findings, setFindings] = useState<Finding[]>([]);
  const [preview, setPreview] = useState("");
  const [context, setContext] = useState<Record<string, unknown>>();
  const [status, setStatus] = useState("");
  const [tab, setTab] = useState<string | null>(null);
  // A host function that throws or rejects shows here, never as a silent hang.
  const [loadError, setLoadError] = useState("");
  const [hostError, setHostError] = useState("");
  const [saving, setSaving] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  const call = async <T,>(what: string, run: () => Promise<T>, then: (value: T) => void) => {
    const r = await attempt(run);
    if (r.ok) then(r.value);
    else setHostError(`${what} failed: ${r.error}`);
    return r.ok;
  };

  useEffect(() => {
    attempt(host.load).then(r => {
      if (!r.ok) return setLoadError(r.error);
      const d = r.value;
      setDoc(d);
      setFindings(d.findings ?? []);
      setTab(tabsFor(d, host)[0] ?? null);
      if (host.render) call("Rendering", () => host.render!({}), setPreview);
    });
    if (host.context) call("Loading the context", host.context, setContext);
  }, [host]);

  const edit = (change: Draft) => {
    const next = { ...draft, ...change };
    setDraft(next);
    setStatus("");
    clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      setHostError("");
      if (host.check) call("Checking", () => host.check!(next), setFindings);
      if (host.render) call("Rendering", () => host.render!(next), setPreview);
    }, debounce);
  };
  const save = async () => {
    setSaving(true);
    setHostError("");
    await call("Saving", () => host.save!(draft), r => setStatus(r || "Saved"));
    setSaving(false);
  };

  if (loadError) return <Alert color="red" title="The document could not be loaded" className="motif-editor-error">
    <Text size="sm">{loadError}</Text>
  </Alert>;
  if (!doc) return <Text c="dimmed">Loading…</Text>;
  const tabs = tabsFor(doc, host);
  const content = draft.content ?? doc.content?.value;
  const contentPlaced = doc.content ? place(findings, content, doc.content.pointer) : { errors: {}, placed: [] };
  const presentationValue = doc.presentation?.value;
  const summary = summarize(findings);
  const documentLevel = findings.filter(f => !contentPlaced.placed.includes(f));

  return <Stack gap="sm" className="motif-editor">
    <Group justify="space-between" wrap="nowrap">
      <Title order={3}>{doc.title}</Title>
      <Group gap="xs">
        {(Object.keys(STATUS) as Status[]).map(s => summary[s] ? <Badge key={s} color={STATUS[s].color} variant="light">
          {summary[s]} {STATUS[s].label}</Badge> : null)}
        {summary.requirements > 0 && <Badge color="gray" variant="outline" title="Not evaluated: assessed outside Motif">
          {summary.requirements} {summary.requirements === 1 ? "requirement" : "requirements"}</Badge>}
        {status && <Text size="xs" c="dimmed">{status}</Text>}
        {host.save && <Button size="xs" onClick={save} loading={saving}>Save</Button>}
      </Group>
    </Group>
    {hostError && <Alert color="red" p="xs" className="motif-editor-error" withCloseButton onClose={() => setHostError("")}>
      <Text size="sm">{hostError}</Text>
    </Alert>}
    {summary.incomplete && <Alert color="yellow" p="xs" className="motif-editor-incomplete">
      <Text size="sm">Validation may be incomplete: {summary.not_evaluated} {summary.not_evaluated === 1 ? "item was" : "items were"} not
        evaluated, because a failure or a missing value keeps CUE from evaluating what depends on it. Fix it and check again.</Text>
    </Alert>}
    {documentLevel.some(f => f.status === "failed") && <Alert color="red" p="xs" className="motif-editor-failures">
      <Stack gap={2}>{documentLevel.filter(f => f.status === "failed").map((f, i) =>
        <Text key={i} size="sm">{f.rule && <Code>{f.rule}</Code>} {f.pointer && <Code>{f.pointer}</Code>} {f.message}</Text>)}</Stack>
    </Alert>}
    <Tabs value={tab} onChange={setTab}>
      <Tabs.List>{tabs.map(t => <Tabs.Tab key={t} value={t}>{TAB_LABELS[t]}</Tabs.Tab>)}</Tabs.List>

      {doc.content && <Tabs.Panel value="content" pt="md">
        <SchemaEditor schema={doc.content.schema} value={content} loaded={doc.content.value} errors={contentPlaced.errors} labels={labels}
          onChange={value => edit({ content: value })} />
      </Tabs.Panel>}

      {doc.source !== undefined && <Tabs.Panel value="source" pt="md">
        <Textarea autosize minRows={16} value={draft.source ?? doc.source} onChange={e => edit({ source: e.currentTarget.value })}
          styles={{ input: { fontFamily: "var(--mantine-font-family-monospace)" } }} />
      </Tabs.Panel>}

      {doc.specification && <Tabs.Panel value="specification" pt="md">
        <Specification {...doc.specification} findings={documentLevel} />
      </Tabs.Panel>}

      {host.context && <Tabs.Panel value="context" pt="md">
        <Stack gap="xs">
          <Text size="sm" c="dimmed">Supplied by the host application; read-only here.</Text>
          <Facts entries={Object.entries(context ?? {}).map(([label, value]) => ({ label, value: String(value) }))} />
        </Stack>
      </Tabs.Panel>}

      {doc.presentation && <Tabs.Panel value="presentation" pt="md">
        <Presentation {...doc.presentation} value={presentationValue} labels={labels}
          errors={place(findings, presentationValue, doc.presentation.pointer).errors}
          onChange={override => edit({ presentation: override })} />
      </Tabs.Panel>}

      <Tabs.Panel value="preview" pt="md">
        {/* GitHub-flavoured Markdown; raw HTML is escaped, so a document cannot inject script. */}
        <Paper withBorder p="lg" className="motif-editor-preview">
          <MarkdownPreview>{host.render ? preview : draft.source ?? doc.source ?? ""}</MarkdownPreview>
        </Paper>
      </Tabs.Panel>
    </Tabs>
  </Stack>;
}

function SchemaEditor({ schema, value, loaded, errors, labels, onChange }: {
  schema: object; value: unknown; loaded: unknown; errors: object; labels?: Labels; onChange: (value: unknown) => void;
}) {
  const normalized = useMemo(() => normalize(schema as Record<string, unknown>) as RJSFSchema, [schema]);
  // Hints come from the document as loaded (field order as written), so the
  // layout stays put while the person edits; RJSF's own output is alphabetical.
  const ui = useMemo(() => uiFor(loaded, labels), [loaded, labels]);
  // The specification's constants (adopted requirements) are shown, read-only,
  // but leave with an edit only where the draft already had them.
  const shown = useMemo(() => withConstants(value, normalized), [value, normalized]);
  // Edits go back in the loaded document's key order (RJSF returns schema order).
  return <Form schema={normalized} uiSchema={ui} validator={validator} formData={shown} extraErrors={errors as never}
    templates={{ WrapIfAdditionalTemplate }} experimental_defaultFormStateBehavior={formDefaults} showErrorList={false}
    noHtml5Validate noValidate onChange={e => onChange(ordered(withoutConstants(e.formData, value, normalized), loaded))}>
    <></>
  </Form>;
}

/**
 * An entry of an open map (additionalProperties, a pattern constraint): its key
 * is the field's label, not an editable "Key" box. Only an entry just added
 * (RJSF names it "newKey") gets a box to name it.
 */
function WrapIfAdditionalTemplate(props: WrapIfAdditionalTemplateProps) {
  const { id, classNames, style, label, schema, readonly, disabled, onKeyRenameBlur, onRemoveProperty, registry, uiSchema, children } = props;
  if (!(ADDITIONAL_PROPERTY_FLAG in schema)) return <div className={classNames} style={style}>{children}</div>;
  const { RemoveButton } = registry.templates.ButtonTemplates;
  return <div className={classNames} style={style}>
    <Flex gap="xs" align="end">
      {isNewKey(label) && <TextInput w={220} label="Key" defaultValue={label} id={`${id}-key`} name={`${id}-key`}
        disabled={disabled || readonly} onBlur={readonly ? undefined : onKeyRenameBlur} />}
      <div style={{ flex: 1, minWidth: 0 }}>{children}</div>
      <RemoveButton id={buttonId(id, "remove")} iconType="sm" disabled={disabled || readonly} onClick={onRemoveProperty}
        uiSchema={uiSchema} registry={registry} />
    </Flex>
  </div>;
}

function Presentation({ value, defaults, schema, errors, labels, onChange }: {
  value: unknown; defaults: unknown; schema: object; errors: object; labels?: Labels; onChange: (override: unknown) => void;
}) {
  const [form, setForm] = useState(value);
  const [override, setOverride] = useState(difference(value, defaults) ?? {});
  return <Group align="flex-start" wrap="nowrap">
    <div style={{ flex: 1, minWidth: 0 }}>
      <SchemaEditor schema={schema} value={form} loaded={value} errors={errors} labels={labels} onChange={v => {
        setForm(v);
        const o = difference(v, defaults) ?? {};
        setOverride(o);
        onChange(o);
      }} />
    </div>
    <Stack w={260} gap={4}>
      <Text fw={600} size="sm">Override</Text>
      <Text size="xs" c="dimmed">Only what differs from the defaults is saved; CUE unifies it with them.</Text>
      <Code block>{JSON.stringify(override, null, 1)}</Code>
    </Stack>
  </Group>;
}

const VIEWS: Record<string, string> = { readable: "Readable", cue: "CUE", constituents: "Constituents" };

function Specification({ readable, cue, constituents = [], findings }: {
  readable?: string; cue?: string; constituents?: { name: string; cue: string }[]; findings: Finding[];
}) {
  const views = specificationViews({ readable, cue, constituents });
  const [view, setView] = useState(views[0] ?? "readable");
  const [part, setPart] = useState(constituents[0]?.name ?? "");
  const rules = findings.filter(f => !f.requirement), requirements = findings.filter(f => f.requirement);
  return <Stack>
    <Text size="sm" c="dimmed">{view === "constituents"
      ? `Composed from ${constituents.length} ${constituents.length === 1 ? "specification" : "specifications"}: its own source and what it imports. The effective specification is their unification.`
      : "The effective specification, after composition. Derived, never edited here."}</Text>
    {views.length > 1 && <SegmentedControl w={110 * views.length} value={view} onChange={setView}
      data={views.map(v => ({ value: v, label: VIEWS[v] }))} />}
    {view === "constituents" && <Select w={420} value={part} onChange={v => setPart(v ?? part)} allowDeselect={false}
      data={constituents.map(c => c.name)} aria-label="Constituent" className="motif-editor-constituent" />}
    <ScrollArea.Autosize mah={420}><Code block>{view === "cue" ? cue : view === "constituents"
      ? constituents.find(c => c.name === part)?.cue || "Source not available locally." : readable}</Code></ScrollArea.Autosize>
    {rules.length > 0 && <>
      <Text fw={600} size="sm">Rules</Text>
      <Findings findings={rules} />
    </>}
    {requirements.length > 0 && <>
      <Text fw={600} size="sm">Requirements</Text>
      <Text size="xs" c="dimmed">Plain English: not evaluated, assessed outside Motif. They do not make validation incomplete.</Text>
      <Findings findings={requirements} className="motif-editor-requirements" />
    </>}
  </Stack>;
}

function Findings({ findings, className = "motif-editor-findings" }: { findings: Finding[]; className?: string }) {
  return <Table className={className}>
    <Table.Tbody>{findings.map((f, i) => <Table.Tr key={i}>
      <Table.Td style={{ width: 140 }}><Badge color={STATUS[f.status].color} variant="light" style={{ overflow: "visible" }}>{STATUS[f.status].label}</Badge></Table.Td>
      <Table.Td>{f.rule ? <Code>{f.rule}</Code> : f.pointer ? <Code>{f.pointer}</Code> : "document"}</Table.Td>
      <Table.Td>{f.message}{f.assessment !== undefined && f.assessment !== null &&
        <Text size="xs" c="dimmed">Assessment: {JSON.stringify(f.assessment)}</Text>}</Table.Td>
    </Table.Tr>)}</Table.Tbody>
  </Table>;
}
