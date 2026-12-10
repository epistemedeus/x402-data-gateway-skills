import { Ajv } from "ajv";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/client";
import { AjvJsonSchemaValidator } from "@modelcontextprotocol/client/validators/ajv";
import { describe, expect, it } from "vitest";

function headerGet(init: RequestInit, name: string): string | null {
  return new Headers(init.headers).get(name);
}

describe("typescript-sdk 2.5.0 published client", () => {
  it("compiles a schema without $id only once (issue 2605)", () => {
    const engine = new Ajv({ strict: false, validateSchema: false, allErrors: true });
    let compiles = 0;
    const compile = engine.compile.bind(engine);
    engine.compile = ((schema: unknown) => {
      compiles += 1;
      return compile(schema);
    }) as typeof engine.compile;
    const validator = new AjvJsonSchemaValidator(engine);
    const schema = { type: "object", properties: { a: { type: "string" } } };
    validator.getValidator(schema);
    validator.getValidator(schema);
    expect(compiles).toBe(1);
  });

  it("does not send a token whose expires_in is already 0 (issue 1954)", async () => {
    const authorizations: Array<string | null> = [];
    const fetchImpl = async (_url: string | URL | Request, init?: RequestInit) => {
      authorizations.push(headerGet(init ?? {}, "authorization"));
      return new Response(null, { status: 405, statusText: "Method Not Allowed" });
    };
    const transport = new StreamableHTTPClientTransport(new URL("http://127.0.0.1:9/mcp"), {
      fetch: fetchImpl,
      authProvider: {
        tokens: async () => ({
          access_token: "expired-token",
          token_type: "Bearer",
          expires_in: 0,
        }),
        clientInformation: async () => ({ client_id: "cid" }),
      },
    });
    await transport.start();
    await transport.resumeStream("event-1");
    await transport.close();
    expect(authorizations[0]).toBeNull();
  });

  it("keeps the resumption token when a resumed stream ends before any event id (issue 2499)", async () => {
    const lastEventIds: Array<string | null> = [];
    const fetchImpl = async (_url: string | URL | Request, init?: RequestInit) => {
      if (init?.method === "GET") {
        lastEventIds.push(headerGet(init, "last-event-id"));
        if (lastEventIds.length >= 2) {
          return new Response(null, { status: 405, statusText: "Method Not Allowed" });
        }
        const stream = new ReadableStream<Uint8Array>({
          start(controller) {
            controller.close();
          },
        });
        return new Response(stream, {
          status: 200,
          headers: { "content-type": "text/event-stream" },
        });
      }
      return new Response("no", { status: 500 });
    };
    const transport = new StreamableHTTPClientTransport(new URL("http://127.0.0.1:9/mcp"), {
      fetch: fetchImpl,
      reconnectionScheduler: (reconnect) => {
        queueMicrotask(reconnect);
      },
    });
    await transport.start();
    await transport.resumeStream("event-1");
    await new Promise((resolve) => setTimeout(resolve, 50));
    await transport.close();
    expect(lastEventIds[0]).toBe("event-1");
    expect(lastEventIds[1]).toBe("event-1");
  });

  it("treats GET 404 on the optional SSE stream like GET 405 (issue 1635)", async () => {
    async function errorsFor(status: number): Promise<string[]> {
      const errors: string[] = [];
      const fetchImpl = async (_url: string | URL | Request, init?: RequestInit) => {
        if (init?.method === "GET") {
          return new Response("no", {
            status,
            statusText: status === 404 ? "Not Found" : "Method Not Allowed",
          });
        }
        return new Response(null, { status: 202 });
      };
      const transport = new StreamableHTTPClientTransport(new URL("http://127.0.0.1:9/mcp"), {
        fetch: fetchImpl,
      });
      transport.onerror = (error) => {
        errors.push(error.message);
      };
      await transport.start();
      await transport.send({ jsonrpc: "2.0", method: "notifications/initialized" });
      await new Promise((resolve) => setTimeout(resolve, 30));
      await transport.close();
      return errors;
    }

    expect(await errorsFor(405)).toEqual([]);
    expect(await errorsFor(404)).toEqual([]);
  });
});
