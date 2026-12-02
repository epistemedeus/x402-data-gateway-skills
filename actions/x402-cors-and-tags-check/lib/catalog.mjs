function asUrl(value) {
  if (typeof value === 'string') return value;
  if (value && typeof value === 'object' && typeof value.url === 'string') return value.url;
  return '';
}

export function normalizeResourceUrl(value) {
  const text = String(value || '').trim();
  if (!text) return '';
  try {
    const url = new URL(text);
    url.hash = '';
    url.hostname = url.hostname.toLowerCase();
    if (url.pathname.length > 1 && url.pathname.endsWith('/')) url.pathname = url.pathname.slice(0, -1);
    return url.href;
  } catch {
    return text;
  }
}

export function catalogEntries(doc) {
  const items = Array.isArray(doc)
    ? doc
    : (doc && (doc.items || doc.resources || (Array.isArray(doc.data) ? doc.data : null))) || [];
  if (!Array.isArray(items)) return [];
  return items.map((item) => {
    if (!item || typeof item !== 'object') return null;
    const url = asUrl(item.resource) || asUrl(item.url) || asUrl(item.resourceUrl);
    const tags = item.tags
      ?? item.resource?.tags
      ?? item.extensions?.bazaar?.tags
      ?? item.extensions?.bazaar?.info?.tags
      ?? null;
    if (!url) return null;
    return { url, tags };
  }).filter(Boolean);
}

export function compareCatalog(resourceUrl, liveTags, doc) {
  const wanted = normalizeResourceUrl(resourceUrl);
  const matches = catalogEntries(doc).filter((entry) => normalizeResourceUrl(entry.url) === wanted);
  if (matches.length === 0) {
    return [{
      severity: 'warning',
      code: 'catalog_miss',
      message: `Catalog has no item for ${resourceUrl}. Live tags were not compared.`,
    }];
  }
  const catalogTags = matches[0].tags;
  const liveJson = JSON.stringify(liveTags ?? null);
  const catalogJson = JSON.stringify(catalogTags ?? null);
  if (liveJson === catalogJson) return [];
  return [{
    severity: 'error',
    code: 'catalog_tag_drift',
    message: `Catalog tags for ${resourceUrl} are ${catalogJson}. Live resource.tags are ${liveJson}. The discovery listing is not the source of truth.`,
  }];
}
