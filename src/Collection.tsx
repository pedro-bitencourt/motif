// Collection: things to choose among. A plain list navigates; items with a
// category group into sections that fold. Selection is the caller's: an
// item with `href` is a real link (the selection lives in the address, so
// cmd-click and Back work), otherwise `onSelect` is called. Which sections
// are folded is the component's own, remembered in the browser. Rows never
// expand: what a selected item is belongs in an inspector.
import { Text, TextInput } from "@mantine/core";
import { useLocalStorage } from "@mantine/hooks";
import { type ReactNode, useState } from "react";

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

export function Collection({
  items, selected, onSelect, label = "", empty = "Nothing here yet.",
  searchable = items.length > 8, storageKey, className,
}: CollectionProps) {
  const [search, setSearch] = useState("");
  const [folded, setFolded] = useLocalStorage<string[]>({
    key: storageKey ?? `motif.folded.${label}`, defaultValue: [],
  });
  const term = search.trim().toLowerCase();
  const shown = items.filter(item =>
    [item.key, item.title, item.subtitle, item.category]
      .some(value => (value ?? "").toLowerCase().includes(term)));
  const grouped = items.some(item => item.category !== undefined);
  const categories = [...new Set(shown.map(item => item.category ?? "Other"))];

  const row = (item: CollectionItem) => {
    const content = <>
      <span className="motif-collection-title">{item.title}</span>
      {item.fact && <span className="motif-collection-fact">{item.fact}</span>}
      {item.subtitle && <span className="motif-collection-subtitle">{item.subtitle}</span>}
      {item.detail && <span className="motif-collection-detail">{item.detail}</span>}
    </>;
    const current = item.key === selected ? "true" : undefined;
    const select = onSelect && (() => onSelect(item.key));
    return <li key={item.key} data-flagged={item.flagged || undefined}>
      {item.href
        ? <a className="motif-collection-item" href={item.href} aria-current={current} onClick={select} {...item.data}>{content}</a>
        : select
          ? <button type="button" className="motif-collection-item" aria-current={current} onClick={select} {...item.data}>{content}</button>
          : <div className="motif-collection-item" {...item.data}>{content}</div>}
    </li>;
  };

  return <div className={className ? `motif-collection ${className}` : "motif-collection"}>
    {searchable && <TextInput className="motif-collection-search" size="xs" mb="xs"
      placeholder={label ? `Find in ${label.toLowerCase()}…` : "Find…"}
      aria-label={label ? `Find in ${label}` : "Find"} value={search}
      onChange={event => setSearch(event.currentTarget.value)} />}
    {items.length === 0 && <Text className="motif-collection-empty" size="sm" c="dimmed">{empty}</Text>}
    {grouped ? categories.map(category => {
      const open = !folded.includes(category) || term !== "";
      const members = shown.filter(item => (item.category ?? "Other") === category);
      return <section key={category} className="motif-collection-group">
        <button type="button" className="motif-collection-category" aria-expanded={open}
          onClick={() => setFolded(open ? [...folded, category] : folded.filter(name => name !== category))}>
          <span aria-hidden>{open ? "▾" : "▸"}</span> {category}
          <span className="motif-collection-count">{members.length}</span>
        </button>
        {open && <ul className="motif-collection-items">{members.map(row)}</ul>}
      </section>;
    }) : items.length > 0 && <ul className="motif-collection-items">{shown.map(row)}</ul>}
  </div>;
}
