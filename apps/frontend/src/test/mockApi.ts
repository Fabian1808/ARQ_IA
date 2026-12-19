import { vi } from "vitest";

export interface MockResponse {
  status?: number;
  body?: unknown;
  statusText?: string;
}

export type MockHandler = (init?: RequestInit, url?: URL) => MockResponse | Promise<MockResponse>;

export interface FetchCall {
  method: string;
  path: string;
  body: unknown;
}

const API_PREFIX = "/api/v1";

/**
 * Instala un `fetch` falso que responde por metodo + ruta.
 * Las rutas se comparan sin el prefijo `/api/v1` y, si no hay coincidencia
 * exacta, sin la cadena de consulta.
 */
export function installFetchMock(handlers: Record<string, MockHandler>) {
  const calls: FetchCall[] = [];

  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(
      typeof input === "string" ? input : input instanceof URL ? input.href : input.url,
    );
    const path = `${url.pathname.replace(API_PREFIX, "")}${url.search}`;
    const method = (init?.method ?? "GET").toUpperCase();
    const handler = handlers[`${method} ${path}`] ?? handlers[`${method} ${path.split("?")[0]}`];

    let body: unknown = null;
    if (init?.body instanceof FormData) {
      body = Object.fromEntries(init.body.entries());
    } else if (typeof init?.body === "string") {
      body = JSON.parse(init.body) as unknown;
    }
    calls.push({ method, path, body });

    if (!handler) {
      throw new Error(`Peticion sin mock: ${method} ${path}`);
    }
    const result = await handler(init, url);
    const status = result.status ?? 200;
    return {
      ok: status >= 200 && status < 300,
      status,
      statusText: result.statusText ?? "",
      json: async () => result.body,
    } as Response;
  });

  vi.stubGlobal("fetch", fetchMock);
  return { calls, fetchMock };
}
