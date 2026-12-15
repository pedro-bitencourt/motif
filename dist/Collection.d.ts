import { type ReactNode } from "react";
export type CollectionAction = {
    label: string;
    glyph?: ReactNode;
} & ({
    href: string;
    onSelect?: never;
} | {
    href?: never;
    onSelect: () => void;
});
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
    /** An already-resolved, decorative glyph. The title names the row. */
    glyph?: ReactNode;
    /** Secondary actions supplied by the caller. */
    actions?: readonly CollectionAction[];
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
    /** Fold the inventory independently of its caller's selection. */
    collapsible?: boolean;
    /** An optional decorative cue for rows that open or select something. */
    disclosureGlyph?: ReactNode;
    /** A decorative replacement for the ordinary ellipsis affordance. */
    menuGlyph?: ReactNode;
};
export declare function Collection({ items, selected, onSelect, label, empty, searchable, storageKey, className, collapsible, disclosureGlyph, menuGlyph, }: CollectionProps): import("react").JSX.Element;
