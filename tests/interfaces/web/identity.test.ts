import assert from "node:assert/strict";
import test from "node:test";
import { composeIdentity, type Identity } from "../../../motif/interfaces/web/src/identity.ts";

const paper: Identity = {
  name: "Paper",
  palette: {
    paper: "#FAF6EC", ink: "#28241C", muted: "#665E50",
    line: "#C8BCA6", accent: "#9B3427", selection: "#F0E1CE",
  },
  type: { reading: "Georgia", technical: "Menlo", math: "STIX Two Math" },
  layout: {
    measure: "70rem", space: "1.5rem", navigation: "sidebar",
    collection: "inventory", inspector: "beside",
  },
  attention: {
    changed: "accent", selected: "accent", refused: "accent", invalid: "accent",
  },
};

test("identity composition applies sparse overrides without changing the base", () => {
  const identity = composeIdentity({ paper }, {
    identity: "paper",
    overrides: { layout: { collection: "table" }, attention: { selected: "strong" } },
  });
  assert.equal(identity.layout.collection, "table");
  assert.equal(identity.layout.inspector, "beside");
  assert.equal(identity.attention.selected, "strong");
  assert.deepEqual(identity.palette, paper.palette);
  assert.notEqual(identity.palette, paper.palette);
  assert.equal(paper.layout.collection, "inventory");
  assert.equal(paper.attention.selected, "accent");
});

test("an unknown identity fails without falling through to prototype properties", () => {
  assert.throws(
    () => composeIdentity({ paper }, { identity: "constructor", overrides: {} }),
    /Unknown identity/,
  );
});
