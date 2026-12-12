# Styling

Appearance comes from Mantine, configured by each application. Motif ships
no theme and no settings system, and its components respect whatever theme
the application provides.

| Mantine mechanism | Use it for |
| --- | --- |
| `createTheme` and `MantineProvider` | Colors, typography, spacing, radius, shadows, breakpoints for the whole app |
| `Component.extend({ defaultProps })` | Defaults such as button variant or input size |
| Styles API (`classNames`, `styles`) | Adjusting one part of one component |
| CSS variables (`--mantine-spacing-sm`, `--mantine-color-dimmed`, …) | Custom CSS that follows the theme |
| `mergeThemeOverrides` | Layering shared defaults, an app's identity and personal overrides |
| Color scheme manager | Light and dark, and remembering the choice |

Motif components style through Mantine props first. Where a stylesheet is
simpler, `motif/styles.css` provides defaults that read only Mantine
variables and sit in `@layer motif`, so any unlayered application CSS
overrides them. Each component exposes stable class names
(`motif-collection-item`, `motif-collection-fact`, …) and state as
attributes (`aria-current`, `aria-expanded`, `data-flagged`) for the
application to style. Motif never introduces a competing set of tokens.

## Using the defaults

Import `motif/styles.css` after Mantine's styles and before the
application's own, so every Motif component has working defaults even when
an application's overrides drift, and the application's CSS only needs to
hold genuine overrides. The defaults cover layout; how labels and values
read stays the application's.

An application that imports Mantine's CSS per component must include the
components Motif draws with. The table lists them.

| Motif component | Mantine styles it needs |
| --- | --- |
| Collection | `Text`, `Input` (search field) |
| Facts | none |
| SchemaForm | `Stack`, `Text`, `Input`, `InlineInput`, `Switch`, `SegmentedControl`, `NumberInput`, `Combobox`, `Popover`, `Pill`, `PillsInput` |
| UniversalEditor | All of Mantine's core styles (RJSF's Mantine theme uses most inputs), plus `@mantine/dates` for date widgets |
