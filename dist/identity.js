/** Value-level identity composition for applications that own their renderer. */
/** Resolve a validated specialization against the supplied identity catalog. */
export function composeIdentity(catalog, specialization) {
    const { identity, overrides } = specialization;
    if (!Object.hasOwn(catalog, identity)) {
        throw new RangeError(`Unknown identity: ${identity}`);
    }
    const base = catalog[identity];
    return {
        ...base,
        palette: { ...base.palette, ...overrides.palette },
        type: { ...base.type, ...overrides.type },
        layout: { ...base.layout, ...overrides.layout },
        attention: { ...base.attention, ...overrides.attention },
    };
}
