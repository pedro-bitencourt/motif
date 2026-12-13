// Facts: labelled values, as a description list. The caller decides the
// labels and how each value reads; Facts only lays them out, optionally
// leaving out the ones with nothing to say.
import type { ReactNode } from "react";

export type Fact = { label: string; value: ReactNode };

export type FactsProps = {
  entries: Fact[];
  /** Leave out facts whose value is undefined, null or "". */
  hideEmpty?: boolean;
  className?: string;
};

const empty = (value: ReactNode) => value === undefined || value === null || value === "";

export function Facts({ entries, hideEmpty = false, className }: FactsProps) {
  const shown = hideEmpty ? entries.filter(({ value }) => !empty(value)) : entries;
  if (!shown.length) return null;
  return <dl className={className ? `motif-facts ${className}` : "motif-facts"}>
    {shown.map(({ label, value }) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
  </dl>;
}
