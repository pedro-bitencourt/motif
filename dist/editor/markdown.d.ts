import { type ReactElement } from "react";
import remarkGfm from "remark-gfm";
export declare const remarkPlugins: (typeof remarkGfm)[];
export declare function MarkdownPreview({ children }: {
    children: string;
}): ReactElement;
