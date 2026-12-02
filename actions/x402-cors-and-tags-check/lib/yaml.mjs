class YamlError extends Error {
  constructor(message) {
    super(message);
    this.name = 'YamlError';
    this.code = 'yaml_parse';
  }
}

function fail(message) {
  throw new YamlError(message);
}

function indentation(line, lineNo) {
  let count = 0;
  for (const char of line) {
    if (char === ' ') count += 1;
    else if (char === '\t') fail(`YAML tab indentation is not accepted (line ${lineNo}).`);
    else break;
  }
  return count;
}

function skipBlanks(lines, index) {
  let cursor = index;
  while (cursor < lines.length) {
    const trimmed = lines[cursor].trim();
    if (trimmed === '' || trimmed.startsWith('#')) cursor += 1;
    else break;
  }
  return cursor;
}

function findColon(text) {
  let quote = '';
  for (let index = 0; index < text.length; index += 1) {
    const char = text[index];
    if (quote) {
      if (char === '\\' && quote === '"') {
        index += 1;
        continue;
      }
      if (char === quote) quote = '';
      continue;
    }
    if (char === '"' || char === "'") {
      quote = char;
      continue;
    }
    if (char !== ':') continue;
    const next = text[index + 1];
    if (next == null || next === ' ' || next === '#' || next === '|' || next === '>' || next === '{' || next === '[' || next === '"' || next === "'") {
      return index;
    }
  }
  return -1;
}

function parseQuoted(text, quote) {
  let out = '';
  for (let index = 1; index < text.length; index += 1) {
    const char = text[index];
    if (quote === '"' && char === '\\') {
      const next = text[index + 1] ?? '';
      const map = { n: '\n', r: '\r', t: '\t', '"': '"', '\\': '\\', '/': '/' };
      out += Object.prototype.hasOwnProperty.call(map, next) ? map[next] : next;
      index += 1;
      continue;
    }
    if (char === quote) return { value: out, consumed: index + 1 };
    out += char;
  }
  fail('unterminated quoted YAML scalar');
}

function parsePlainScalar(text) {
  let raw = text.trim();
  if (raw === '' || raw === '~' || raw === 'null' || raw === 'Null' || raw === 'NULL') return null;
  if (raw === 'true' || raw === 'True' || raw === 'TRUE') return true;
  if (raw === 'false' || raw === 'False' || raw === 'FALSE') return false;
  const comment = raw.indexOf(' #');
  if (comment >= 0) raw = raw.slice(0, comment).trim();
  if (/^-?\d+$/.test(raw)) return Number(raw);
  if (/^-?\d+\.\d+$/.test(raw)) return Number(raw);
  if ((raw.startsWith('"') && raw.endsWith('"')) || (raw.startsWith("'") && raw.endsWith("'"))) {
    return parseQuoted(raw, raw[0]).value;
  }
  return raw;
}

function parseFlow(text) {
  let index = 0;
  const source = text.trim();
  function skip() {
    while (index < source.length && /\s/.test(source[index])) index += 1;
  }
  function parseValue() {
    skip();
    const char = source[index];
    if (char === '[') return parseSeq();
    if (char === '{') return parseMap();
    if (char === '"' || char === "'") {
      const parsed = parseQuoted(source.slice(index), char);
      index += parsed.consumed;
      return parsed.value;
    }
    const start = index;
    while (index < source.length && source[index] !== ',' && source[index] !== ']' && source[index] !== '}') index += 1;
    return parsePlainScalar(source.slice(start, index));
  }
  function parseSeq() {
    index += 1;
    const values = [];
    skip();
    if (source[index] === ']') {
      index += 1;
      return values;
    }
    while (index < source.length) {
      values.push(parseValue());
      skip();
      if (source[index] === ',') {
        index += 1;
        continue;
      }
      if (source[index] === ']') {
        index += 1;
        return values;
      }
      fail('YAML flow sequence is not closed.');
    }
    fail('YAML flow sequence ended early.');
  }
  function parseMap() {
    index += 1;
    const values = {};
    skip();
    if (source[index] === '}') {
      index += 1;
      return values;
    }
    while (index < source.length) {
      skip();
      let key;
      if (source[index] === '"' || source[index] === "'") {
        const parsed = parseQuoted(source.slice(index), source[index]);
        key = parsed.value;
        index += parsed.consumed;
      } else {
        const start = index;
        while (index < source.length && source[index] !== ':') index += 1;
        key = source.slice(start, index).trim();
      }
      if (source[index] !== ':') fail('YAML flow map key is missing a colon.');
      index += 1;
      values[key] = parseValue();
      skip();
      if (source[index] === ',') {
        index += 1;
        continue;
      }
      if (source[index] === '}') {
        index += 1;
        return values;
      }
      fail('YAML flow map is not closed.');
    }
    fail('YAML flow map ended early.');
  }
  const value = parseValue();
  skip();
  if (index !== source.length) fail(`YAML flow value has trailing text: ${source.slice(index)}`);
  return value;
}

function rejectDirective(text, lineNo) {
  const trimmed = text.trim();
  if (trimmed.startsWith('&') || trimmed.startsWith('*') || trimmed.startsWith('!') || trimmed.includes(' &') || trimmed.includes(' *')) {
    fail(`YAML anchors, aliases, and tags are refused so a spec is not silently misread (line ${lineNo}). Convert it to JSON.`);
  }
}

