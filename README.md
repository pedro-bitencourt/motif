# Motif

A small, curated React library on Mantine, shared by Fieldbook and pedrOS,
and the place to learn how their interfaces are built. It is not a
framework: each application keeps its own presentation system and UI
runtime, and Motif holds only the components and patterns both actually
use. Its success shows in consumer code, not in Motif.

| Document | What it covers |
| --- | --- |
| [docs/vocabulary.md](docs/vocabulary.md) | What components, layouts, patterns, representations and controls mean |
| [docs/styling.md](docs/styling.md) | Themes, typography, spacing and defaults through Mantine |
| [docs/composition.md](docs/composition.md) | How the pieces fit together |
| `npm run gallery` | Motif Studio: every component live, under several Mantine configurations |

## Three rules

Every addition satisfies all three: it has a concrete consumer (the
extracting change switches an app to it and deletes the app's copy); it
names no Fieldbook or pedrOS concept; and it reduces maintenance or
conceptual complexity somewhere.

## Use

Add the dependency pinned to a tag; the lockfile records the commit.

    npm install github:pedro-bitencourt/motif#v0.1.0

```tsx
import { Collection } from "motif";
import "motif/styles.css"; // optional defaults; your own CSS wins

<Collection items={items} selected={selected} onSelect={setSelected} />
```

Mantine and React are peer dependencies: the app's own copies are used,
under the app's own `MantineProvider` and theme.

## Develop

`dist/` is committed, so installing needs no build. After changing `src/`,
run `npm run build` and commit `dist/`; `npm run check` (types, `dist/`
current, gallery build) runs on every push.

To try a change inside an app before tagging, link it and keep one React:

    cd ~/Motif && npm link
    cd <app frontend> && npm link motif

and in the app's `vite.config.ts`:

    resolve: { dedupe: ["react", "react-dom", "@mantine/core", "@mantine/hooks"] }

Release by tagging (`git tag v0.x.y && git push --tags`) and bumping the
pin in the apps that adopt the change.
