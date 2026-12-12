import { type Finding, type Labels } from "./schema";
/** What the host loads. Each part present adds its tab; nothing else is required. */
export type Editable = {
    title: string;
    /** Structured content, edited by a form generated from its JSON Schema. `pointer`: where it sits in findings. */
    content?: {
        value: unknown;
        schema: object;
        pointer?: string;
    };
    /** Plain text (Markdown), edited as source. */
    source?: string;
    /** Presentation policy: the effective value, the type's defaults, and their schema. Edits save as an override. */
    presentation?: {
        value: unknown;
        defaults: unknown;
        schema: object;
        pointer?: string;
    };
    /**
     * The effective specification, derived and never edited: a readable form and the raw CUE;
     * and its constituents, the specifications it is composed from (its own source and what it imports).
     */
    specification?: {
        readable?: string;
        cue?: string;
        constituents?: {
            name: string;
            cue: string;
        }[];
    };
    findings?: Finding[];
};
/** The editor's whole state: what changed. The override holds only what differs from the defaults. */
export type Draft = {
    content?: unknown;
    source?: string;
    presentation?: unknown;
};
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
export declare function UniversalEditor({ host, labels, debounce }: UniversalEditorProps): import("react").JSX.Element;
