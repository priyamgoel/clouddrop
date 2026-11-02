import { describe, expect, it } from 'vitest';
import { generateShareToken, hashToken, isValidTokenFormat } from '../src/lib/tokens';

describe('share tokens', () => {
  it('generates a URL-safe 43-character token', () => {
    const token = generateShareToken();
    expect(token).toHaveLength(43);
    expect(isValidTokenFormat(token)).toBe(true);
  });

  it('generates a different token every time', () => {
    expect(generateShareToken()).not.toBe(generateShareToken());
  });

  it('hashes deterministically without storing the raw token', () => {
    const token = generateShareToken();
    const hash = hashToken(token);

    expect(hash).toHaveLength(64);
    expect(hash).toBe(hashToken(token));
    expect(hash).not.toContain(token);
  });

  it('rejects malformed tokens', () => {
    expect(isValidTokenFormat('short')).toBe(false);
    expect(isValidTokenFormat('!'.repeat(43))).toBe(false);
    expect(isValidTokenFormat(undefined)).toBe(false);
  });
});
