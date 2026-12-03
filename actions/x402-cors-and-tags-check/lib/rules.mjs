import {
  AIOHTTP_HEADER_LIMIT_BYTES,
  FETCH_SPEC_URL,
  ISSUE_3803_URL,
  ISSUE_3808_URL,
  LINE_PREFIX,
  LINE_SUFFIX,
  REQUIRED_ALLOW_HEADER,
  REQUIRED_EXPOSE_HEADERS,
  RESEARCH_METHOD,
  SAFE_BUDGET_BYTES,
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

export function allowsMethod(value, method) {
  const wanted = String(method || '').toLowerCase();
  return splitHeaderList(value).some((name) => name.toLowerCase() === wanted);
}

function plainObject(value) {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value);
}

export function bazaarParts(decoded) {
  const extensions = plainObject(decoded) ? decoded.extensions : null;
  const bazaar = plainObject(extensions) ? extensions.bazaar : null;
  const info = plainObject(bazaar) && plainObject(bazaar.info);
  const schema = plainObject(bazaar) && plainObject(bazaar.schema);
  return { info, schema, ready: info && schema };
}

export function curlVisibleBazaarHeader(input) {
  const status = input?.status;
  const paymentRequired = input?.paymentRequired;
  if (status !== 402) {
    return { ok: false, info: false, schema: false, reason: 'not_402' };
  }
  if (paymentRequired == null || paymentRequired === '') {
    return { ok: false, info: false, schema: false, reason: 'missing_payment_required' };
  }
  let decoded;
  try {
    decoded = decodePaymentRequired(paymentRequired);
  } catch {
    return { ok: false, info: false, schema: false, reason: 'undecodable' };
  }
  if (!plainObject(decoded)) {
    return { ok: false, info: false, schema: false, reason: 'not_object' };
  }
  const parts = bazaarParts(decoded);
  if (!parts.ready) {
    return { ok: false, info: parts.info, schema: parts.schema, reason: 'bazaar_info_or_schema_missing' };
  }
  return { ok: true, info: true, schema: true, reason: '' };
}

export function browserExposableBazaarHeader(exposeHeaders) {
  const names = splitHeaderList(exposeHeaders);
  const lower = new Set(names.map((name) => name.toLowerCase()));
  const wildcard = lower.has('*');
  const explicit = lower.has('payment-required');
  if (!explicit && wildcard) {
    return { ok: false, wildcard: true, explicit: false, reason: 'wildcard_star_does_not_expose' };
  }
  if (!explicit) {
    return { ok: false, wildcard, explicit: false, reason: 'payment_required_not_named' };
  }
  return { ok: true, wildcard, explicit: true, reason: '' };
}

export function allowOriginCoversProbe(allowOrigin, probeOrigin) {
  if (allowOrigin == null || String(allowOrigin).trim() === '') {
    return { ok: false, value: null, reason: 'absent' };
  }
  const token = String(allowOrigin).trim();
  const origin = String(probeOrigin || '').trim();
  if (token === '*' || (origin && token === origin)) return { ok: true, value: token, reason: '' };
  return { ok: false, value: token, reason: 'origin_mismatch' };
}

