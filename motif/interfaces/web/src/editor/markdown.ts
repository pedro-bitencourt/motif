// The preview's Markdown: GitHub-flavoured (tables, task lists, strikethrough)
// through remark-gfm. Raw HTML is never rendered: react-markdown escapes it,
// and no rehype-raw is added, so a document cannot inject markup or script.
import { createElement, type ReactElement } from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

export const remarkPlugins = [remarkGfm];

export function MarkdownPreview({ children }: { children: string }): ReactElement {
  return createElement(Markdown, { remarkPlugins }, children);
}
