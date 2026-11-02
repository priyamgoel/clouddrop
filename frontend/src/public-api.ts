const API_URL = import.meta.env.VITE_API_URL;

export type PreviewType = 'image' | 'pdf' | 'text' | 'none';

export interface ShareInfo {
  fileName: string;
  size: number;
  contentType: string;
  expiresAt: string;
  previewType: PreviewType;
  previewUrl?: string;
}

export class ShareError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
  ) {
    super(message);
    this.name = 'ShareError';
  }
}

async function parseError(response: Response): Promise<ShareError> {
  const body = await response.json().catch(() => ({}));
  return new ShareError(
    response.status,
    body.error || 'request_failed',
    body.message || 'This link could not be opened.',
  );
}

export async function getShareInfo(token: string): Promise<ShareInfo> {
  let response: Response;

  try {
    response = await fetch(
      `${API_URL}/public/shares/${encodeURIComponent(token)}`,
    );
  } catch {
    throw new ShareError(0, 'network_error', 'Could not reach CloudDrop. Try again.');
  }

  if (!response.ok) throw await parseError(response);
  return (await response.json()) as ShareInfo;
}

export async function getShareDownload(
  token: string,
): Promise<{ downloadUrl: string; expiresIn: number }> {
  let response: Response;

  try {
    response = await fetch(
      `${API_URL}/public/shares/${encodeURIComponent(token)}/download`,
    );
  } catch {
    throw new ShareError(0, 'network_error', 'Could not reach CloudDrop. Try again.');
  }

  if (!response.ok) throw await parseError(response);
  return (await response.json()) as { downloadUrl: string; expiresIn: number };
}
