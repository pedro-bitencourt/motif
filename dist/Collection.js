import { Fragment as _Fragment, jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
// Collection: things to choose among. A plain list navigates; items with a
// category group into sections that fold. Selection is the caller's: an
// item with `href` is a real link (the selection lives in the address, so
// cmd-click and Back work), otherwise `onSelect` is called. Which sections
// are folded is the component's own, remembered in the browser. Rows never
// expand: what a selected item is belongs in an inspector.
import { Text, TextInput } from "@mantine/core";
import { useLocalStorage } from "@mantine/hooks";
import { useState } from "react";
export function Collection({ items, selected, onSelect, label = "", empty = "Nothing here yet.", searchable = items.length > 8, storageKey, className, }) {
    const [search, setSearch] = useState("");
    const [folded, setFolded] = useLocalStorage({
        key: storageKey ?? `motif.folded.${label}`, defaultValue: [],
    });
    const term = search.trim().toLowerCase();
    const shown = items.filter(item => [item.key, item.title, item.subtitle, item.category]
        .some(value => (value ?? "").toLowerCase().includes(term)));
    const grouped = items.some(item => item.category !== undefined);
    const categories = [...new Set(shown.map(item => item.category ?? "Other"))];
    const row = (item) => {
        const content = _jsxs(_Fragment, { children: [_jsx("span", { className: "motif-collection-title", children: item.title }), item.fact && _jsx("span", { className: "motif-collection-fact", children: item.fact }), item.subtitle && _jsx("span", { className: "motif-collection-subtitle", children: item.subtitle }), item.detail && _jsx("span", { className: "motif-collection-detail", children: item.detail })] });
        const current = item.key === selected ? "true" : undefined;
        const select = onSelect && (() => onSelect(item.key));
        return _jsx("li", { "data-flagged": item.flagged || undefined, children: item.href
                ? _jsx("a", { className: "motif-collection-item", href: item.href, "aria-current": current, onClick: select, ...item.data, children: content })
                : select
                    ? _jsx("button", { type: "button", className: "motif-collection-item", "aria-current": current, onClick: select, ...item.data, children: content })
                    : _jsx("div", { className: "motif-collection-item", ...item.data, children: content }) }, item.key);
    };
    return _jsxs("div", { className: className ? `motif-collection ${className}` : "motif-collection", children: [searchable && _jsx(TextInput, { className: "motif-collection-search", size: "xs", mb: "xs", placeholder: label ? `Find in ${label.toLowerCase()}…` : "Find…", "aria-label": label ? `Find in ${label}` : "Find", value: search, onChange: event => setSearch(event.currentTarget.value) }), items.length === 0 && _jsx(Text, { className: "motif-collection-empty", size: "sm", c: "dimmed", children: empty }), grouped ? categories.map(category => {
                const open = !folded.includes(category) || term !== "";
                const members = shown.filter(item => (item.category ?? "Other") === category);
                return _jsxs("section", { className: "motif-collection-group", children: [_jsxs("button", { type: "button", className: "motif-collection-category", "aria-expanded": open, onClick: () => setFolded(open ? [...folded, category] : folded.filter(name => name !== category)), children: [_jsx("span", { "aria-hidden": true, children: open ? "▾" : "▸" }), " ", category, _jsx("span", { className: "motif-collection-count", children: members.length })] }), open && _jsx("ul", { className: "motif-collection-items", children: members.map(row) })] }, category);
            }) : items.length > 0 && _jsx("ul", { className: "motif-collection-items", children: shown.map(row) })] });
}
