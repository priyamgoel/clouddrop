export class HttpError extends Error {
  constructor(
    public readonly statusCode: number,
    public readonly code: string,
    message: string,
  ) {
    super(message);
    this.name = 'HttpError';
  }
}

export function json(statusCode: number, body: unknown) {
  return {
    statusCode,
    headers: {
      'Content-Type': 'application/json',
      'Cache-Control': 'no-store',
    },
    body: JSON.stringify(body),
  };
}

export function errorResponse(error: unknown) {
  if (error instanceof HttpError) {
    return json(error.statusCode, { error: error.code, message: error.message });
  }

  console.error('Unhandled error', error);
  return json(500, {
    error: 'internal_error',
    message: 'Something went wrong. Please try again.',
  });
}

export function parseBody<T>(event: any): T {
  if (!event?.body) {
    throw new HttpError(400, 'invalid_body', 'Request body is required.');
  }

  const raw = event.isBase64Encoded
    ? Buffer.from(event.body, 'base64').toString('utf8')
    : event.body;

  if (typeof raw !== 'string' || raw.length > 1_000_000) {
    throw new HttpError(400, 'invalid_body', 'Request body is too large.');
  }

  try {
    return JSON.parse(raw) as T;
  } catch {
    throw new HttpError(400, 'invalid_json', 'Request body must be valid JSON.');
  }
}
