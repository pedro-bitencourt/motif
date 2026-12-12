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
