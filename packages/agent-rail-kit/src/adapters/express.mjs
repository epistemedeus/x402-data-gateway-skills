// Express-shaped middleware. Duck-typed. No express package and no node:* imports.

import { applyRailResult, createAgentRail, nodeRequest, notFoundResult } from "../index.mjs";

export function createExpressMiddleware(config) {
  const rail = createAgentRail(config);
  return function agentRailExpress(req, res, next) {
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
