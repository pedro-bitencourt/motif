import { Facts } from "../src";
import { configuration } from "../../../../.ladle/themes";

export default { title: "Facts", ...configuration };

// Labelled values; the caller formats each value.
export function Labelled() {
  return <div style={{ maxWidth: 560 }}><Facts entries={[
    { label: "Grain", value: "corridor" },
    { label: "Key", value: <code>corridor_id</code> },
    { label: "Observations", value: "12,842" },
    { label: "Variables", value: "18" },
  ]} /></div>;
}

// Technical detail: facts with nothing to say are left out.
export function HideEmpty() {
  return <div style={{ maxWidth: 560 }}><Facts hideEmpty entries={[
    { label: "Published", value: "2026-12-10 21:44" },
    { label: "Run", value: "a82f19c0d4" },
    { label: "Reviewer", value: null },
    { label: "Content digest", value: "2463fa208529" },
  ]} /></div>;
}
