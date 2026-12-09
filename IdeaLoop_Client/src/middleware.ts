import { NextResponse, type NextRequest } from "next/server";

export function middleware(request: NextRequest) {
  const response = NextResponse.next();
  response.headers.set("X-Frame-Options", "DENY");
  response.headers.set("X-Content-Type-Options", "nosniff");
  response.headers.set("Referrer-Policy", "strict-origin-when-cross-origin");

  // Note: Authoritative session & RBAC enforcement occurs via backend HttpOnly cookie
  // verification in AuthInitializer + ProtectedRoute, preventing cross-port cookie false negatives.
  if (request.nextUrl.pathname === "/") {
    return response;
  }

  return response;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
