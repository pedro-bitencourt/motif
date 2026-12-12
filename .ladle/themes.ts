// Representative Mantine configurations for previewing stories. They are
// examples of what an application's theme can do, not the applications'
// themes, which stay in their own repositories.
import { createTheme, mergeThemeOverrides, type MantineThemeOverride } from "@mantine/core";

export const themes: Record<string, MantineThemeOverride> = {
  Mantine: createTheme({}),
  Editorial: createTheme({
    fontFamily: "Inter, system-ui, sans-serif",
    headings: { fontFamily: "Georgia, serif", fontWeight: "500" },
    primaryColor: "red",
    defaultRadius: "xs",
  }),
  Technical: createTheme({
    fontFamily: "ui-sans-serif, system-ui, sans-serif",
    fontFamilyMonospace: "ui-monospace, Menlo, monospace",
    primaryColor: "teal",
    defaultRadius: "md",
  }),
};

export const densities: Record<string, MantineThemeOverride> = {
  Comfortable: createTheme({}),
  Compact: createTheme({
    spacing: { xs: "4px", sm: "6px", md: "12px", lg: "16px", xl: "24px" },
    fontSizes: { xs: "11px", sm: "13px", md: "14px", lg: "16px", xl: "18px" },
  }),
};

export const configure = (theme: string, density: string) =>
  mergeThemeOverrides(themes[theme] ?? themes.Mantine, densities[density] ?? densities.Comfortable);

// Every story file spreads these into its default export, so the gallery
// shows theme and density controls beside each story.
export const configuration = {
  argTypes: {
    theme: { options: Object.keys(themes), control: { type: "radio" }, defaultValue: "Mantine" },
    density: { options: Object.keys(densities), control: { type: "radio" }, defaultValue: "Comfortable" },
  },
};
