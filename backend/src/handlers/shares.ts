import { randomUUID } from 'node:crypto';
import { requireAuth, type AuthContext } from '../lib/auth';
import { config } from '../lib/config';
import { errorResponse, HttpError, json, parseBody } from '../lib/http';
import { getFile } from '../lib/files-repo';
import {
  getShare,
  listSharesForFile,
  listSharesForOwner,
  makeShareRecord,
  putShare,
  revokeShare,
} from '../lib/shares-repo';
import { generateShareToken, hashToken } from '../lib/tokens';
import { validateShareExpiry } from '../lib/validation';

export async function handler(event: any): Promise<any> {
  try {
    const auth = requireAuth(event);
    const method = event?.requestContext?.http?.method;
    const path = event?.rawPath ?? '';
    const fileId = event?.pathParameters?.fileId;
    const shareId = event?.pathParameters?.shareId;

    if (method === 'POST' && fileId && path.endsWith('/shares')) {
      return await createShare(event, fileId, auth);
    }

    if (method === 'GET' && fileId && path.endsWith('/shares')) {
      return await listShares(fileId, auth);
    }

    if (method === 'DELETE' && shareId) {
      return await revoke(fileId, shareId, auth);
    }

    return json(404, { error: 'not_found', message: 'Route not found.' });
  } catch (error) {
    return errorResponse(error);
  }
}

async function createShare(event: any, fileId: string, auth: AuthContext) {
  const body = event.body
    ? parseBody<{ expiresInSeconds?: unknown }>(event)
    : { expiresInSeconds: undefined };
  const expiresInSeconds = validateShareExpiry(body.expiresInSeconds);

  const file = await getFile(fileId);
  if (!file || file.ownerSub !== auth.sub) {
    throw new HttpError(404, 'file_not_found', 'File not found.');
  }
  if (file.status !== 'READY') {
    throw new HttpError(409, 'file_not_ready', 'This file is not ready to share yet.');
  }

  const now = new Date();
  const nowSeconds = Math.floor(now.getTime() / 1000);
  const activeShares = (await listSharesForOwner(auth.sub)).filter(
    (share) => !share.revoked && share.expiresAt > nowSeconds,
  );

  if (activeShares.length >= config.maxActiveSharesPerUser) {
    throw new HttpError(
      409,
      'share_limit_reached',
      `You can have at most ${config.maxActiveSharesPerUser} active links. Revoke an old link first.`,
    );
  }

  const token = generateShareToken();
  const expiresAt = nowSeconds + expiresInSeconds;
  const shareId = randomUUID();

  await putShare(
    makeShareRecord({
      shareId,
      token,
      tokenHash: hashToken(token),
      fileId,
      ownerSub: auth.sub,
      createdAt: now.toISOString(),
      expiresAt,
      maxDownloads: config.maxDownloadsPerShare,
    }),
  );

  const domain = event?.requestContext?.domainName;
  const stage = event?.requestContext?.stage;
  const apiBase =
    domain && stage
      ? stage === '$default'
        ? `https://${domain}`
        : `https://${domain}/${stage}`
      : '';
  const base = config.frontendUrl || apiBase;

  if (!base) {
    throw new HttpError(500, 'configuration_error', 'Could not build the share link.');
  }

  return json(200, {
    shareId,
    url: `${base.replace(/\/$/, '')}/s/${token}`,
    expiresAt: new Date(expiresAt * 1000).toISOString(),
    expiresInSeconds,
  });
}

async function listShares(fileId: string, auth: AuthContext) {
  const file = await getFile(fileId);
  if (!file || file.ownerSub !== auth.sub) {
    throw new HttpError(404, 'file_not_found', 'File not found.');
  }

  const now = Math.floor(Date.now() / 1000);
  const shares = (await listSharesForFile(fileId))
    .filter((share) => share.ownerSub === auth.sub)
    .map((share) => {
      const status = share.revoked
        ? 'revoked'
        : share.expiresAt <= now
          ? 'expired'
          : 'active';
      const base = config.frontendUrl.replace(/\/$/, '');

      return {
        shareId: share.shareId,
        createdAt: share.createdAt,
        expiresAt: new Date(share.expiresAt * 1000).toISOString(),
        revoked: share.revoked,
        downloadCount: share.downloadCount ?? 0,
        maxDownloads: share.maxDownloads ?? config.maxDownloadsPerShare,
        status,
        url:
          status === 'active' && share.token && base
            ? `${base}/s/${share.token}`
            : undefined,
      };
    });

  return json(200, { shares });
}

async function revoke(fileId: string | undefined, shareId: string, auth: AuthContext) {
  const share = await getShare(shareId);

  if (!share || share.ownerSub !== auth.sub) {
    throw new HttpError(404, 'share_not_found', 'Share link not found.');
  }

  if (fileId && share.fileId !== fileId) {
    throw new HttpError(404, 'share_not_found', 'Share link not found.');
  }

  await revokeShare(shareId);
  return json(200, { ok: true });
}
