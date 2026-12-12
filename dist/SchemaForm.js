import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
// SchemaForm: a form derived from a JSON schema, one typed Mantine input per
// property. Values and what happens on submit are the caller's: the form
// reports each change and draws no button, so each application keeps its
// own way of running an action and showing the outcome.
import { MultiSelect, NumberInput, SegmentedControl, Stack, Switch, Text, Textarea, TextInput, } from "@mantine/core";
const humanize = (name) => (name.charAt(0).toUpperCase() + name.slice(1)).replace(/_/g, " ");
export function SchemaField({ name, schema, value, onChange, required }) {
    const label = schema.title ?? humanize(name);
    const common = { label, description: schema.description, withAsterisk: required };
    const text = (event) => onChange(event.currentTarget.value);
    if (schema.items?.enum)
        return _jsx(MultiSelect, { ...common, data: schema.items.enum, value: (value ?? []), onChange: onChange });
    if (schema.enum)
        return _jsxs(Stack, { gap: 4, children: [_jsxs(Text, { size: "sm", fw: 500, children: [label, required && " *"] }), schema.description && _jsx(Text, { size: "xs", c: "dimmed", children: schema.description }), _jsx(SegmentedControl, { data: schema.enum.map(option => ({ value: option, label: humanize(option) })), value: String(value ?? ""), onChange: onChange })] });
    if (schema.format === "markdown")
        return _jsx(Textarea, { ...common, autosize: true, minRows: 8, value: String(value ?? ""), onChange: text });
    if (schema.format === "code")
        return _jsx(Textarea, { ...common, autosize: true, minRows: 3, styles: { input: { fontFamily: "var(--mantine-font-family-monospace)" } }, value: String(value ?? ""), onChange: text });
    if (schema.type === "integer" || schema.type === "number")
        return _jsx(NumberInput, { ...common, allowDecimal: schema.type === "number", value: value ?? "", onChange: onChange });
    if (schema.type === "boolean")
        return _jsx(Switch, { label: label, description: schema.description, checked: Boolean(value), onChange: event => onChange(event.currentTarget.checked) });
    return _jsx(TextInput, { ...common, value: String(value ?? ""), onChange: text });
}
export function SchemaForm({ schema, values, onChange, omit = [], ...stack }) {
    const fields = Object.entries(schema.properties ?? {}).filter(([name]) => !omit.includes(name));
    if (!fields.length)
        return null;
    return _jsx(Stack, { gap: "sm", ...stack, children: fields.map(([name, property]) => _jsx(SchemaField, { name: name, schema: property, value: values[name] ?? property.default, required: schema.required?.includes(name), onChange: value => onChange(name, value) }, name)) });
}
/** The schema's declared defaults, for callers that submit them explicitly. */
export const defaultsOf = (schema) => Object.fromEntries(Object.entries(schema.properties ?? {})
    .filter(([, property]) => property.default !== undefined && property.default !== null)
    .map(([name, property]) => [name, property.default]));
