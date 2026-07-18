import type { NextRequest } from "next/server";

// A runtime (not build-time) proxy to the backend. next.config.ts's
// `rewrites()` was tried first, but its destination URL gets frozen into the
// standalone build at `npm run build` time — the BACKEND_INTERNAL_URL a
// container is started with at runtime never took effect. A route handler
// reads process.env fresh on every request, which is what makes the same
// published image portable across environments/compose files.
function backendUrl(): string {
  return process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000";
}

async function proxy(request: NextRequest, path: string[]): Promise<Response> {
  const target = new URL(`/api/${path.join("/")}`, backendUrl());
  target.search = request.nextUrl.search;

  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.delete("content-length");

  const hasBody = !["GET", "HEAD"].includes(request.method);

  const backendResponse = await fetch(target, {
    method: request.method,
    headers,
    body: hasBody ? request.body : undefined,
    // @ts-expect-error Node's fetch requires this for streamed request bodies
    duplex: hasBody ? "half" : undefined,
    redirect: "manual",
  });

  const responseHeaders = new Headers(backendResponse.headers);
  responseHeaders.delete("content-encoding");
  responseHeaders.delete("content-length");
  responseHeaders.delete("transfer-encoding");

  const response = new Response(backendResponse.body, {
    status: backendResponse.status,
    statusText: backendResponse.statusText,
    headers: responseHeaders,
  });

  const setCookies = backendResponse.headers.getSetCookie?.() ?? [];
  if (setCookies.length > 0) {
    response.headers.delete("set-cookie");
    for (const cookie of setCookies) {
      response.headers.append("set-cookie", cookie);
    }
  }

  return response;
}

async function handler(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  return proxy(request, path);
}

export {
  handler as GET,
  handler as POST,
  handler as PUT,
  handler as PATCH,
  handler as DELETE,
};
