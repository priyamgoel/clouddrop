import { HttpError } from './http';

export interface AuthContext {
  sub: string;
  email?: string;
}

export function requireAuth(event: any): AuthContext {
  const claims = event?.requestContext?.authorizer?.jwt?.claims;
  const sub = claims?.sub;

  if (!sub || typeof sub !== 'string') {
    throw new HttpError(401, 'unauthorized', 'A valid sign-in token is required.');
  }

  return {
    sub,
    email: typeof claims.email === 'string' ? claims.email : undefined,
  };
}
