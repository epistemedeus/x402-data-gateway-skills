export const CHECKER_NAME = 'x402-cors-and-tags-check';
export const CHECKER_VERSION = '0.2.0';
export const CONTACT = 'contact@neomorphic.io';
export const RESEARCH_METHOD = 'x-twitter-agentic-research v1.7';
export const QA_HEADER = 'X-Pilot-QA';
export const QA_HEADER_VALUE = '1';

export const CORS_UNIT_ID = 'ku_e31c883cc12e7fd084197e86774fed0e';
export const HEADER_SIZE_UNIT_ID = 'ku_9bbb376b6e50f81960441e04b9d6b3c2';

export const AIOHTTP_HEADER_LIMIT_BYTES = 8190;
export const SAFE_BUDGET_BYTES = 6500;
export const TAG_CAP = 5;
export const TAG_MAX_CHARS = 32;

export const REQUIRED_EXPOSE_HEADERS = ['PAYMENT-REQUIRED', 'PAYMENT-RESPONSE'];
export const REQUIRED_ALLOW_HEADER = 'PAYMENT-SIGNATURE';

export const SPEC_HTTP_URL = 'https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/transports-v2/http.md';
export const SPEC_BAZAAR_URL = 'https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/extensions/bazaar.md';
export const FETCH_SPEC_URL = 'https://fetch.spec.whatwg.org/#cors-protocol';
export const ISSUE_3803_URL = 'https://github.com/x402-foundation/x402/issues/3803';
export const ISSUE_3808_URL = 'https://github.com/x402-foundation/x402/issues/3808';
export const PR_3809_URL = 'https://github.com/x402-foundation/x402/pull/3809';
export const DEFAULT_UNITS_URL = 'https://neomorphic.io/commons/units.json';

export const HANDOFF_LINKS = [
  'https://samedaydesk.com/start.md',
  'https://ein.llc/skill.md',
];

export const USER_AGENT = `${CHECKER_NAME}/${CHECKER_VERSION} (unpaid lint; ${CONTACT})`;

export const LINE_PREFIX = 'PAYMENT-REQUIRED: ';
export const LINE_SUFFIX = '\r\n';

export const UNIT_ID_BY_CODE = {
  cors_expose_headers_missing: CORS_UNIT_ID,
  cors_preflight_allow_missing: CORS_UNIT_ID,
  cors_preflight_method_missing: CORS_UNIT_ID,
  cors_allow_origin_missing: CORS_UNIT_ID,
  cors_preflight_allow_origin_missing: CORS_UNIT_ID,
  browser_expose_payment_required_missing: CORS_UNIT_ID,
  preflight_requires_payment: CORS_UNIT_ID,
  openapi_cors_expose_missing: CORS_UNIT_ID,
  openapi_preflight_allow_missing: CORS_UNIT_ID,
  payment_required_too_large: HEADER_SIZE_UNIT_ID,
  payment_required_over_safe_budget: HEADER_SIZE_UNIT_ID,
  payment_required_unreadable: HEADER_SIZE_UNIT_ID,
  openapi_payment_required_too_large: HEADER_SIZE_UNIT_ID,
};

export const TAG_CODES = new Set([
  'tags_over_cap',
  'tags_not_array',
  'tag_invalid',
  'tag_duplicate',
  'catalog_tag_drift',
  'openapi_tags_over_cap',
  'openapi_tag_invalid',
  'openapi_tag_duplicate',
  'openapi_tags_not_array',
]);
