import { createHash, randomBytes } from 'node:crypto';

/**
 * 32 random bytes -> 43 URL-safe characters. This is the secret in the share URL.
 */
export function generateShareToken(): string {
  return randomBytes(32).toString('base64url');
}

/**
 * Only the hash is stored in DynamoDB, so a database leak does not expose live links.
 */
export function hashToken(token: string): string {
  return createHash('sha256').update(token).digest('hex');
}

export function isValidTokenFormat(token: unknown): token is string {
  return typeof token === 'string' && /^[A-Za-z0-9_-]{43}$/.test(token);
}
