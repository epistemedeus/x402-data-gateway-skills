import { USER_AGENT, headerGet, postJson } from './http.mjs';
import {
  MAX_PAGES,
  PROTOCOL_VERSIONS,
  combinePages,
  measureToolsArray,
  parseRpcMessages,
  selectRpcMessage,
} from './measure.mjs';

const CLIENT = { name: 'mcp-tool-budget', version: '0.1.0' };

function httpFailure(status) {
  if (status === 401) return 'auth_required';
  if (status === 402) return 'payment_required';
  if (status === 403) return 'forbidden';
  if (status === 404) return 'not_found';
  if (status === 405) return 'method_not_allowed';
  if (status === 406) return 'not_acceptable';
  if (status === 429) return 'rate_limited';
  if (status == null) return 'network';
  return `http_${status}`;
}

function cleanVersion(value) {
  const text = String(value || '').trim();
  return /^[A-Za-z0-9._-]{1,64}$/.test(text) ? text : null;
}

function cleanSession(value) {
  if (value == null) return null;
  const text = String(value).trim();
  if (!text || text.length > 200 || /[\r\n]/.test(text)) return null;
  return text;
}

function isProtocolMismatch(error) {
  const data = typeof error?.data === 'string' ? error.data : JSON.stringify(error?.data || '');
  const message = `${error?.message || ''} ${data}`.toLowerCase();
  return message.includes('protocol') || message.includes('unsupported version') || message.includes('version not supported');
}

function requestHeaders(version, session) {
  const headers = {
    accept: 'application/json, text/event-stream',
    'content-type': 'application/json',
    'mcp-protocol-version': version,
    'user-agent': USER_AGENT,
    'accept-encoding': 'identity',
  };
  if (session) headers['mcp-session-id'] = session;
  return headers;
}

function initializeBody(version) {
  return JSON.stringify({
    jsonrpc: '2.0',
    id: 1,
    method: 'initialize',
    params: {
      protocolVersion: version,
      capabilities: {},
      clientInfo: CLIENT,
    },
  });
}

function rpcDetail(message) {
  const text = message?.value?.error?.message;
  return typeof text === 'string' && text.trim() ? text.trim() : null;
}

function failed(error, response, detail = null) {
  return {
    ok: false,
    fields: {
      ok: false,
      final_url: response?.finalUrl || null,
      http_status: Number.isInteger(response?.status) ? response.status : null,
      error,
      error_detail: detail,
      tool_count: null,
      tools_list_bytes: null,
      estimated_tokens: null,
      bloat_grade: null,
      largest_tools: [],
      page_count: null,
      server_name: null,
      server_version: null,
      protocol_version: null,
    },
  };
}

function serverInfo(message) {
  const info = message?.value?.result?.serverInfo;
  const name = typeof info?.name === 'string' ? info.name.slice(0, 200) : null;
  const version = typeof info?.version === 'string' ? info.version.slice(0, 200) : null;
  const protocol = cleanVersion(message?.value?.result?.protocolVersion);
  return { server_name: name, server_version: version, protocol_version: protocol };
}

export async function measureServer(url, options = {}) {
  const versions = options.protocolVersions || PROTOCOL_VERSIONS;
  const timeoutMs = options.timeoutMs ?? 12_000;
  const notifyTimeoutMs = Math.min(timeoutMs, options.notifyTimeoutMs ?? 3_000);
  let endpoint = url;
  let session = null;
  let initMessage = null;
  let initResponse = null;

  for (const version of versions) {
    const response = await postJson(endpoint, {
      ...options,
      timeoutMs,
      body: initializeBody(version),
      headers: requestHeaders(version, session),
    });
    if (response.finalUrl && !response.error) endpoint = response.finalUrl;
    if (response.error && response.error !== 'too_many_redirects') return failed(response.error, response);
    if (response.error) return failed(response.error, response);
    if ([401, 402, 403, 404, 405, 406, 429].includes(response.status)) {
      return failed(httpFailure(response.status), response);
    }
    const messages = parseRpcMessages(response.text);
    const message = selectRpcMessage(messages, 1);
    const mismatch = Boolean(message?.value?.error && isProtocolMismatch(message.value.error));
    if (mismatch && version !== versions[versions.length - 1]) continue;
    if (response.status >= 200 && response.status < 300 && message?.value?.result && !message.value.error) {
      const negotiated = cleanVersion(message.value.result.protocolVersion) || cleanVersion(version);
      if (!negotiated) return failed('initialize_failed', response, 'protocol_version');
      initMessage = message;
      initResponse = response;
      session = cleanSession(headerGet(response.headers, 'mcp-session-id'));
      endpoint = response.finalUrl || endpoint;
      initMessage.negotiated = negotiated;
      break;
    }
    if (response.status && (response.status < 200 || response.status >= 300)) {
      return failed(httpFailure(response.status), response, rpcDetail(message));
    }
    if (messages == null) return failed('invalid_json', response);
    return failed('initialize_failed', response, rpcDetail(message));
  }

  if (!initMessage) return failed('initialize_failed', initResponse);
  const negotiated = initMessage.negotiated;
  const info = serverInfo(initMessage);

  const notified = await postJson(endpoint, {
    ...options,
    timeoutMs: notifyTimeoutMs,
    body: JSON.stringify({ jsonrpc: '2.0', method: 'notifications/initialized' }),
    headers: requestHeaders(negotiated, session),
  });
  if (notified.finalUrl && !notified.error) endpoint = notified.finalUrl;
  const nextSession = cleanSession(headerGet(notified.headers, 'mcp-session-id'));
  if (nextSession) session = nextSession;
  if (notified.error && notified.error !== 'timeout' && notified.error !== 'network') {
    return failed(notified.error, notified);
  }

  const pages = [];
  const seenCursors = new Set();
  let cursor;
  for (let page = 0; page < MAX_PAGES; page += 1) {
    const id = page + 2;
    const params = cursor ? { cursor } : {};
    const response = await postJson(endpoint, {
      ...options,
      timeoutMs,
      body: JSON.stringify({ jsonrpc: '2.0', id, method: 'tools/list', params }),
      headers: requestHeaders(negotiated, session),
    });
    if (response.error) return failed(response.error, response);
    const refreshed = cleanSession(headerGet(response.headers, 'mcp-session-id'));
    if (refreshed) session = refreshed;
    if (response.finalUrl) endpoint = response.finalUrl;
    if (response.status < 200 || response.status >= 300) {
      return failed(httpFailure(response.status), response);
    }
    const messages = parseRpcMessages(response.text);
    if (messages == null) return failed('invalid_json', response);
    const message = selectRpcMessage(messages, id);
    if (!message || message.value.error || !message.value.result) {
      return failed('tools_list_failed', response, rpcDetail(message));
    }
    let measured;
    try {
      measured = measureToolsArray(message.json);
    } catch {
      return failed('invalid_json', response);
    }
    if (!measured) return failed('tools_list_failed', response);
    pages.push(measured);
    const next = message.value.result.nextCursor;
    if (next == null || next === '') {
      const combined = combinePages(pages);
      return {
        ok: true,
        fields: {
          ok: true,
          final_url: endpoint,
          http_status: response.status,
          error: null,
          error_detail: null,
          ...info,
          protocol_version: info.protocol_version || negotiated,
          ...combined,
        },
      };
    }
    if (typeof next !== 'string' || next.length > 2048 || /[\u0000-\u001f\u007f]/.test(next) || seenCursors.has(next)) {
      return failed('incomplete_list', response);
    }
    seenCursors.add(next);
    cursor = next;
  }
  return failed('incomplete_list', initResponse);
}
