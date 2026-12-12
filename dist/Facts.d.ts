import type { ReactNode } from "react";
export type Fact = {
    label: string;
    value: ReactNode;
};
export type FactsProps = {
    entries: Fact[];
    /** Leave out facts whose value is undefined, null or "". */
    hideEmpty?: boolean;
    className?: string;
};
export declare function Facts({ entries, hideEmpty, className }: FactsProps): import("react").JSX.Element | null;
