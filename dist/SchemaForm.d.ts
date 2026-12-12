import { type StackProps } from "@mantine/core";
export type PropertySchema = {
    type?: string;
    title?: string;
    /** Shown under the label. */
    description?: string;
    default?: unknown;
    enum?: string[];
    items?: {
        enum?: string[];
    };
    /** "markdown" or "code" make a multi-line text area. */
    format?: string;
};
export type JsonSchema = {
    properties?: Record<string, PropertySchema>;
    required?: string[];
};
export type SchemaFieldProps = {
    name: string;
    schema: PropertySchema;
    value: unknown;
    onChange: (value: unknown) => void;
    required?: boolean;
};
export declare function SchemaField({ name, schema, value, onChange, required }: SchemaFieldProps): import("react").JSX.Element;
export type SchemaFormProps = Omit<StackProps, "onChange"> & {
    schema: JsonSchema;
    values: Record<string, unknown>;
    onChange: (name: string, value: unknown) => void;
    /** Properties supplied some other way, not asked of the person. */
    omit?: string[];
};
export declare function SchemaForm({ schema, values, onChange, omit, ...stack }: SchemaFormProps): import("react").JSX.Element | null;
/** The schema's declared defaults, for callers that submit them explicitly. */
export declare const defaultsOf: (schema: JsonSchema) => Record<string, unknown>;
