import { GetObjectCommand } from '@aws-sdk/client-s3';
import { getSignedUrl } from '@aws-sdk/s3-request-presigner';
import { config } from '../lib/config';
import { errorResponse, HttpError, json } from '../lib/http';
import { getFile, type FileRecord } from '../lib/files-repo';
import { claimDownload, getShareByTokenHash, type ShareRecord } from '../lib/shares-repo';
import { fileBucket, s3 } from '../lib/s3';
import { hashToken, isValidTokenFormat } from '../lib/tokens';

type PreviewType = 'image' | 'pdf' | 'text' | 'none';

export async function handler(event: any): Promise<any> {
  try {
    const path = event?.requestContext?.http?.path ?? event?.rawPath ?? '';
    const token = event?.pathParameters?.token;

    if (path.endsWith('/download')) {
      return await downloadAsJson(token);
    }

    if (path.includes('/public/shares/')) {
      return await shareMetadata(token);
    }

    // Backwards-compatible direct link: /s/{token} redirects straight to S3.
    return await redirectToDownload(token);
  } catch (error) {
    return errorResponse(error);
  }
}

async function shareMetadata(token: unknown) {
  const { share, file } = await loadValidShare(token);
  const previewType = getPreviewType(file);
  let previewUrl: string | undefined;

  if (previewType !== 'none') {
    previewUrl = await getSignedUrl(
      s3,
      new GetObjectCommand({
        Bucket: fileBucket,
        Key: file.s3Key,
        ResponseContentDisposition: 'inline',
        ResponseContentType: file.contentType,
      }),
      { expiresIn: 300 },
    );
  }

  return json(200, {
    fileName: file.name,
    size: file.size,
    contentType: file.contentType,
    expiresAt: new Date(share.expiresAt * 1000).toISOString(),
    previewType,
    previewUrl,
  });
}

async function downloadAsJson(token: unknown) {
  const { share, file } = await loadValidShare(token);
  await claimOrReject(share);
  const downloadUrl = await createDownloadUrl(file);

  return json(200, {
    downloadUrl,
    expiresIn: config.downloadUrlTtl,
  });
}

async function redirectToDownload(token: unknown) {
  const { share, file } = await loadValidShare(token);
  await claimOrReject(share);
  const downloadUrl = await createDownloadUrl(file);

  return {
    statusCode: 302,
    headers: {
      Location: downloadUrl,
      'Cache-Control': 'no-store',
      'Referrer-Policy': 'no-referrer',
    },
    body: '',
  };
}

async function loadValidShare(
  token: unknown,
): Promise<{ share: ShareRecord; file: FileRecord }> {
  if (!isValidTokenFormat(token)) {
    throw new HttpError(404, 'link_not_found', 'This link is not valid.');
  }

  const share = await getShareByTokenHash(hashToken(token));
  if (!share) {
    throw new HttpError(404, 'link_not_found', 'This link is not valid.');
  }

  if (share.revoked) {
    throw new HttpError(
      410,
      'link_revoked',
      'This link has been revoked by the owner.',
    );
  }

  if (share.expiresAt <= Math.floor(Date.now() / 1000)) {
    throw new HttpError(410, 'link_expired', 'This link has expired.');
  }

  const maxDownloads = share.maxDownloads ?? Number.POSITIVE_INFINITY;
  if ((share.downloadCount ?? 0) >= maxDownloads) {
    throw new HttpError(
      410,
      'download_limit_reached',
      'This link has reached its download limit.',
    );
  }

  const file = await getFile(share.fileId);
  if (!file || file.status !== 'READY') {
    throw new HttpError(410, 'file_unavailable', 'This file is no longer available.');
  }

  return { share, file };
}

async function claimOrReject(share: ShareRecord): Promise<void> {
  const claimed = await claimDownload(share.shareId);
  if (!claimed) {
    throw new HttpError(
      410,
      'download_limit_reached',
      'This link has reached its download limit.',
    );
  }
}

async function createDownloadUrl(file: FileRecord): Promise<string> {
  return getSignedUrl(
    s3,
    new GetObjectCommand({
      Bucket: fileBucket,
      Key: file.s3Key,
      ResponseContentDisposition: `attachment; filename*=UTF-8''${encodeURIComponent(file.name)}`,
    }),
    { expiresIn: config.downloadUrlTtl },
  );
}

function getPreviewType(file: FileRecord): PreviewType {
  if (file.contentType.startsWith('image/')) return 'image';
  if (file.contentType === 'application/pdf') return 'pdf';
  if (file.contentType.startsWith('text/')) return 'text';
  return 'none';
}
