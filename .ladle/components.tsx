import "@mantine/core/styles.layer.css";
import "../motif/interfaces/web/assets/styles.css";
import { MantineProvider } from "@mantine/core";
import type { ReactNode } from "react";
import { configure } from "./themes";

// Each story renders under the theme and density chosen in its controls,
// and in the gallery's light or dark mode.
// Ladle's own types are not imported: its published typings fail strict
// checking, and the provider needs only these two fields.
type GlobalState = { theme: string; control?: Record<string, { value?: unknown }> };

export const Provider = ({ children, globalState }: { children: ReactNode; globalState: GlobalState }) => {
  const value = (name: string) => String(globalState.control?.[name]?.value ?? "");
  return <MantineProvider theme={configure(value("theme"), value("density"))}
    forceColorScheme={globalState.theme === "dark" ? "dark" : "light"}>
    <div style={{ padding: 24, minHeight: "100vh", background: "var(--mantine-color-body)",
      color: "var(--mantine-color-text)", fontFamily: "var(--mantine-font-family)" }}>{children}</div>
  </MantineProvider>;
};
