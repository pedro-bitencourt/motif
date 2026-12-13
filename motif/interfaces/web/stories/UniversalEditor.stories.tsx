import { type EditorHost, type Finding, UniversalEditor } from "../src/editor";
import { configuration } from "../../../../.ladle/themes";

export default { title: "UniversalEditor", ...configuration };

// A fake host: fixed data and a check that mimics what CUE reports, so the
// stories run without a server. A real host calls Motif's Python package.
const schema = {
  type: "object", additionalProperties: false, required: ["title", "items"],
  properties: {
    title: { type: "string", minLength: 1 },
    items: { type: "array", maxItems: 3, items: { $ref: "#/$defs/Item" } },
    requirements: { type: "object", additionalProperties: { type: "string" } },
  },
  $defs: { Item: { type: "object", required: ["name"], properties: { name: { type: "string" }, done: { type: "boolean" } } } },
};
const value = { title: "Errands", items: [{ name: "Post office", done: true }, { name: "" }], requirements: { "tone.brief": "Keep it short." } };
const viewSchema = {
  type: "object", properties: {
    number_sections: { type: "boolean" },
    sections: { allOf: [{ type: "object" }, { additionalProperties: false, properties: {
      items: { type: "object", properties: { visible: { type: "boolean" }, order: { type: "integer" } } },
    } }] },
  },
};
const view = { number_sections: false, sections: { items: { visible: true, order: 10 } } };

const check = async (draft: { content?: any }): Promise<Finding[]> => {
  const items: any[] = (draft.content ?? value).items ?? [];
  const failed: Finding[] = items.flatMap((item, i) => item.name ? [] :
    [{ status: "failed" as const, pointer: `/list/items/${i}/name`, message: "field is required but not present" }]);
  return [
    ...failed,
    failed.length
      ? { status: "not_evaluated", pointer: "/list", message: "Not evaluated: another value failed.", rule: "unique_names" }
      : { status: "satisfied", pointer: "/list", message: "", rule: "unique_names" },
    { status: "not_evaluated", pointer: "/list/requirements/tone.brief", message: "Keep it short.", rule: "tone.brief",
      assessment: { verdict: "met", by: "a reviewer" }, requirement: true },
  ];
};

const structured: EditorHost = {
  load: async () => ({
    title: "A list (fake host)",
    content: { value, schema, pointer: "/list" },
    presentation: { value: view, defaults: view, schema: viewSchema, pointer: "/view" },
    specification: { readable: "title: Text (required)\nitems: list of Item, at most 3\n  name: text (required)\n  done: yes/no\n", cue: "title!: string\nitems: [...#Item] & list.MaxItems(3)\n",
      constituents: [
        { name: "list", cue: "// list.cue\npackage list\n\nimport reqs \"github.com/pedro-bitencourt/motif/requirements\"\n\n#List: {title!: string, items: [...#Item] & list.MaxItems(3), requirements: reqs.#Requirements}\n" },
        { name: "github.com/pedro-bitencourt/motif/requirements", cue: "// requirements.cue\npackage requirements\n\n#Requirements: [string]: string & strings.MinRunes(1)\n" },
      ] },
    findings: await check({}),
  }),
  check,
  render: async draft => `# ${(draft.content as any)?.title ?? value.title}\n\n| Item | Done |\n| --- | --- |\n${((draft.content as any)?.items ?? value.items).map((i: any) => `| ${i.name} | ${i.done ? "yes" : "no"} |`).join("\n")}\n`,
  save: async () => "Saved (nowhere: a story)",
  context: async () => ({ today: "2027-04-02", owner: "A. Researcher" }),
};

export const Structured = () => <UniversalEditor host={structured} labels={{ items: (item, i) => `${i + 1}. ${item.name || "unnamed"}` }} />;

export const PlainMarkdown = () => <UniversalEditor host={{
  load: async () => ({ title: "A note", source: "# A note\n\nOnly **Source** and **Preview**: nothing else is supplied.\n" }),
}} />;

// A host that fails: a rejected load replaces the editor with an error; a
// rejected save shows above the tabs. Neither hangs.
export const FailedLoad = () => <UniversalEditor host={{ load: () => Promise.reject(new Error("HTTP 503: the host is unavailable")) }} />;

export const FailedSave = () => <UniversalEditor host={{ ...structured, save: () => Promise.reject(new Error("permission denied")) }} />;
