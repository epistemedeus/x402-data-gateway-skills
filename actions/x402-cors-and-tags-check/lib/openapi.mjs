import { SPEC_BAZAAR_URL, SPEC_HTTP_URL, TAG_CAP } from './constants.mjs';
import { checkTags, missingExposedHeaders, paymentRequiredSize, decodePaymentRequired, sizeFinding } from './rules.mjs';
import { parseSpecDocument } from './yaml.mjs';

const HTTP_METHODS = new Set(['get', 'post', 'put', 'patch', 'delete', 'head', 'options', 'trace']);

function pointer(doc, ref) {
  if (!ref.startsWith('#/')) return undefined;
  const parts = ref.slice(2).split('/').map((part) => part.replace(/~1/g, '/').replace(/~0/g, '~'));
  let cursor = doc;
  for (const part of parts) {
    if (cursor == null || typeof cursor !== 'object') return undefined;
    cursor = cursor[part];
  }
  return cursor;
}

function deref(doc, node, stack = new Set()) {
  if (Array.isArray(node)) return node.map((item) => deref(doc, item, stack));
  if (!node || typeof node !== 'object') return node;
  if (typeof node.$ref === 'string') {
    if (!node.$ref.startsWith('#/')) return { __remoteRef: node.$ref };
    if (stack.has(node.$ref)) return {};
    const target = pointer(doc, node.$ref);
    if (target === undefined) return { __missingRef: node.$ref };
    stack.add(node.$ref);
    const resolved = deref(doc, target, stack);
    stack.delete(node.$ref);
    return resolved;
  }
  const copy = {};
  for (const [key, value] of Object.entries(node)) copy[key] = deref(doc, value, stack);
  return copy;
}

function headerEntries(headers) {
  if (!headers || typeof headers !== 'object' || Array.isArray(headers)) return [];
  return Object.entries(headers).map(([name, value]) => ({ name, lower: name.toLowerCase(), value }));
}

function collectDeclaredNames(header) {
  const texts = [];
  function visit(node, includeDescription) {
    if (typeof node === 'string') {
      texts.push(node);
      return;
    }
    if (!node || typeof node !== 'object') return;
    if (typeof node.example === 'string') texts.push(node.example);
    else if (node.example && typeof node.example === 'object') texts.push(JSON.stringify(node.example));
    if (typeof node.description === 'string' && includeDescription) texts.push(node.description);
    if (typeof node.const === 'string') texts.push(node.const);
    if (Array.isArray(node.enum)) texts.push(node.enum.join(', '));
    if (node.examples && typeof node.examples === 'object') {
      for (const item of Object.values(node.examples)) {
        if (typeof item === 'string') texts.push(item);
        else if (item && typeof item.value === 'string') texts.push(item.value);
        else if (item && item.value && typeof item.value === 'object') texts.push(JSON.stringify(item.value));
      }
    }
    if (node.schema) visit(node.schema, true);
    if (node.content && typeof node.content === 'object') {
      for (const media of Object.values(node.content)) visit(media, true);
    }
  }
  visit(header, true);
  return texts;
}

function namesPresent(texts, required) {
  const blob = texts.join('\n');
  return required.filter((name) => {
    const pattern = new RegExp(`(^|[^A-Za-z0-9-])${name}([^A-Za-z0-9-]|$)`, 'i');
    return !pattern.test(blob);
  });
}

function wireExamples(header) {
  const examples = [];
  function take(node) {
    if (!node || typeof node !== 'object') return;
    if (typeof node.example === 'string') examples.push(node.example);
    else if (node.example && typeof node.example === 'object') examples.push(node.example);
    if (node.examples && typeof node.examples === 'object') {
      for (const item of Object.values(node.examples)) {
        if (typeof item === 'string') examples.push(item);
        else if (item && typeof item.value === 'string') examples.push(item.value);
        else if (item && item.value && typeof item.value === 'object') examples.push(item.value);
      }
    }
  }
  take(header);
  if (header && header.schema) take(header.schema);
  if (header && header.content && typeof header.content === 'object') {
    for (const media of Object.values(header.content)) take(media);
  }
  return examples;
}

function withOpenApiCode(finding) {
  const map = {
    tags_over_cap: 'openapi_tags_over_cap',
    tags_not_array: 'openapi_tags_not_array',
    tag_invalid: 'openapi_tag_invalid',
    tag_duplicate: 'openapi_tag_duplicate',
  };
  return { ...finding, code: map[finding.code] ?? finding.code };
}

function checkPaymentExamples(header, where) {
  const findings = [];
  for (const example of wireExamples(header)) {
    if (typeof example === 'string') {
      const size = paymentRequiredSize(example);
      if (size.over) {
        const finding = sizeFinding(size);
        finding.code = 'openapi_payment_required_too_large';
        finding.message = `${where} example ${finding.message}`;
        findings.push(finding);
      }
      try {
        const decoded = decodePaymentRequired(example);
        if (decoded && decoded.resource && Object.prototype.hasOwnProperty.call(decoded.resource, 'tags')) {
          findings.push(...checkTags(decoded.resource.tags).map(withOpenApiCode).map((item) => ({
            ...item,
            message: `${where} example ${item.message}`,
          })));
        }
      } catch {
        // A short description string is not a challenge. Size already ran on the raw example.
      }
    } else if (example && typeof example === 'object' && example.resource && Object.prototype.hasOwnProperty.call(example.resource, 'tags')) {
      findings.push(...checkTags(example.resource.tags).map(withOpenApiCode).map((item) => ({
        ...item,
        message: `${where} example object ${item.message}`,
      })));
    }
  }
  return findings;
}