export function paymentRequiredSize(value) {
  const text = value == null ? '' : String(value);
  const valueBytes = Buffer.byteLength(text, 'utf8');
  const lineBytes = Buffer.byteLength(`${LINE_PREFIX}${text}${LINE_SUFFIX}`, 'utf8');
  const over = valueBytes > AIOHTTP_HEADER_LIMIT_BYTES || lineBytes > AIOHTTP_HEADER_LIMIT_BYTES;
  const overSafeBudget = valueBytes > SAFE_BUDGET_BYTES || lineBytes > SAFE_BUDGET_BYTES;
  return {
    valueBytes,
    lineBytes,
    over,
    overSafeBudget,
    band: over ? 'fail' : (overSafeBudget ? 'warn' : 'pass'),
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

export function safeBudgetFinding(size) {
  return {
    severity: 'warning',
    code: 'payment_required_over_safe_budget',
    valueBytes: size.valueBytes,
    lineBytes: size.lineBytes,
    message: `PAYMENT-REQUIRED value is ${size.valueBytes} bytes and the reconstructed line is ${size.lineBytes} bytes. The safe budget is ${SAFE_BUDGET_BYTES} bytes. A size above ${SAFE_BUDGET_BYTES} and at or under ${AIOHTTP_HEADER_LIMIT_BYTES} is a warning. A size above ${AIOHTTP_HEADER_LIMIT_BYTES} fails. ${ISSUE_3803_URL}`,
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
    else if (size.overSafeBudget) findings.push(safeBudgetFinding(size));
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

function shownHeader(value) {
  return value == null || value === '' ? '(absent)' : String(value);
}

export function unavailableBrowserReadable(reason) {
  return {
    researchMethod: RESEARCH_METHOD,
    curl_visible_bazaar_header: false,
    browser_exposable_bazaar_header: false,
    allow_origin_covers_probe: false,
    preflight_allows_payment_signature: null,
    preflight_allows_get: null,
    preflight_allow_origin_covers_probe: null,
    browser_readable_402: false,
    expose_wildcard: false,
    reason,
  };
}

export function evaluateBrowserReadable(input) {
  const probeOrigin = input.probeOrigin || 'https://example.com';
  const curl = curlVisibleBazaarHeader(input);
  const expose = browserExposableBazaarHeader(input.exposeHeaders);
  const origin = allowOriginCoversProbe(input.allowOrigin, probeOrigin);
  const preflight = input.preflight;
  let signature = null;
  let method = null;
  let preflightOrigin = null;
  const preflightUsable = Boolean(
    preflight && !preflight.error && preflight.status != null && preflight.status >= 200 && preflight.status < 300,
  );
  if (preflight && !preflight.error && preflight.status != null) {
    signature = preflightUsable ? allowsPaymentSignature(preflight.allowHeaders) : false;
    method = preflightUsable ? allowsMethod(preflight.allowMethods, 'GET') : false;
    preflightOrigin = preflightUsable ? allowOriginCoversProbe(preflight.allowOrigin, probeOrigin).ok : false;
  }
  const browserReadable = Boolean(
    curl.ok && expose.ok && origin.ok && signature === true && method === true && preflightOrigin === true,
  );
  const findings = [];
  if (input.status === 402 && !curl.ok && curl.reason !== 'missing_payment_required') {
    findings.push({
      severity: 'error',
      code: 'bazaar_header_not_curl_visible',
      reason: curl.reason,
      message: `curl_visible_bazaar_header is false (${curl.reason}). An HTTP 402 PAYMENT-REQUIRED value must decode to an object whose extensions.bazaar.info and extensions.bazaar.schema are both objects. A JSON body is not this check. ${SPEC_BAZAAR_URL}`,
    });
  }
  if ((input.status === 402 || (input.paymentRequired != null && input.paymentRequired !== '')) && !expose.ok) {
    const fetchNote = expose.reason === 'wildcard_star_does_not_expose'
      ? ` Fetch exposes every response header when Access-Control-Expose-Headers contains * and credentials mode is not include. When credentials mode is include, * is a literal header name and does not expose PAYMENT-REQUIRED (${FETCH_SPEC_URL}).`
      : '';
    findings.push({
      severity: 'error',
      code: 'browser_expose_payment_required_missing',
      reason: expose.reason,
      wildcard: expose.wildcard,
      message: `browser_exposable_bazaar_header is false (${expose.reason}). Access-Control-Expose-Headers is ${JSON.stringify(shownHeader(input.exposeHeaders))}. The list must name PAYMENT-REQUIRED. A wildcard * does not name it.${fetchNote} ${SPEC_HTTP_URL}`,
    });
  }
  if (input.status === 402 && !origin.ok) {
    findings.push({
      severity: 'error',
      code: 'cors_allow_origin_missing',
      allowOrigin: origin.value,
      message: `Access-Control-Allow-Origin is ${JSON.stringify(shownHeader(input.allowOrigin))}. It must be * or the probe origin ${probeOrigin}. ${SPEC_HTTP_URL}`,
    });
  }
  if (preflightUsable && preflightOrigin === false) {
    findings.push({
      severity: 'error',
      code: 'cors_preflight_allow_origin_missing',
      message: `OPTIONS returned HTTP ${preflight.status} and Access-Control-Allow-Origin is ${JSON.stringify(shownHeader(preflight.allowOrigin))}. It must be * or the probe origin ${probeOrigin}. ${SPEC_HTTP_URL}`,
    });
  }
  if (preflightUsable && method === false) {
    findings.push({
      severity: 'error',
      code: 'cors_preflight_method_missing',
      allowMethods: shownHeader(preflight.allowMethods),
      message: `OPTIONS returned HTTP ${preflight.status} and Access-Control-Allow-Methods is ${JSON.stringify(shownHeader(preflight.allowMethods))}. It does not include GET. A value of * is not the method GET. ${FETCH_SPEC_URL}`,
    });
  }
  return {
    researchMethod: RESEARCH_METHOD,
    curl_visible_bazaar_header: curl.ok,
    browser_exposable_bazaar_header: expose.ok,
    allow_origin_covers_probe: origin.ok,
    preflight_allows_payment_signature: signature,
    preflight_allows_get: method,
    preflight_allow_origin_covers_probe: preflightOrigin,
    browser_readable_402: browserReadable,
    expose_wildcard: expose.wildcard,
    reason: browserReadable ? '' : 'browser_readable_402_false',
    findings,
  };
}
