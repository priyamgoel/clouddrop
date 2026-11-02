import { HttpError } from './http';

export const MAX_NAME_LENGTH = 200;
export const MIN_SHARE_SECONDS = 300;
export const MAX_SHARE_SECONDS = 604_800;

export const EXTENSION_TYPES: Record<string, string> = {
  '.pdf': 'application/pdf',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.txt': 'text/plain',
  '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
};

export function validateFileName(value: unknown): string {
  if (typeof value !== 'string') {
    throw new HttpError(400, 'invalid_name', 'File name is required.');
  }

  const name = value.trim();
  if (!name || name.length > MAX_NAME_LENGTH) {
    throw new HttpError(
      400,
      'invalid_name',
      `File name must be between 1 and ${MAX_NAME_LENGTH} characters.`,
    );
  }

  if (/[\\/\u0000-\u001f\u007f]/.test(name)) {
    throw new HttpError(400, 'invalid_name', 'File name contains invalid characters.');
  }

  return name;
}

export function validateFileSize(value: unknown, maxBytes: number): number {
  if (
    typeof value !== 'number' ||
    !Number.isInteger(value) ||
    value <= 0 ||
    value > maxBytes
  ) {
    throw new HttpError(
      400,
      'invalid_size',
      `File size must be between 1 byte and ${Math.floor(maxBytes / 1024 / 1024)} MB.`,
    );
  }

  return value;
}

export function validateContentType(value: unknown, allowed: Set<string>): string {
  if (typeof value !== 'string' || !allowed.has(value)) {
    throw new HttpError(400, 'invalid_type', 'This file type is not allowed.');
  }

  return value;
}

/**
 * Enforces both the extension and the MIME type so a file cannot be renamed to a
 * narrower-looking type while keeping an arbitrary MIME type.
 */
export function validateUploadKind(
  name: string,
  value: unknown,
  allowed: Set<string>,
): { extension: string; contentType: string } {
  const dot = name.lastIndexOf('.');
  const extension = dot >= 0 ? name.slice(dot).toLowerCase() : '';
  const expected = EXTENSION_TYPES[extension];

  if (!expected) {
    throw new HttpError(
      400,
      'invalid_type',
      'Only PDF, PNG, JPG, WEBP, TXT, and DOCX files are allowed.',
    );
  }

  if (value !== expected) {
    throw new HttpError(
      400,
      'invalid_type',
      'The file type does not match its extension.',
    );
  }

  if (!allowed.has(expected)) {
    throw new HttpError(400, 'invalid_type', 'This file type is not allowed.');
  }

  return { extension, contentType: expected };
}

export function validateShareExpiry(value: unknown): number {
  const seconds = value === undefined ? 3600 : Number(value);

  if (
    !Number.isInteger(seconds) ||
    seconds < MIN_SHARE_SECONDS ||
    seconds > MAX_SHARE_SECONDS
  ) {
    throw new HttpError(
      400,
      'invalid_expiry',
      `Link expiry must be between ${MIN_SHARE_SECONDS} and ${MAX_SHARE_SECONDS} seconds.`,
    );
  }

  return seconds;
}

export function safeObjectName(name: string): string {
  const cleaned = name.replace(/[^a-zA-Z0-9._-]/g, '_');
  return cleaned.slice(-120) || 'file';
}
