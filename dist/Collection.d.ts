import { type ReactNode } from "react";
export type CollectionItem = {
    key: string;
    title: string;
    /** A secondary line, such as a path. */
    subtitle?: string;
    /** A longer description, clamped by the stylesheet. */
    detail?: string;
    /** A quiet trailing fact, such as a version. */
    fact?: string;
    category?: string;
    /** Something about this item needs attention. */
    flagged?: boolean;
    href?: string;
    /** Data attributes for the item's element, e.g. a marker tooling looks for. */
    data?: Record<`data-${string}`, string | boolean | undefined>;
};
export type CollectionProps = {
    items: CollectionItem[];
    selected?: string | null;
    onSelect?: (key: string) => void;
    /** Names the collection for search and folding. */
    label?: string;
    empty?: ReactNode;
    /** Defaults to on for more than eight items. */
    searchable?: boolean;
    /** Where folded sections are remembered; defaults to one key per label. */
    storageKey?: string;
    className?: string;
};
export declare function Collection({ items, selected, onSelect, label, empty, searchable, storageKey, className, }: CollectionProps): import("react").JSX.Element;
