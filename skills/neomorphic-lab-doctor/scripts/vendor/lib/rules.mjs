import {
  AIOHTTP_HEADER_LIMIT_BYTES,
  ISSUE_3803_URL,
  ISSUE_3808_URL,
  LINE_PREFIX,
  LINE_SUFFIX,
  REQUIRED_ALLOW_HEADER,
  REQUIRED_EXPOSE_HEADERS,
  SPEC_BAZAAR_URL,
  SPEC_HTTP_URL,
  TAG_CAP,
  TAG_MAX_CHARS,
} from './constants.mjs';

export function splitHeaderList(value) {
  if (value == null) return [];
  return String(value)
    .split(',')
    .map((part) => part.trim().replace(/^"(.*)"$/, '$1').trim())
    .filter((part) => part.length > 0);
}

export function missingExposedHeaders(value) {
  const names = splitHeaderList(value);
  const lower = new Set(names.map((name) => name.toLowerCase()));
  const missing = REQUIRED_EXPOSE_HEADERS.filter((name) => !lower.has(name.toLowerCase()));
  return {
    names,
    missing,
    wildcard: lower.has('*'),
  };
}

export function allowsPaymentSignature(value) {
  const names = splitHeaderList(value);
  return names.some((name) => name.toLowerCase() === REQUIRED_ALLOW_HEADER.toLowerCase());
}

export function paymentRequiredSize(value) {
  const text = value == null ? '' : String(value);
  const valueBytes = Buffer.byteLength(text, 'utf8');
  const lineBytes = Buffer.byteLength(`${LINE_PREFIX}${text}${LINE_SUFFIX}`, 'utf8');
  return {
    valueBytes,
    lineBytes,
    over: valueBytes > AIOHTTP_HEADER_LIMIT_BYTES || lineBytes > AIOHTTP_HEADER_LIMIT_BYTES,
  };
}

export function decodePaymentRequired(value) {
  const trimmed = String(value ?? '').trim().replace(/^\uFEFF/, '');
  const unquoted = trimmed.startsWith('"') && trimmed.endsWith('"') && trimmed.length >= 2
    ? trimmed.slice(1, -1)
    : trimmed;
  if (!unquoted) {
    const error = new Error('PAYMENT-REQUIRED is empty.');
    error.code = 'payment_required_undecodable';
    throw error;
  }
  if (unquoted.startsWith('{')) return JSON.parse(unquoted);
  const normalized = unquoted.replace(/-/g, '+').replace(/_/g, '/');
  const padded = normalized.length % 4 === 0
    ? normalized
    : normalized + '='.repeat(4 - (normalized.length % 4));
  const decoded = Buffer.from(padded, 'base64').toString('utf8').replace(/^\uFEFF/, '').trim();
  if (!decoded.startsWith('{')) {
    const error = new Error('PAYMENT-REQUIRED did not decode to a JSON object.');
    error.code = 'payment_required_undecodable';
    throw error;
  }
  return JSON.parse(decoded);
}

function isPrintableAscii(text) {
  for (const char of text) {
    const code = char.codePointAt(0);
    if (code < 0x20 || code > 0x7e) return false;
  }
  return true;
}

export function checkTags(tags) {
  const findings = [];
  if (tags == null) return findings;
  if (!Array.isArray(tags)) {
    findings.push({
      severity: 'error',
      code: 'tags_not_array',
      message: `resource.tags is ${typeof tags}. The bazaar extension requires an array of strings. ${SPEC_BAZAAR_URL}`,
    });
    return findings;
  }
  if (tags.length > TAG_CAP) {
    findings.push({
      severity: 'error',
      code: 'tags_over_cap',
      count: tags.length,
      message: `resource.tags has ${tags.length} entries. The official cap is ${TAG_CAP}. Facilitators keep the first ${TAG_CAP} valid entries and drop the rest, so this check fails instead of accepting a clipped catalog. ${SPEC_BAZAAR_URL}`,
    });
  }
  const seen = new Map();
  tags.forEach((tag, index) => {
    if (typeof tag !== 'string' || tag.length === 0) {
      findings.push({
        severity: 'error',
        code: 'tag_invalid',
        index,
        reason: 'empty_or_not_string',
        message: `resource.tags[${index}] is empty or not a string. Each tag must be non-empty printable ASCII, at most ${TAG_MAX_CHARS} characters. ${SPEC_BAZAAR_URL}`,
      });
      return;
    }
    const chars = [...tag];
    if (!isPrintableAscii(tag)) {
      findings.push({
        severity: 'error',
        code: 'tag_invalid',
        index,
        reason: 'not_printable_ascii',
        message: `resource.tags[${index}] is not printable ASCII (U+0020 to U+007E). ${SPEC_BAZAAR_URL}`,
      });
    }
    if (chars.length > TAG_MAX_CHARS) {
      findings.push({
        severity: 'error',
        code: 'tag_invalid',
        index,
        reason: 'longer_than_32',
        length: chars.length,
        message: `resource.tags[${index}] is ${chars.length} characters. The maximum is ${TAG_MAX_CHARS}. ${SPEC_BAZAAR_URL}`,
      });
    }
    const key = tag.toLowerCase();
    if (seen.has(key)) {
      findings.push({
        severity: 'error',
        code: 'tag_duplicate',
        index,
        first: seen.get(key),
        message: `resource.tags[${index}] repeats resource.tags[${seen.get(key)}] under case-insensitive comparison. The first occurrence wins and later copies are dropped. ${SPEC_BAZAAR_URL}`,
      });
    } else {
      seen.set(key, index);
    }
  });
  return findings;
}

