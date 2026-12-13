import { Button } from "@mantine/core";
import { useState } from "react";
import { type JsonSchema, SchemaForm, defaultsOf } from "../src";
import { configuration } from "../../../../.ladle/themes";

export default { title: "SchemaForm", ...configuration };

const frame = { maxWidth: 420 };

const schema: JsonSchema = {
  properties: {
    title: { type: "string", description: "What the note is called." },
    kind: { type: "string", enum: ["observation", "question", "decision"], default: "observation" },
    tags: { type: "array", items: { enum: ["methods", "data", "writing"] } },
    priority: { type: "integer", default: 2 },
    weight: { type: "number" },
    archived: { type: "boolean" },
    body: { type: "string", format: "markdown" },
    query: { type: "string", format: "code", title: "Query" },
  },
  required: ["title"],
};

// Every input kind. The form reports changes; submitting is the caller's.
export function Inputs() {
  const [values, setValues] = useState<Record<string, unknown>>({});
  const [sent, setSent] = useState("");
  return <div style={frame}>
    <SchemaForm schema={schema} values={values} mb="sm"
      onChange={(name, value) => setValues({ ...values, [name]: value })} />
    <Button onClick={() => setSent(JSON.stringify({ ...defaultsOf(schema), ...values }, null, 2))}>Run</Button>
    {sent && <pre>{sent}</pre>}
  </div>;
}

// A property supplied by the page (here, the selected project) is omitted.
export function Omitted() {
  const [values, setValues] = useState<Record<string, unknown>>({});
  return <div style={frame}>
    <SchemaForm values={values} omit={["project"]}
      schema={{ properties: { project: { type: "string" }, message: { type: "string" } } }}
      onChange={(name, value) => setValues({ ...values, [name]: value })} />
  </div>;
}
