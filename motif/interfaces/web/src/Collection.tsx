// Collection: things to choose among. A plain list navigates; items with a
// category group into sections that fold. Selection is the caller's: an
// item with `href` is a real link (the selection lives in the address, so
// cmd-click and Back work), otherwise `onSelect` is called. Which sections
// are folded is the component's own, remembered in the browser. Rows never
// expand: what a selected item is belongs in an inspector.
import { ActionIcon, Menu, Text, TextInput } from "@mantine/core";
import { useLocalStorage } from "@mantine/hooks";
import { type ReactNode, useId, useState } from "react";

export type CollectionAction = { label: string; glyph?: ReactNode } & (
  { href: string; onSelect?: never } | { href?: never; onSelect: () => void }
);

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

export function Collection({
  items, selected, onSelect, label = "", empty = "Nothing here yet.",
  searchable = items.length > 8, storageKey, className,
  collapsible = false, disclosureGlyph, menuGlyph = "⋯",
}: CollectionProps) {
  const [search, setSearch] = useState("");
  const preference = storageKey ?? `motif.folded.${label}`;
  const [folded, setFolded] = useLocalStorage<string[]>({
    key: preference, defaultValue: [],
  });
  const term = search.trim().toLowerCase();
  const shown = items.filter(item =>
    [item.key, item.title, item.subtitle, item.category]
      .some(value => (value ?? "").toLowerCase().includes(term)));
  const grouped = items.some(item => item.category !== undefined);
  const categories = [...new Set(shown.map(item => item.category ?? "Other"))];

  const row = (item: CollectionItem) => {
    const cue = Boolean(item.href || onSelect) && disclosureGlyph;
    const content = <>
      <span className="motif-collection-title">
        {item.glyph && <span className="motif-collection-glyph" aria-hidden>{item.glyph}</span>}
        {item.title}
      </span>
      {item.fact && <span className="motif-collection-fact">{item.fact}</span>}
      {item.subtitle && <span className="motif-collection-subtitle">{item.subtitle}</span>}
      {item.detail && <span className="motif-collection-detail">{item.detail}</span>}
      {cue && <span className="motif-collection-cue" aria-hidden>{cue}</span>}
    </>;
    const current = item.key === selected ? "true" : undefined;
    const select = onSelect && (() => onSelect(item.key));
    const hasActions = Boolean(item.actions?.length);
    const menuLabel = `Actions for ${item.title}`;
    const itemClass = cue ? "motif-collection-item motif-collection-openable" : "motif-collection-item";
    return <li key={item.key} data-flagged={item.flagged || undefined}
      className={hasActions ? "motif-collection-row-with-actions" : undefined}>
      {item.href
        ? <a className={itemClass} href={item.href} aria-current={current} onClick={select} {...item.data}>{content}</a>
        : select
          ? <button type="button" className={itemClass} aria-current={current} onClick={select} {...item.data}>{content}</button>
          : <div className="motif-collection-item" {...item.data}>{content}</div>}
      {hasActions && <Menu withinPortal position="bottom-end" returnFocus>
        <Menu.Target>
          <ActionIcon type="button" variant="subtle" color="gray" className="motif-collection-menu" aria-label={menuLabel} title={menuLabel}>
            <span aria-hidden>{menuGlyph}</span>
          </ActionIcon>
        </Menu.Target>
        <Menu.Dropdown>
          {item.actions?.map(action => action.href !== undefined
            ? <Menu.Item key={action.label} component="a" href={action.href} leftSection={action.glyph}>
              {action.label}
            </Menu.Item>
            : <Menu.Item key={action.label} onClick={action.onSelect} leftSection={action.glyph}>
              {action.label}
            </Menu.Item>)}
        </Menu.Dropdown>
      </Menu>}
    </li>;
  };

  const inventory = <>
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
  </>;

  const classNames = className ? `motif-collection ${className}` : "motif-collection";
  return collapsible
    ? <FoldableInventory className={classNames} label={label || "Inventory"} storageKey={`${preference}.inventory`}>
      {inventory}
    </FoldableInventory>
    : <div className={classNames}>{inventory}</div>;
}

function FoldableInventory({ className, label, storageKey, children }: {
  className: string;
  label: string;
  storageKey: string;
  children: ReactNode;
}) {
  const [closed, setClosed] = useLocalStorage({ key: storageKey, defaultValue: false, getInitialValueInEffect: false });
  const inventoryId = useId();
  return <div className={className} data-folded={closed}>
    <button className="motif-collection-fold" type="button" aria-expanded={!closed}
      aria-controls={inventoryId} aria-label={`${closed ? "Show" : "Hide"} ${label}`}
      onClick={() => setClosed(!closed)}>
      <span aria-hidden>{closed ? "▸" : "▾"}</span> {label}
    </button>
    <div className="motif-collection-inventory" id={inventoryId} hidden={closed}>{children}</div>
  </div>;
}
