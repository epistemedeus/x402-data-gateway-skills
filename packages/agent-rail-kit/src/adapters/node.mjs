// Node HTTP middleware and a standalone server. This is the only file that imports node:*.

import { createServer } from "node:http";
import { applyRailResult, createAgentRail, nodeRequest, notFoundResult } from "../index.mjs";

export function createNodeMiddleware(config) {
  const rail = createAgentRail(config);
  return function agentRailNode(req, res, next) {
    try {
      const result = rail.handle(nodeRequest(req));
      if (!result) {
        if (typeof next === "function") return next();
        return applyRailResult(res, notFoundResult());
      }
      return applyRailResult(res, result);
    } catch (error) {
      if (typeof next === "function") return next(error);
      throw error;
    }
  };
}

export function createNodeServer(config) {
  const middleware = createNodeMiddleware(config);
  return createServer((req, res) => middleware(req, res));
}
