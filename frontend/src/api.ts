import { getIdToken } from './auth';
import type { FileItem, PresignedUpload, ShareItem } from './types';

const API_URL = import.meta.env.VITE_API_URL;

const CONTENT_TYPES: Record<string, string> = {
  '.pdf': 'application/pdf',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.txt': 'text/plain',
  '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
};

function contentTypeFor(file: File): string {
  const dot = file.name.lastIndexOf('.');
  const extension = dot >= 0 ? file.name.slice(dot).toLowerCase() : '';
  return CONTENT_TYPES[extension] ?? file.type;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = await getIdToken();
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init.headers ?? {}),
      Authorization: `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.message || `Request failed (${response.status}).`);
  }

  return (await response.json()) as T;
}

export const api = {
  listFiles: () =>
    request<{
      files: FileItem[];
      usage: { usedBytes: number; activeLinks: number; maxActiveLinks: number };
    }>('/files'),

  createUpload: (file: File) =>
    request<PresignedUpload>('/files', {
      method: 'POST',
      body: JSON.stringify({
        name: file.name,
        size: file.size,
        contentType: contentTypeFor(file),
      }),
    }),

  completeUpload: (fileId: string) =>
    request<{ file: FileItem }>(`/files/${fileId}/complete`, { method: 'POST' }),

  downloadFile: (fileId: string) =>
    request<{ downloadUrl: string; expiresIn: number }>(`/files/${fileId}/download`),

  deleteFile: (fileId: string) =>
    request<{ ok: boolean }>(`/files/${fileId}`, { method: 'DELETE' }),

  listShares: (fileId: string) =>
    request<{ shares: ShareItem[] }>(`/files/${fileId}/shares`),

  createShare: (fileId: string, expiresInSeconds: number) =>
    request<{ shareId: string; url: string; expiresAt: string }>(
      `/files/${fileId}/shares`,
      {
        method: 'POST',
        body: JSON.stringify({ expiresInSeconds }),
      },
    ),

  revokeShare: (shareId: string) =>
    request<{ ok: boolean }>(`/shares/${shareId}`, { method: 'DELETE' }),
};

export function uploadToS3(
  file: File,
  upload: PresignedUpload['upload'],
  onProgress: (percent: number) => void,
): Promise<void> {
  return new Promise((resolve, reject) => {
    const form = new FormData();
    Object.entries(upload.fields).forEach(([key, value]) => form.append(key, value));
    form.append('file', file);

    const xhr = new XMLHttpRequest();
    xhr.open('POST', upload.url);

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    };

    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve();
      } else {
        reject(new Error(`Upload failed (${xhr.status}). Check the file type and size.`));
      }
    };

    xhr.onerror = () => reject(new Error('Network error while uploading the file.'));
    xhr.send(form);
  });
}