function operationAllowsSignature(operation) {
  const responses = operation && operation.responses && typeof operation.responses === 'object' ? operation.responses : {};
  for (const response of Object.values(responses)) {
    if (!response || typeof response !== 'object') continue;
    const headers = headerEntries(response.headers);
    const allow = headers.find((header) => header.lower === 'access-control-allow-headers');
    if (!allow) continue;
    const missing = namesPresent(collectDeclaredNames(allow.value), ['PAYMENT-SIGNATURE']);
    if (missing.length === 0) return true;
  }
  const parameters = Array.isArray(operation.parameters) ? operation.parameters : [];
  for (const parameter of parameters) {
    if (!parameter || typeof parameter !== 'object') continue;
    if (String(parameter.name || '').toLowerCase() !== 'access-control-allow-headers') continue;
    const missing = namesPresent(collectDeclaredNames(parameter), ['PAYMENT-SIGNATURE']);
    if (missing.length === 0) return true;
  }
  return false;
}

export function checkOpenApi(doc, label = 'openapi') {
  const findings = [];
  if (!doc || typeof doc !== 'object' || Array.isArray(doc)) {
    return [{
      severity: 'error',
      code: 'spec_parse_error',
      message: `${label} did not parse to an object.`,
    }];
  }
  const resolved = deref(doc, doc);
  const paths = resolved.paths;
  if (!paths || typeof paths !== 'object') {
    return [{
      severity: 'warning',
      code: 'openapi_no_paths',
      message: `${label} has no paths object, so no 402 response was checked.`,
    }];
  }
  let saw402 = false;
  for (const [path, pathItem] of Object.entries(paths)) {
    if (!pathItem || typeof pathItem !== 'object') continue;
    let pathHas402 = false;
    let pathAllowsSignature = false;
    for (const [method, operation] of Object.entries(pathItem)) {
      if (!HTTP_METHODS.has(method) || !operation || typeof operation !== 'object') continue;
      if (operationAllowsSignature(operation)) pathAllowsSignature = true;
      const responses = operation.responses && typeof operation.responses === 'object' ? operation.responses : {};
      for (const [code, response] of Object.entries(responses)) {
        if (String(code) !== '402') continue;
        saw402 = true;
        pathHas402 = true;
        const where = `${label} ${method.toUpperCase()} ${path} response 402`;
        if (response && (response.__remoteRef || response.__missingRef)) {
          findings.push({
            severity: 'error',
            code: 'openapi_cors_expose_missing',
            message: `${where} uses a $ref this checker does not load (${response.__remoteRef || response.__missingRef}). Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. ${SPEC_HTTP_URL}`,
          });
          continue;
        }
        const headers = headerEntries(response && response.headers);
        const expose = headers.find((header) => header.lower === 'access-control-expose-headers');
        if (!expose) {
          findings.push({
            severity: 'error',
            code: 'openapi_cors_expose_missing',
            message: `${where} does not declare Access-Control-Expose-Headers naming PAYMENT-REQUIRED and PAYMENT-RESPONSE. ${SPEC_HTTP_URL}`,
          });
        } else {
          const missing = namesPresent(collectDeclaredNames(expose.value), ['PAYMENT-REQUIRED', 'PAYMENT-RESPONSE']);
          if (missing.length > 0) {
            findings.push({
              severity: 'error',
              code: 'openapi_cors_expose_missing',
              missing,
              message: `${where} Access-Control-Expose-Headers does not name ${missing.join(' and ')}. A wildcard does not satisfy this check. ${SPEC_HTTP_URL}`,
            });
          }
        }
        const payment = headers.find((header) => header.lower === 'payment-required');
        if (payment) findings.push(...checkPaymentExamples(payment.value, where));
      }
    }
    if (pathHas402 && !pathAllowsSignature) {
      findings.push({
        severity: 'error',
        code: 'openapi_preflight_allow_missing',
        message: `${label} ${path} documents HTTP 402 and does not declare Access-Control-Allow-Headers naming PAYMENT-SIGNATURE. ${SPEC_HTTP_URL}`,
      });
    }
  }
  if (!saw402) {
    findings.push({
      severity: 'warning',
      code: 'openapi_no_402',
      message: `${label} documents no HTTP 402 response. The expose-header check applies to a documented 402. Tag cap: ${TAG_CAP}. ${SPEC_BAZAAR_URL}`,
    });
  }
  return findings;
}

export function parseAndCheckOpenApi(text, label) {
  try {
    const doc = parseSpecDocument(text);
    return { doc, findings: checkOpenApi(doc, label) };
  } catch (error) {
    return {
      doc: null,
      findings: [{
        severity: 'error',
        code: 'spec_parse_error',
        message: `${label} could not be parsed: ${error.message}`,
      }],
    };
  }
}
