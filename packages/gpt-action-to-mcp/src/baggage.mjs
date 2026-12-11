const REF = /^[A-Za-z0-9._:-]{1,64}$/;

export function cleanBaggage(input) {
  const source = input && typeof input === "object" && !Array.isArray(input) ? input : {};
  const out = {};
  if (source.hop === 0 || source.hop === 1 || source.hop === 2) out.hop = source.hop;
  if (typeof source.ref === "string" && REF.test(source.ref)) out.ref = source.ref;
  return out;
}
