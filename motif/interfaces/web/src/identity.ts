/** Value-level identity composition for applications that own their renderer. */

export type IdentityPalette = {
  paper: string;
  ink: string;
  muted: string;
  line: string;
  accent: string;
  selection: string;
};

export type IdentityTypography = {
  reading: string;
  technical: string;
  math: string;
};

export type IdentityLayout = {
  measure: string;
  space: string;
  navigation: "sidebar" | "tabs";
  collection: "authored" | "inventory" | "table";
  inspector: "beside" | "below";
};

export type IdentityAttention = Record<
  "changed" | "selected" | "refused" | "invalid", "accent" | "strong"
>;

export type Identity = {
  name: string;
  fontSheet?: string;
  palette: IdentityPalette;
  type: IdentityTypography;
  layout: IdentityLayout;
  attention: IdentityAttention;
};

export type IdentitySpecialization = {
  identity: string;
  overrides: {
    palette?: Partial<IdentityPalette>;
    type?: Partial<IdentityTypography>;
    layout?: Partial<IdentityLayout>;
    attention?: Partial<IdentityAttention>;
  };
};

/** Resolve a validated specialization against the supplied identity catalog. */
export function composeIdentity(
  catalog: Readonly<Record<string, Identity>>,
  specialization: IdentitySpecialization,
): Identity {
  const { identity, overrides } = specialization;
  if (!Object.hasOwn(catalog, identity)) {
    throw new RangeError(`Unknown identity: ${identity}`);
  }
  const base = catalog[identity]!;
  return {
    ...base,
    palette: { ...base.palette, ...overrides.palette },
    type: { ...base.type, ...overrides.type },
    layout: { ...base.layout, ...overrides.layout },
    attention: { ...base.attention, ...overrides.attention },
  };
}
