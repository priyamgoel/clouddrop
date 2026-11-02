import { describe, expect, it } from 'vitest';
import { HttpError } from '../src/lib/http';
import {
  safeObjectName,
  validateContentType,
  validateFileName,
  validateFileSize,
  validateShareExpiry,
  validateUploadKind,
} from '../src/lib/validation';

const ALLOWED = new Set(['application/pdf', 'text/plain']);

describe('file validation', () => {
  it('trims a valid name', () => {
    expect(validateFileName('  notes.pdf  ')).toBe('notes.pdf');
  });

  it('rejects path traversal and control characters', () => {
    expect(() => validateFileName('../secret.txt')).toThrow(HttpError);
    expect(() => validateFileName('bad\\name.txt')).toThrow(HttpError);
    expect(() => validateFileName('bad\u0000name.txt')).toThrow(HttpError);
  });

  it('enforces the size limit', () => {
    expect(validateFileSize(1024, 10 * 1024)).toBe(1024);
    expect(() => validateFileSize(0, 10 * 1024)).toThrow(HttpError);
    expect(() => validateFileSize(20 * 1024, 10 * 1024)).toThrow(HttpError);
    expect(() => validateFileSize(1.5, 10 * 1024)).toThrow(HttpError);
  });

  it('only allows configured content types', () => {
    expect(validateContentType('application/pdf', ALLOWED)).toBe('application/pdf');
    expect(() => validateContentType('application/x-msdownload', ALLOWED)).toThrow(HttpError);
  });

  it('builds a safe S3 object name', () => {
    expect(safeObjectName('my notes (final).pdf')).toBe('my_notes__final_.pdf');
  });

  it('requires the MIME type to match the extension', () => {
    expect(validateUploadKind('notes.pdf', 'application/pdf', ALLOWED)).toEqual({
      extension: '.pdf',
      contentType: 'application/pdf',
    });

    expect(() => validateUploadKind('notes.pdf', 'text/plain', ALLOWED)).toThrow(
      HttpError,
    );
    expect(() => validateUploadKind('archive.zip', 'application/zip', ALLOWED)).toThrow(
      HttpError,
    );
    expect(() =>
      validateUploadKind(
        'notes.pdf',
        'application/pdf',
        new Set(['text/plain']),
      ),
    ).toThrow(HttpError);
  });
});

describe('share expiry validation', () => {
  it('defaults to one hour', () => {
    expect(validateShareExpiry(undefined)).toBe(3600);
  });

  it('accepts the allowed range and rejects values outside it', () => {
    expect(validateShareExpiry(300)).toBe(300);
    expect(validateShareExpiry(604800)).toBe(604800);
    expect(() => validateShareExpiry(299)).toThrow(HttpError);
    expect(() => validateShareExpiry(604801)).toThrow(HttpError);
    expect(() => validateShareExpiry('abc')).toThrow(HttpError);
  });
});
