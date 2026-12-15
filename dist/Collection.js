import { Fragment as _Fragment, jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
// Collection: things to choose among. A plain list navigates; items with a
// category group into sections that fold. Selection is the caller's: an
// item with `href` is a real link (the selection lives in the address, so
// cmd-click and Back work), otherwise `onSelect` is called. Which sections
// are folded is the component's own, remembered in the browser. Rows never
// expand: what a selected item is belongs in an inspector.
import { ActionIcon, Menu, Text, TextInput } from "@mantine/core";
import { useLocalStorage } from "@mantine/hooks";
import { useId, useState } from "react";
export function Collection({ items, selected, onSelect, label = "", empty = "Nothing here yet.", searchable = items.length > 8, storageKey, className, collapsible = false, disclosureGlyph, menuGlyph = "⋯", }) {
    const [search, setSearch] = useState("");
    const preference = storageKey ?? `motif.folded.${label}`;
    const [folded, setFolded] = useLocalStorage({
        key: preference, defaultValue: [],
    });
    const term = search.trim().toLowerCase();
    const shown = items.filter(item => [item.key, item.title, item.subtitle, item.category]
        .some(value => (value ?? "").toLowerCase().includes(term)));
    const grouped = items.some(item => item.category !== undefined);
    const categories = [...new Set(shown.map(item => item.category ?? "Other"))];
    const row = (item) => {
        const cue = Boolean(item.href || onSelect) && disclosureGlyph;
        const content = _jsxs(_Fragment, { children: [_jsxs("span", { className: "motif-collection-title", children: [item.glyph && _jsx("span", { className: "motif-collection-glyph", "aria-hidden": true, children: item.glyph }), item.title] }), item.fact && _jsx("span", { className: "motif-collection-fact", children: item.fact }), item.subtitle && _jsx("span", { className: "motif-collection-subtitle", children: item.subtitle }), item.detail && _jsx("span", { className: "motif-collection-detail", children: item.detail }), cue && _jsx("span", { className: "motif-collection-cue", "aria-hidden": true, children: cue })] });
        const current = item.key === selected ? "true" : undefined;
        const select = onSelect && (() => onSelect(item.key));
        const hasActions = Boolean(item.actions?.length);
        const menuLabel = `Actions for ${item.title}`;
        const itemClass = cue ? "motif-collection-item motif-collection-openable" : "motif-collection-item";
        return _jsxs("li", { "data-flagged": item.flagged || undefined, className: hasActions ? "motif-collection-row-with-actions" : undefined, children: [item.href
                    ? _jsx("a", { className: itemClass, href: item.href, "aria-current": current, onClick: select, ...item.data, children: content })
                    : select
                        ? _jsx("button", { type: "button", className: itemClass, "aria-current": current, onClick: select, ...item.data, children: content })
                        : _jsx("div", { className: "motif-collection-item", ...item.data, children: content }), hasActions && _jsxs(Menu, { withinPortal: true, position: "bottom-end", returnFocus: true, children: [_jsx(Menu.Target, { children: _jsx(ActionIcon, { type: "button", variant: "subtle", color: "gray", className: "motif-collection-menu", "aria-label": menuLabel, title: menuLabel, children: _jsx("span", { "aria-hidden": true, children: menuGlyph }) }) }), _jsx(Menu.Dropdown, { children: item.actions?.map(action => action.href !== undefined
                                ? _jsx(Menu.Item, { component: "a", href: action.href, leftSection: action.glyph, children: action.label }, action.label)
                                : _jsx(Menu.Item, { onClick: action.onSelect, leftSection: action.glyph, children: action.label }, action.label)) })] })] }, item.key);
    };
    const inventory = _jsxs(_Fragment, { children: [searchable && _jsx(TextInput, { className: "motif-collection-search", size: "xs", mb: "xs", placeholder: label ? `Find in ${label.toLowerCase()}…` : "Find…", "aria-label": label ? `Find in ${label}` : "Find", value: search, onChange: event => setSearch(event.currentTarget.value) }), items.length === 0 && _jsx(Text, { className: "motif-collection-empty", size: "sm", c: "dimmed", children: empty }), grouped ? categories.map(category => {
                const open = !folded.includes(category) || term !== "";
                const members = shown.filter(item => (item.category ?? "Other") === category);
                return _jsxs("section", { className: "motif-collection-group", children: [_jsxs("button", { type: "button", className: "motif-collection-category", "aria-expanded": open, onClick: () => setFolded(open ? [...folded, category] : folded.filter(name => name !== category)), children: [_jsx("span", { "aria-hidden": true, children: open ? "▾" : "▸" }), " ", category, _jsx("span", { className: "motif-collection-count", children: members.length })] }), open && _jsx("ul", { className: "motif-collection-items", children: members.map(row) })] }, category);
            }) : items.length > 0 && _jsx("ul", { className: "motif-collection-items", children: shown.map(row) })] });
    const classNames = className ? `motif-collection ${className}` : "motif-collection";
    return collapsible
        ? _jsx(FoldableInventory, { className: classNames, label: label || "Inventory", storageKey: `${preference}.inventory`, children: inventory })
        : _jsx("div", { className: classNames, children: inventory });
}
function FoldableInventory({ className, label, storageKey, children }) {
    const [closed, setClosed] = useLocalStorage({ key: storageKey, defaultValue: false, getInitialValueInEffect: false });
    const inventoryId = useId();
    return _jsxs("div", { className: className, "data-folded": closed, children: [_jsxs("button", { className: "motif-collection-fold", type: "button", "aria-expanded": !closed, "aria-controls": inventoryId, "aria-label": `${closed ? "Show" : "Hide"} ${label}`, onClick: () => setClosed(!closed), children: [_jsx("span", { "aria-hidden": true, children: closed ? "▸" : "▾" }), " ", label] }), _jsx("div", { className: "motif-collection-inventory", id: inventoryId, hidden: closed, children: children })] });
}
