import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
const empty = (value) => value === undefined || value === null || value === "";
export function Facts({ entries, hideEmpty = false, className }) {
    const shown = hideEmpty ? entries.filter(({ value }) => !empty(value)) : entries;
    if (!shown.length)
        return null;
    return _jsx("dl", { className: className ? `motif-facts ${className}` : "motif-facts", children: shown.map(({ label, value }) => _jsxs("div", { children: [_jsx("dt", { children: label }), _jsx("dd", { children: value })] }, label)) });
}
