import { useState } from "react";
import { Collection, type CollectionItem } from "../src";
import { configuration } from "../../../../.ladle/themes";

export default { title: "Collection", ...configuration };

const frame = { maxWidth: 300 };

// A plain list that selects through a callback.
export function List() {
  const [selected, setSelected] = useState<string | null>("measurement");
  const items = ["identification", "measurement", "validation"].map(key => ({ key, title: key }));
  return <div style={frame}><Collection label="Notes" items={items} selected={selected} onSelect={setSelected} /></div>;
}

// Items with categories fold into sections; facts sit in a quiet column.
// More than eight items bring a search field.
export function Grouped() {
  const [selected, setSelected] = useState<string | null>(null);
  const items: CollectionItem[] = [
    ...["Plants", "Lines", "Substations", "Utilities", "Counties"].map(title =>
      ({ key: title, title, category: "Sources", fact: "v3" })),
    ...["Corridors", "Crossings", "Outages", "Prices"].map(title =>
      ({ key: title, title, category: "Built", fact: "v1" })),
  ];
  return <div style={frame}>
    <Collection label="Datasets" items={items} selected={selected} onSelect={setSelected} />
  </div>;
}

// Real links: the selection lives in the address, so cmd-click opens a tab.
// Subtitles, descriptions and a flagged item.
export function Links() {
  const items: CollectionItem[] = [
    { key: "atlas", title: "Atlas", subtitle: "~/projects/atlas", detail: "A survey of coastal wetlands.", href: "#atlas" },
    { key: "ledger", title: "Ledger", subtitle: "~/projects/ledger", detail: "Household accounts, reconciled monthly.", href: "#ledger" },
    { key: "archive", title: "Archive", subtitle: "~/projects/archive", detail: "Its root no longer exists.", flagged: true, href: "#archive" },
  ];
  return <div style={frame}><Collection label="Projects" items={items} selected="ledger" /></div>;
}

// Nothing to choose from.
export function Empty() {
  return <div style={frame}><Collection label="Datasets" items={[]} /></div>;
}