export function sizeFinding(size) {
  return {
    severity: 'error',
    code: 'payment_required_too_large',
    valueBytes: size.valueBytes,
    lineBytes: size.lineBytes,
    message: `PAYMENT-REQUIRED value is ${size.valueBytes} bytes. The reconstructed header line "PAYMENT-REQUIRED: <value>\\r\\n" is ${size.lineBytes} bytes. aiohttp fails a header line over ${AIOHTTP_HEADER_LIMIT_BYTES} bytes (${ISSUE_3803_URL}). This checker did not execute aiohttp. The compared numbers are the value length and that reconstructed line.`,
  };
}

export function evaluateChallenge(input) {
  const findings = [];
  const status = input.status;
  const paymentRequired = input.paymentRequired;
  let decoded = null;
  let tags = null;
  let size = null;

  if (status !== 402) {
    findings.push({
      severity: 'error',
      code: 'expected_402',
      status,
      message: `Unpaid GET returned HTTP ${status}. The CORS, tag, and header-size checks read an HTTP 402 challenge.`,
    });
  }

  if (paymentRequired == null || paymentRequired === '') {
    if (status === 402) {
      findings.push({
        severity: 'error',
        code: 'missing_payment_required',
        message: 'HTTP 402 did not include a PAYMENT-REQUIRED header. Tag and header-size checks need that header.',
      });
    }
  } else {
    size = paymentRequiredSize(paymentRequired);
    if (size.over) findings.push(sizeFinding(size));
    try {
      decoded = decodePaymentRequired(paymentRequired);
      if (decoded && typeof decoded === 'object' && decoded.resource && Object.prototype.hasOwnProperty.call(decoded.resource, 'tags')) {
        tags = decoded.resource.tags;
        findings.push(...checkTags(tags));
      }
    } catch (error) {
      findings.push({
        severity: 'error',
        code: 'payment_required_undecodable',
        message: `PAYMENT-REQUIRED could not be decoded as a PaymentRequired JSON object (${error.message}).`,
      });
    }
  }

  if (status === 402 || (paymentRequired != null && paymentRequired !== '')) {
    const exposed = missingExposedHeaders(input.exposeHeaders);
    if (exposed.missing.length > 0) {
      const shown = input.exposeHeaders == null || input.exposeHeaders === ''
        ? '(absent)'
        : String(input.exposeHeaders);
      const wildcardNote = exposed.wildcard
        ? ' A value of * does not cover PAYMENT-REQUIRED or PAYMENT-RESPONSE on a credentialed request.'
        : '';
      findings.push({
        severity: 'error',
        code: 'cors_expose_headers_missing',
        missing: exposed.missing,
        exposeHeaders: shown,
        message: `Access-Control-Expose-Headers is ${JSON.stringify(shown)} and does not name ${exposed.missing.join(' and ')}.${wildcardNote} Official rule: ${SPEC_HTTP_URL}. Issue: ${ISSUE_3808_URL}.`,
      });
    }
  }

  return { findings, decoded, tags, size };
}

export function evaluatePreflight(input) {
  if (input == null || input.status == null) {
    return [{
      severity: 'warning',
      code: 'preflight_unreachable',
      message: 'OPTIONS preflight did not return an HTTP status. PAYMENT-SIGNATURE allow-list was not checked.',
    }];
  }
  if (input.status === 401 || input.status === 402) {
    return [{
      severity: 'error',
      code: 'preflight_requires_payment',
      status: input.status,
      message: `OPTIONS returned HTTP ${input.status}. A browser preflight must be answered without payment. ${SPEC_HTTP_URL}`,
    }];
  }
  if (input.status < 200 || input.status >= 300) {
    return [{
      severity: 'warning',
      code: 'preflight_not_2xx',
      status: input.status,
      message: `OPTIONS returned HTTP ${input.status}. The allow-list check runs when the preflight is 2xx. ${SPEC_HTTP_URL}`,
    }];
  }
  if (!allowsPaymentSignature(input.allowHeaders)) {
    const shown = input.allowHeaders == null || input.allowHeaders === ''
      ? '(absent)'
      : String(input.allowHeaders);
    return [{
      severity: 'error',
      code: 'cors_preflight_allow_missing',
      allowHeaders: shown,
      message: `OPTIONS returned HTTP ${input.status} and Access-Control-Allow-Headers is ${JSON.stringify(shown)}. It does not name PAYMENT-SIGNATURE. ${SPEC_HTTP_URL}`,
    }];
  }
  return [];
}
