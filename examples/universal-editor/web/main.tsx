// The example host page: lists the documents and gives each the same editor.
// The host is four plain functions over the example server; nothing here
// knows what a plan or a codebook is.
import "@mantine/core/styles.css";
import "@mantine/dates/styles.css";
import "motif/styles.css";
import { Box, Container, Group, MantineProvider, Paper } from "@mantine/core";
import { Collection } from "motif";
import { type EditorHost, UniversalEditor } from "motif/editor";
import { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";

type Listed = { id: string; title: string; render: boolean; context: boolean };
const identity = `${import.meta.env.BASE_URL}identity/`;
const get = (url: string) => fetch(url).then(r => r.json());
const post = (url: string, body: unknown) =>
  fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then(r => r.json());

function hostFor({ id, render, context }: Listed): EditorHost {
  return {
    load: () => get(`/api/load?id=${id}`),
    check: draft => post("/api/check", { id, draft }),
    render: render ? draft => post("/api/render", { id, draft }).then(r => r.markdown) : undefined,
    save: draft => post("/api/save", { id, draft }).then(r => r.status),
    context: context ? () => get(`/api/context?id=${id}`) : undefined,
  };
}

function Page() {
  const [documents, setDocuments] = useState<Listed[]>([]);
  const id = new URLSearchParams(location.search).get("id") ?? "sample-plan";
  useEffect(() => { get("/api/documents").then(setDocuments); }, []);
  const listed = documents.find(d => d.id === id);
  const host = useMemo(() => listed && hostFor(listed), [listed]);
  return <Container size="xl" py="md">
    <Group align="flex-start" wrap="nowrap">
      <Paper withBorder w={230} p={4}>
        <picture>
          <source media="(width < 48em)" srcSet={`${identity}motif-mark-24.svg`} />
          <Box component="img" src={`${identity}motif-logo.svg`} alt="Motif"
            display="block" w={{ base: 24, sm: "100%" }} h="auto" bg="#F6F2E9" />
        </picture>
        <Collection label="Documents" selected={id} collapsible disclosureGlyph="›"
          items={documents.map(({ id, title }) => ({
            key: id,
            title,
            href: `?id=${encodeURIComponent(id)}`,
            actions: [{ label: "Inspect source", href: `/api/load?id=${encodeURIComponent(id)}` }],
          }))} />
      </Paper>
      <div style={{ flex: 1, minWidth: 0 }}>{host && <UniversalEditor key={id} host={host} />}</div>
    </Group>
  </Container>;
}

createRoot(document.getElementById("root")!).render(<MantineProvider><Page /></MantineProvider>);
