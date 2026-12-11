import { classifyUrl, fetchPublic } from './http.mjs';

const SOCIALS = [
  ['linkedin', /linkedin\.com/i],
  ['x', /(?:twitter\.com|x\.com)/i],
  ['github', /github\.com/i],
  ['facebook', /facebook\.com/i],
  ['instagram', /instagram\.com/i],
  ['youtube', /(?:youtube\.com|youtu\.be)/i],
  ['tiktok', /tiktok\.com/i],
];

const TECH_NEEDLES = [
  ['stripe', /stripe\.com|js\.stripe/i],
  ['cloudflare', /cloudflare|cdnjs\.cloudflare/i],
  ['shopify', /cdn\.shopify|myshopify/i],
  ['wordpress', /wp-content|wp-includes|wordpress/i],
  ['next', /\/_next\//i],
  ['vite', /\/@vite|vite\/client/i],
  ['segment', /segment\.com|cdn\.segment/i],
  ['hubspot', /hs-scripts|hubspot/i],
  ['intercom', /intercom/i],
  ['recaptcha', /recaptcha/i],
  ['google_tag_manager', /googletagmanager|gtag\/js/i],
  ['webflow', /webflow/i],
  ['sentry', /sentry\.io|browser\.sentry/i],
];

const PAGE_EVENT = 'page-extracted';
export const DEFAULT_PAGE_URL = 'https://example.com';

export const OUTPUT_KEYS = [
  'url',
  'finalUrl',
  'status',
  'title',
  'metaDescription',
  'canonicalUrl',
  'markdown',
  'wordCount',
  'jsonLd',
  'emails',
  'socialLinks',
  'contactLinks',
  'pricingSignals',
  'techSignals',
  'agentReadiness',
  'charged',
  'error',
];

export function isValidExtraction(item) {
  return item?.error == null
    && Number.isInteger(item.status)
    && item.status >= 200
    && item.status < 300;
}

export function toDatasetItem(item) {
  const out = {};
  for (const key of OUTPUT_KEYS) out[key] = item[key];
  return out;
}

export function clampInt(value, fallback, min, max) {
  const number = Number(value);
  if (!Number.isInteger(number)) return fallback;
  return Math.min(max, Math.max(min, number));
}

export function normalizeUrlList(value, max = 500) {
  const raw = Array.isArray(value) ? value : [];
  const seen = new Set();
  const accepted = [];
  let dropped = 0;
  for (const item of raw) {
    const text = String(item ?? '').trim();
    if (!text || seen.has(text)) continue;
    seen.add(text);
    if (accepted.length >= max) {
      dropped += 1;
      continue;
    }
    accepted.push(text);
  }
  return { accepted, dropped };
}

export function resolveInputUrls(input, max = 500) {
  const singular = typeof input?.url === 'string' ? input.url.trim() : '';
  const listed = Array.isArray(input?.urls) ? normalizeUrlList(input.urls, max) : null;
  if (singular) {
    const accepted = listed ? listed.accepted : [];
    const onlyDefault = accepted.length === 1 && accepted[0] === DEFAULT_PAGE_URL;
    if (accepted.length === 0 || (onlyDefault && singular !== DEFAULT_PAGE_URL)) {
      return normalizeUrlList([singular], max);
    }
    if (singular === DEFAULT_PAGE_URL && accepted.some((item) => item !== DEFAULT_PAGE_URL)) {
      return listed;
    }
    return normalizeUrlList([singular, ...accepted], max);
  }
  if (listed) return listed;
  return normalizeUrlList([DEFAULT_PAGE_URL], max);
}

function decodeEntities(text) {
  return text
    .replace(/&nbsp;/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;|&apos;/g, "'");
}

function stripTags(text) {
  return text.replace(/<[^>]+>/g, ' ');
}

export function htmlToMarkdown(html) {
  let src = String(html)
    .replace(/<script[\s\S]*?<\/script>/gi, '')
    .replace(/<style[\s\S]*?<\/style>/gi, '')
    .replace(/<noscript[\s\S]*?<\/noscript>/gi, '')
    .replace(/<svg[\s\S]*?<\/svg>/gi, '');
  src = src.replace(/<h([1-6])[^>]*>([\s\S]*?)<\/h\1>/gi, (_, level, inner) => {
    return `\n${'#'.repeat(Number(level))} ${decodeEntities(stripTags(inner)).replace(/\s+/g, ' ').trim()}\n`;
  });
  src = src.replace(/<a\s+[^>]*href=["']([^"']+)["'][^>]*>([\s\S]*?)<\/a>/gi, (_, href, text) => {
    const label = decodeEntities(stripTags(text)).replace(/\s+/g, ' ').trim() || href;
    return `[${label}](${href})`;
  });
  src = src.replace(/<li[^>]*>([\s\S]*?)<\/li>/gi, (_, inner) => `\n- ${decodeEntities(stripTags(inner)).replace(/\s+/g, ' ').trim()}`);
  src = src.replace(/<br\s*\/?>/gi, '\n');
  src = src.replace(/<\/(p|div|section|article|tr|h[1-6]|ul|ol|table)>/gi, '\n');
  src = stripTags(src);
  src = decodeEntities(src).replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
  if (src.length > 60_000) return { markdown: src.slice(0, 60_000), truncated: true };
  return { markdown: src, truncated: false };
}

export function extractJsonLd(html) {
  const blocks = [];
  let invalid = 0;
  const re = /<script[^>]*type=["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/gi;
  for (const match of String(html).matchAll(re)) {
    try {
      blocks.push(JSON.parse(match[1].trim()));
    } catch {
      invalid += 1;
    }
  }
  return { blocks, invalid };
}

function metaContent(html, key) {
  const patterns = [
    new RegExp(`<meta[^>]+(?:name|property)=["']${key}["'][^>]+content=["']([^"']*)["'][^>]*>`, 'i'),
    new RegExp(`<meta[^>]+content=["']([^"']*)["'][^>]+(?:name|property)=["']${key}["'][^>]*>`, 'i'),
  ];
  for (const pattern of patterns) {
    const match = html.match(pattern);
    if (match) return decodeEntities(match[1]).trim();
  }
  return null;
}

function titleOf(html) {
  const match = html.match(/<title[^>]*>([\s\S]*?)<\/title>/i);
  if (!match) return null;
  const title = decodeEntities(stripTags(match[1])).replace(/\s+/g, ' ').trim();
  return title || null;
}

function canonicalOf(html, base) {
  const match = html.match(/<link[^>]+rel=["']canonical["'][^>]*>/i);
  if (!match) return null;
  const href = match[0].match(/href=["']([^"']+)["']/i)?.[1];
  if (!href) return null;
  try {
    return new URL(href, base).href;
  } catch {
    return href;
  }
}

function collectOffers(node, out) {
  if (!node || typeof node !== 'object' || out.length >= 20) return;
  if (Array.isArray(node)) {
    for (const item of node) collectOffers(item, out);
    return;
  }
  const type = node['@type'];
  const offerType = Array.isArray(type) ? type.includes('Offer') : type === 'Offer';
  if ((offerType || node.price != null) && node.price != null && typeof node !== 'string') {
    out.push({
      price: String(node.price),
      priceCurrency: node.priceCurrency ? String(node.priceCurrency) : null,
      name: node.name ? String(node.name) : null,
    });
  }
  for (const value of Object.values(node)) {
    if (value && typeof value === 'object') collectOffers(value, out);
  }
}

function absoluteLinks(html, base) {
  const links = [];
  const re = /<a\s+[^>]*href=["']([^"']+)["'][^>]*>([\s\S]*?)<\/a>/gi;
  for (const match of html.matchAll(re)) {
    let href;
    try {
      href = new URL(match[1], base);
    } catch {
      continue;
    }
    if (href.protocol !== 'http:' && href.protocol !== 'https:' && href.protocol !== 'mailto:') continue;
    links.push({
      href: href.href,
      text: decodeEntities(stripTags(match[2])).replace(/\s+/g, ' ').trim(),
    });
  }
  return links;
}

function emailsFrom(html) {
  const found = new Set();
  const re = /[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi;
  for (const match of html.matchAll(re)) {
    const email = match[0].toLowerCase();
    if (/\.(png|jpe?g|gif|webp|svg|css|js)$/i.test(email)) continue;
    found.add(email);
    if (found.size >= 25) break;
  }
  return [...found];
}

function socialsFrom(links) {
  const found = [];
  const seen = new Set();
  for (const link of links) {
    if (link.href.startsWith('mailto:')) continue;
    const network = SOCIALS.find(([, pattern]) => pattern.test(link.href))?.[0];
    if (!network || seen.has(link.href)) continue;
    seen.add(link.href);
    found.push({ network, url: link.href });
    if (found.length >= 25) break;
  }
  return found;
}

function contactsFrom(links) {
  const found = [];
  const seen = new Set();
  for (const link of links) {
    const haystack = `${link.href} ${link.text}`.toLowerCase();
    const hit = link.href.startsWith('mailto:') || /contact|\/about|support/.test(haystack);
    if (!hit || seen.has(link.href)) continue;
    seen.add(link.href);
    found.push({ url: link.href, text: link.text });
    if (found.length >= 25) break;
  }
  return found;
}

function pricingFrom(html, links, jsonLd) {
  const pricingLinks = [];
  const seen = new Set();
  for (const link of links) {
    const haystack = `${link.href} ${link.text}`.toLowerCase();
    if (!/pricing|\/plans|subscribe|\/buy/.test(haystack) || seen.has(link.href)) continue;
    seen.add(link.href);
    pricingLinks.push({ url: link.href, text: link.text });
    if (pricingLinks.length >= 15) break;
  }
  const visible = decodeEntities(stripTags(html));
  const examples = [];
  const money = /(?:\$|€|£)\s?\d[\d,]*(?:\.\d{2})?|\b\d[\d,]*(?:\.\d{2})?\s?(?:USD|EUR|GBP)\b/gi;
  for (const match of visible.matchAll(money)) {
    examples.push(match[0].replace(/\s+/g, ' ').trim());
    if (examples.length >= 8) break;
  }
  const schemaOffers = [];
  for (const block of jsonLd) collectOffers(block, schemaOffers);
  return {
    pricingLinks,
    currencyMentions: examples.length,
    currencyExamples: examples,
    schemaOffers,
  };
}

function techFrom(html, headers) {
  const detected = [];
  const blob = `${html}\n${[...headers].map(([key, value]) => `${key}: ${value}`).join('\n')}`;
  for (const [name, pattern] of TECH_NEEDLES) {
    if (pattern.test(blob)) detected.push(name);
  }
  const generator = metaContent(html, 'generator');
  if (generator && /wordpress/i.test(generator) && !detected.includes('wordpress')) detected.push('wordpress');
  return {
    generator,
    server: headers.get('server'),
    poweredBy: headers.get('x-powered-by'),
    detected,
  };
}

function linked(html, needles) {
  return needles.some((needle) => html.toLowerCase().includes(needle.toLowerCase()));
}

function baseItem(url) {
  return {
    url,
    finalUrl: null,
    status: null,
    contentType: null,
    title: null,
    metaDescription: null,
    canonicalUrl: null,
    markdown: '',
    markdownTruncated: false,
    wordCount: 0,
    jsonLd: [],
    jsonLdInvalidCount: 0,
    emails: [],
    socialLinks: [],
    contactLinks: [],
    pricingSignals: { pricingLinks: [], currencyMentions: 0, currencyExamples: [], schemaOffers: [] },
    techSignals: { generator: null, server: null, poweredBy: null, detected: [] },
    agentReadiness: {
      llmsTxt: { linked: false, status: null },
      aiCatalog: { linked: false, status: null },
      mcp: { linked: false, status: null },
    },
    error: null,
    charged: false,
    fetchedAt: new Date().toISOString(),
  };
}

async function probe(origin, path, options) {
  const result = await fetchPublic(new URL(path, origin).href, {
    ...options,
    readBody: false,
    maxBytes: 1024,
    accept: '*/*',
  });
  return result.status;
}

async function extractPage(pageUrl, settings, options) {
  const fetched = await fetchPublic(pageUrl, options);
  const item = baseItem(pageUrl);
  item.finalUrl = fetched.finalUrl || pageUrl;
  item.status = fetched.status;
  item.error = fetched.error;
  if (fetched.error || fetched.body == null) return item;
  const html = fetched.body;
  item.contentType = fetched.headers.get('content-type');
  item.title = titleOf(html);
  item.metaDescription = metaContent(html, 'description') || metaContent(html, 'og:description');
  item.canonicalUrl = canonicalOf(html, item.finalUrl);
  const markdown = htmlToMarkdown(html);
  item.markdown = markdown.markdown;
  item.markdownTruncated = markdown.truncated;
  item.wordCount = markdown.markdown ? markdown.markdown.split(/\s+/).filter(Boolean).length : 0;
  const jsonLd = extractJsonLd(html);
  item.jsonLd = jsonLd.blocks;
  item.jsonLdInvalidCount = jsonLd.invalid;
  const links = absoluteLinks(html, item.finalUrl);
  if (settings.extractContacts) {
    item.emails = emailsFrom(html);
    item.socialLinks = socialsFrom(links);
    item.contactLinks = contactsFrom(links);
  }
  if (settings.extractPricing) item.pricingSignals = pricingFrom(html, links, jsonLd.blocks);
  if (settings.extractTechSignals) item.techSignals = techFrom(html, fetched.headers);
  item.agentReadiness.llmsTxt.linked = linked(html, ['llms.txt']);
  item.agentReadiness.aiCatalog.linked = linked(html, ['ai-catalog.json']);
  item.agentReadiness.mcp.linked = linked(html, ['/mcp', 'mcp.json', '/.well-known/mcp']);
  if (fetched.status != null) {
    const origin = new URL(item.finalUrl).origin;
    const [llmsStatus, catalogStatus, mcpStatus] = await Promise.all([
      probe(origin, '/llms.txt', options),
      probe(origin, '/.well-known/ai-catalog.json', options),
      probe(origin, '/mcp', options),
    ]);
    item.agentReadiness.llmsTxt.status = llmsStatus;
    item.agentReadiness.aiCatalog.status = catalogStatus;
    item.agentReadiness.mcp.status = mcpStatus;
  }
  return item;
}

function roomFor(result, eventName) {
  const room = result?.chargeableWithinLimit?.[eventName];
  return typeof room === 'number' ? room : Number.POSITIVE_INFINITY;
}

export async function run(input, runtime, options = {}) {
  const fetchOptions = {
    fetchImpl: options.fetchImpl || globalThis.fetch,
    allowLoopback: options.allowLoopback === true,
  };
  const items = [];
  async function record(item) {
    const stored = toDatasetItem(item);
    items.push(stored);
    await runtime.pushData(stored);
  }
  const { accepted, dropped } = resolveInputUrls(input, 500);
  if (accepted.length === 0) throw new Error('Add at least one URL.');
  if (dropped > 0) runtime.log.warning(`Dropped ${dropped} URLs over the 500 URL cap.`);
  const settings = {
    extractContacts: input?.extractContacts !== false,
    extractPricing: input?.extractPricing !== false,
    extractTechSignals: input?.extractTechSignals !== false,
    maxConcurrency: clampInt(input?.maxConcurrency, 5, 1, 10),
  };
  const planned = [];
  for (const raw of accepted) {
    const classified = classifyUrl(raw, fetchOptions);
    if (!classified.ok) {
      const item = baseItem(raw);
      item.error = classified.reason;
      await record(item);
      continue;
    }
    planned.push(classified.url.href);
  }
  runtime.log.info(`Fetching ${planned.length} pages.`);
  let budget = null;
  let validPages = 0;
  let stop = false;
  let index = 0;
  while (index < planned.length && !stop) {
    const room = budget == null ? Number.POSITIVE_INFINITY : roomFor(budget, PAGE_EVENT);
    if (budget != null && room < 1) break;
    const size = Math.min(
      settings.maxConcurrency,
      planned.length - index,
      budget == null ? settings.maxConcurrency : room,
    );
    const wave = planned.slice(index, index + size);
    index += wave.length;
    const extracted = await Promise.all(wave.map((url) => extractPage(url, settings, fetchOptions)));
    for (const item of extracted) {
      if (!isValidExtraction(item)) {
        item.charged = false;
        await record(item);
        continue;
      }
      if (budget == null && typeof runtime.canAfford === 'function' && !runtime.canAfford([PAGE_EVENT])) {
        runtime.log.warning('Spending limit is below one valid page. No pages were billed.');
        stop = true;
        break;
      }
      if (budget != null && roomFor(budget, PAGE_EVENT) < 1) {
        stop = true;
        break;
      }
      const pageKey = item.finalUrl || item.url;
      const idempotencyKey = options.chargeKeyPrefix
        ? `${options.chargeKeyPrefix}:page:${pageKey}`
        : `page:${pageKey}`;
      const charge = await runtime.charge({
        eventName: PAGE_EVENT,
        idempotencyKey,
      });
      if (charge.chargedCount !== 1) {
        runtime.log.warning('Spending limit reached. This page was not billed.');
        stop = true;
        break;
      }
      item.charged = true;
      validPages += 1;
      await record(item);
      budget = charge;
      if (roomFor(charge, PAGE_EVENT) < 1) {
        stop = true;
        break;
      }
    }
  }
  if (validPages === 0) {
    const error = new Error('No valid pages were extracted. Empty run is free.');
    error.items = items;
    throw error;
  }
  return { validPages, items };
}
