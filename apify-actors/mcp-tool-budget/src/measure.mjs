export const COMPACT_REFERENCE = 'https://agents.samedaydesk.com/mcp/compact';
export const WIRE_CHECK_URL = 'https://neomorphic.io/lab/wire-check';
export const COMPACT_MAX_TOKENS = 4_000;
export const MODERATE_MAX_TOKENS = 12_000;
export const MAX_URLS = 50;
export const MAX_PAGES = 20;
export const MAX_BODY_BYTES = 2_000_000;
export const DEFAULT_TIMEOUT_MS = 12_000;
export const PROTOCOL_VERSIONS = ['2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'];

export function estimatedTokens(bytes) {
  if (!Number.isInteger(bytes) || bytes < 0) throw new Error('bytes');
  return Math.ceil(bytes / 4);
}

export function bloatGrade(tokens) {
  if (!Number.isInteger(tokens) || tokens < 0) throw new Error('tokens');
  if (tokens <= COMPACT_MAX_TOKENS) return 'compact';
  if (tokens <= MODERATE_MAX_TOKENS) return 'moderate';
  return 'bloated';
}

export function actionFor(grade) {
  const compact = COMPACT_REFERENCE;
  const wire = WIRE_CHECK_URL;
  if (grade === 'compact') {
    return `This list is compact (at or under 4,000 estimated tokens). The 3-tool reference is ${compact}. Host wire checks are at ${wire}.`;
  }
  if (grade === 'moderate') {
    return `This list is moderate (over 4,000 and at or under 12,000 estimated tokens). Compare it with the 3-tool reference at ${compact}. Host wire checks are at ${wire}.`;
  }
  if (grade === 'bloated') {
    return `This list is bloated (over 12,000 estimated tokens). Keep a short hot list and put the rest behind search. The 3-tool reference is ${compact}. Host wire checks are at ${wire}.`;
  }
  return `This URL did not return a tools list, so it was not billed. The 3-tool reference is ${compact}. Host wire checks are at ${wire}.`;
}

function isWs(char) {
  return char === ' ' || char === '\n' || char === '\r' || char === '\t';
}

export function scanJson(text) {
  const source = String(text ?? '');
  let i = 0;
  const n = source.length;

  function fail() {
    const error = new Error('invalid_json');
    error.code = 'invalid_json';
    throw error;
  }

  function ws() {
    while (i < n && isWs(source[i])) i += 1;
  }

  function parseString() {
    if (source[i] !== '"') fail();
    i += 1;
    while (i < n) {
      if (source[i] === '\\') {
        i += 2;
        if (i > n) fail();
        continue;
      }
      if (source[i] === '"') {
        i += 1;
        return;
      }
      i += 1;
    }
    fail();
  }

  function parseLiteral() {
    if (source.startsWith('true', i)) {
      i += 4;
      return;
    }
    if (source.startsWith('false', i)) {
      i += 5;
      return;
    }
    if (source.startsWith('null', i)) {
      i += 4;
      return;
    }
    if (source[i] === '-') i += 1;
    const mark = i;
    while (i < n && /[0-9.eE+-]/.test(source[i])) i += 1;
    if (i === mark) fail();
  }

  function parse() {
    ws();
    if (i >= n) fail();
    const start = i;
    const char = source[i];
    if (char === '{') return parseObject(start);
    if (char === '[') return parseArray(start);
    if (char === '"') {
      parseString();
      return node('string', start);
    }
    if (char === 't' || char === 'f' || char === 'n' || char === '-' || (char >= '0' && char <= '9')) {
      parseLiteral();
      return node('literal', start);
    }
    fail();
  }

  function node(type, start, extra = {}) {
    return { type, raw: source.slice(start, i), start, end: i, ...extra };
  }

  function parseObject(start) {
    i += 1;
    const props = {};
    ws();
    if (i < n && source[i] === '}') {
      i += 1;
      return node('object', start, { props });
    }
    while (i < n) {
      ws();
      if (source[i] !== '"') fail();
      const keyStart = i;
      parseString();
      const key = JSON.parse(source.slice(keyStart, i));
      ws();
      if (source[i] !== ':') fail();
      i += 1;
      props[key] = parse();
      ws();
      if (source[i] === ',') {
        i += 1;
        continue;
      }
      if (source[i] === '}') {
        i += 1;
        return node('object', start, { props });
      }
      fail();
    }
    fail();
  }

  function parseArray(start) {
    i += 1;
    const items = [];
    ws();
    if (i < n && source[i] === ']') {
      i += 1;
      return node('array', start, { items });
    }
    while (i < n) {
      items.push(parse());
      ws();
      if (source[i] === ',') {
        i += 1;
        continue;
      }
      if (source[i] === ']') {
        i += 1;
        return node('array', start, { items });
      }
      fail();
    }
    fail();
  }

  const value = parse();
  ws();
  if (i !== n) fail();
  return value;
}

