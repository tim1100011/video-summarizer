import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

// Matches app/infrastructure/config.py's `session_cookie_name` default.
const SESSION_COOKIE_NAME = process.env.SESSION_COOKIE_NAME ?? "vs_session";

const PUBLIC_PATHS = ["/login"];

export function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;

  if (PUBLIC_PATHS.some((p) => pathname.startsWith(p)) || pathname.startsWith("/api")) {
    return NextResponse.next();
  }

  const hasSession = request.cookies.has(SESSION_COOKIE_NAME);
  if (!hasSession) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("next", pathname);
    return NextResponse.redirect(loginUrl);
  }

  return NextResponse.next();
}

export const config = {
  // Skip static assets; the backend (via /api rewrite) enforces real auth on
  // every request regardless, this is just a UX redirect for the browser.
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