function parseBlockScalar(lines, index, parentIndent, header) {
  const folded = header.trim().startsWith('>');
  const content = [];
  let cursor = index + 1;
  let contentIndent = null;
  while (cursor < lines.length) {
    const line = lines[cursor];
    if (line.trim() === '') {
      content.push('');
      cursor += 1;
      continue;
    }
    const current = indentation(line, cursor + 1);
    if (current <= parentIndent) break;
    if (contentIndent == null) contentIndent = current;
    if (current < contentIndent) break;
    content.push(line.slice(contentIndent));
    cursor += 1;
  }
  while (content.length > 0 && content[content.length - 1] === '') content.pop();
  const joined = folded
    ? content.reduce((text, line) => {
      if (text === '') return line;
      if (line === '') return `${text}\n`;
      return `${text} ${line}`;
    }, '')
    : content.join('\n');
  return [joined, cursor];
}

function parseMapping(lines, index, indent, firstRest = null) {
  const map = {};
  let cursor = index;
  let first = firstRest;
  while (cursor < lines.length) {
    if (first == null) {
      cursor = skipBlanks(lines, cursor);
      if (cursor >= lines.length) break;
      const current = indentation(lines[cursor], cursor + 1);
      if (current < indent) break;
      if (current > indent) fail(`YAML mapping indent jumped at line ${cursor + 1}.`);
      const rest = lines[cursor].slice(current);
      if (rest.startsWith('- ') || rest === '-') break;
      first = rest;
    }
    rejectDirective(first, cursor + 1);
    const colon = findColon(first);
    if (colon < 0) fail(`YAML expected a key at line ${cursor + 1}.`);
    const rawKey = first.slice(0, colon).trim();
    const key = parsePlainScalar(rawKey);
    const rawValue = first.slice(colon + 1).trim();
    if (typeof key !== 'string' || key === '') fail(`YAML key is empty at line ${cursor + 1}.`);
    if (rawValue === '|' || rawValue === '>' || rawValue.startsWith('|') || rawValue.startsWith('>')) {
      const [scalar, next] = parseBlockScalar(lines, cursor, indent, rawValue);
      map[key] = scalar;
      cursor = next;
    } else if (rawValue === '') {
      const nestedIndex = skipBlanks(lines, cursor + 1);
      if (nestedIndex >= lines.length || indentation(lines[nestedIndex], nestedIndex + 1) <= indent) {
        map[key] = null;
        cursor += 1;
      } else {
        const [nested, next] = parseNode(lines, nestedIndex, indent + 1);
        map[key] = nested;
        cursor = next;
      }
    } else if (rawValue.startsWith('{') || rawValue.startsWith('[')) {
      map[key] = parseFlow(rawValue);
      cursor += 1;
    } else {
      map[key] = parsePlainScalar(rawValue);
      cursor += 1;
    }
    first = null;
  }
  return [map, cursor];
}

function parseSequence(lines, index, indent) {
  const values = [];
  let cursor = index;
  while (cursor < lines.length) {
    cursor = skipBlanks(lines, cursor);
    if (cursor >= lines.length) break;
    const current = indentation(lines[cursor], cursor + 1);
    if (current < indent) break;
    const rest = lines[cursor].slice(current);
    if (!(rest.startsWith('- ') || rest === '-')) break;
    if (current !== indent) fail(`YAML sequence indent changed at line ${cursor + 1}.`);
    const after = rest === '-' ? '' : rest.slice(2);
    rejectDirective(after, cursor + 1);
    if (after === '') {
      const [nested, next] = parseNode(lines, cursor + 1, indent + 1);
      values.push(nested);
      cursor = next;
    } else if (after === '|' || after === '>' || after.startsWith('|') || after.startsWith('>')) {
      const [scalar, next] = parseBlockScalar(lines, cursor, indent, after);
      values.push(scalar);
      cursor = next;
    } else if (after.startsWith('{') || after.startsWith('[')) {
      values.push(parseFlow(after));
      cursor += 1;
    } else if (findColon(after) >= 0) {
      const [map, next] = parseMapping(lines, cursor, indent + 2, after);
      values.push(map);
      cursor = next;
    } else {
      values.push(parsePlainScalar(after));
      cursor += 1;
    }
  }
  return [values, cursor];
}

function parseNode(lines, index, minIndent) {
  const cursor = skipBlanks(lines, index);
  if (cursor >= lines.length) return [null, cursor];
  const indent = indentation(lines[cursor], cursor + 1);
  if (indent < minIndent) return [null, cursor];
  const rest = lines[cursor].slice(indent);
  rejectDirective(rest, cursor + 1);
  if (rest.startsWith('- ') || rest === '-') return parseSequence(lines, cursor, indent);
  if (findColon(rest) >= 0 && !rest.startsWith('{') && !rest.startsWith('[')) return parseMapping(lines, cursor, indent);
  if (rest.startsWith('{') || rest.startsWith('[')) return [parseFlow(rest), cursor + 1];
  return [parsePlainScalar(rest), cursor + 1];
}

export function parseYaml(input) {
  const text = String(input ?? '').replace(/^\uFEFF/, '');
  const trimmed = text.trim();
  if (trimmed === '' || trimmed === '---') return null;
  if (trimmed.startsWith('{') || trimmed.startsWith('[')) {
    try {
      return JSON.parse(trimmed);
    } catch {
      // A one-line flow value can also start with { or [.
    }
  }
  const lines = text.split('\n').map((line) => line.replace(/\r$/, ''));
  let start = 0;
  if ((lines[0] ?? '').trim() === '---') start = 1;
  const [value] = parseNode(lines, start, 0);
  return value;
}

export function parseSpecDocument(text) {
  const trimmed = String(text ?? '').replace(/^\uFEFF/, '').trim();
  if (trimmed.startsWith('{') || trimmed.startsWith('[')) {
    try {
      return JSON.parse(trimmed);
    } catch (error) {
      const wrapped = new YamlError(`OpenAPI JSON did not parse: ${error.message}`);
      throw wrapped;
    }
  }
  return parseYaml(text);
}