function storedName(name) {
  return String(name || '').replace(/[\u0000-\u001f\u007f]/g, ' ').slice(0, 200);
}

function toolName(item) {
  if (item?.type !== 'object' || item.props?.name?.type !== 'string') return '';
  try {
    const value = JSON.parse(item.props.name.raw);
    return typeof value === 'string' ? storedName(value) : '';
  } catch {
    return '';
  }
}

export function measureToolsArray(jsonText) {
  const text = String(jsonText ?? '').replace(/^\uFEFF/, '').trim();
  if (!text) return null;
  const root = scanJson(text);
  if (root.type !== 'object' || root.props.result?.type !== 'object') return null;
  const tools = root.props.result.props.tools;
  if (!tools || tools.type !== 'array') return null;
  return {
    bytes: Buffer.byteLength(tools.raw),
    tools: tools.items.map((item) => ({
      name: toolName(item),
      bytes: Buffer.byteLength(item.raw),
    })),
  };
}

export function largestTools(tools, limit = 5) {
  return [...tools]
    .map((tool) => ({
      name: storedName(tool.name),
      bytes: tool.bytes,
      estimated_tokens: estimatedTokens(tool.bytes),
    }))
    .sort((left, right) => right.bytes - left.bytes || left.name.localeCompare(right.name))
    .slice(0, limit);
}

export function combinePages(pages) {
  const tools = pages.flatMap((page) => page.tools);
  const bytes = pages.reduce((sum, page) => sum + page.bytes, 0);
  const tokens = estimatedTokens(bytes);
  return {
    tool_count: tools.length,
    tools_list_bytes: bytes,
    estimated_tokens: tokens,
    bloat_grade: bloatGrade(tokens),
    largest_tools: largestTools(tools, 5),
    page_count: pages.length,
  };
}

export function parseRpcMessages(text) {
  const raw = String(text ?? '').replace(/^\uFEFF/, '').trim();
  if (!raw) return [];
  if (raw.startsWith('{') || raw.startsWith('[')) {
    try {
      const value = JSON.parse(raw);
      if (Array.isArray(value)) return null;
      return [{ json: raw, value }];
    } catch {
      return null;
    }
  }
  const messages = [];
  for (const event of raw.split(/\r?\n\r?\n/)) {
    const dataLines = [];
    for (const line of event.split(/\r?\n/)) {
      if (!line || line.startsWith(':')) continue;
      if (line.startsWith('data:')) dataLines.push(line.slice(5).replace(/^ /, ''));
    }
    if (dataLines.length === 0) continue;
    const data = dataLines.join('\n').trim();
    if (!data || data === '[DONE]') continue;
    try {
      messages.push({ json: data, value: JSON.parse(data) });
    } catch {
      return null;
    }
  }
  return messages;
}

export function selectRpcMessage(messages, id) {
  if (!Array.isArray(messages)) return null;
  return messages.find((message) => message?.value && String(message.value.id) === String(id)) || null;
}
