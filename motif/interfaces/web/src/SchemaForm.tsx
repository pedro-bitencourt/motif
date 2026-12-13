// SchemaForm: a form derived from a JSON schema, one typed Mantine input per
// property. Values and what happens on submit are the caller's: the form
// reports each change and draws no button, so each application keeps its
// own way of running an action and showing the outcome.
import {
  MultiSelect, NumberInput, SegmentedControl, Stack, type StackProps, Switch, Text, Textarea, TextInput,
} from "@mantine/core";

export type PropertySchema = {
  type?: string;
  title?: string;
  /** Shown under the label. */
  description?: string;
  default?: unknown;
  enum?: string[];
  items?: { enum?: string[] };
  /** "markdown" or "code" make a multi-line text area. */
  format?: string;
};

export type JsonSchema = { properties?: Record<string, PropertySchema>; required?: string[] };

const humanize = (name: string) => (name.charAt(0).toUpperCase() + name.slice(1)).replace(/_/g, " ");

export type SchemaFieldProps = {
  name: string;
  schema: PropertySchema;
  value: unknown;
  onChange: (value: unknown) => void;
  required?: boolean;
};

export function SchemaField({ name, schema, value, onChange, required }: SchemaFieldProps) {
  const label = schema.title ?? humanize(name);
  const common = { label, description: schema.description, withAsterisk: required };
  const text = (event: { currentTarget: { value: string } }) => onChange(event.currentTarget.value);
  if (schema.items?.enum) return <MultiSelect {...common} data={schema.items.enum}
    value={(value ?? []) as string[]} onChange={onChange} />;
  if (schema.enum) return <Stack gap={4}>
    <Text size="sm" fw={500}>{label}{required && " *"}</Text>
    {schema.description && <Text size="xs" c="dimmed">{schema.description}</Text>}
    <SegmentedControl data={schema.enum.map(option => ({ value: option, label: humanize(option) }))}
      value={String(value ?? "")} onChange={onChange} />
  </Stack>;
  if (schema.format === "markdown") return <Textarea {...common} autosize minRows={8}
    value={String(value ?? "")} onChange={text} />;
  if (schema.format === "code") return <Textarea {...common} autosize minRows={3}
    styles={{ input: { fontFamily: "var(--mantine-font-family-monospace)" } }}
    value={String(value ?? "")} onChange={text} />;
  if (schema.type === "integer" || schema.type === "number") return <NumberInput {...common}
    allowDecimal={schema.type === "number"} value={value as number | string | undefined ?? ""} onChange={onChange} />;
  if (schema.type === "boolean") return <Switch label={label} description={schema.description}
    checked={Boolean(value)} onChange={event => onChange(event.currentTarget.checked)} />;
  return <TextInput {...common} value={String(value ?? "")} onChange={text} />;
}

export type SchemaFormProps = Omit<StackProps, "onChange"> & {
  schema: JsonSchema;
  values: Record<string, unknown>;
  onChange: (name: string, value: unknown) => void;
  /** Properties supplied some other way, not asked of the person. */
  omit?: string[];
};

export function SchemaForm({ schema, values, onChange, omit = [], ...stack }: SchemaFormProps) {
  const fields = Object.entries(schema.properties ?? {}).filter(([name]) => !omit.includes(name));
  if (!fields.length) return null;
  return <Stack gap="sm" {...stack}>
    {fields.map(([name, property]) => <SchemaField key={name} name={name} schema={property}
      value={values[name] ?? property.default} required={schema.required?.includes(name)}
      onChange={value => onChange(name, value)} />)}
  </Stack>;
}

/** The schema's declared defaults, for callers that submit them explicitly. */
export const defaultsOf = (schema: JsonSchema): Record<string, unknown> =>
  Object.fromEntries(Object.entries(schema.properties ?? {})
    .filter(([, property]) => property.default !== undefined && property.default !== null)
    .map(([name, property]) => [name, property.default]));
