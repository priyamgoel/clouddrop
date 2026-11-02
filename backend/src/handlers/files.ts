import { randomUUID } from 'node:crypto';
import {
  DeleteObjectCommand,
  GetObjectCommand,
  HeadObjectCommand,
} from '@aws-sdk/client-s3';
import { createPresignedPost } from '@aws-sdk/s3-presigned-post';
import { getSignedUrl } from '@aws-sdk/s3-request-presigner';
import { requireAuth, type AuthContext } from '../lib/auth';
import { config } from '../lib/config';
import { errorResponse, HttpError, json, parseBody } from '../lib/http';
import {
  deleteFileItem,
  getFile,
  getUserUsage,
  listFiles,
  makeFileRecord,
  putFile,
  updateFile,
  type FileRecord,
} from '../lib/files-repo';
import { deleteSharesForFile, listSharesForOwner } from '../lib/shares-repo';
import { fileBucket, s3 } from '../lib/s3';
import {
  safeObjectName,
  validateFileName,
  validateFileSize,
  validateUploadKind,
} from '../lib/validation';

export async function handler(event: any): Promise<any> {
  try {
    const auth = requireAuth(event);
    const method = event?.requestContext?.http?.method;
    const path = event?.rawPath ?? '';
    const fileId = event?.pathParameters?.fileId;

    if (method === 'POST' && path.endsWith('/files')) {
      return await createUpload(event, auth);
    }

    if (method === 'POST' && fileId && path.endsWith('/complete')) {
      return await completeUpload(fileId, auth);
    }

    if (method === 'GET' && path.endsWith('/files')) {
      return await listMyFiles(auth);
    }

    if (method === 'GET' && fileId && path.endsWith('/download')) {
      return await downloadOwnFile(fileId, auth);
    }

    if (method === 'DELETE' && fileId) {
      return await removeFile(fileId, auth);
    }

    return json(404, { error: 'not_found', message: 'Route not found.' });
  } catch (error) {
    return errorResponse(error);
  }
}

async function createUpload(event: any, auth: AuthContext) {
  const body = parseBody<{ name?: unknown; size?: unknown; contentType?: unknown }>(event);
  const name = validateFileName(body.name);
  const size = validateFileSize(body.size, config.maxFileSize);
  const { contentType } = validateUploadKind(name, body.contentType, config.allowedTypes);

  const { usedBytes } = await getUserUsage(auth.sub);
  if (usedBytes + size > config.maxUserStorageBytes) {
    throw new HttpError(
      409,
      'storage_limit_reached',
      `Each account can store up to ${Math.floor(config.maxUserStorageBytes / 1024 / 1024)} MB.`,
    );
  }

  const fileId = randomUUID();
  const now = new Date().toISOString();
  const s3Key = `uploads/${auth.sub}/${fileId}/${safeObjectName(name)}`;

  await putFile(
    makeFileRecord({
      fileId,
      ownerSub: auth.sub,
      ownerEmail: auth.email,
      name,
      size,
      contentType,
      s3Key,
      now,
    }),
  );

  const { url, fields } = await createPresignedPost(s3, {
    Bucket: fileBucket,
    Key: s3Key,
    Expires: config.uploadUrlTtl,
    Conditions: [
      ['content-length-range', 1, config.maxFileSize],
      ['eq', '$Content-Type', contentType],
      ['starts-with', '$key', `uploads/${auth.sub}/${fileId}/`],
    ],
    Fields: { 'Content-Type': contentType },
  });

  return json(200, {
    fileId,
    upload: { url, fields },
    expiresIn: config.uploadUrlTtl,
  });
}

async function completeUpload(fileId: string, auth: AuthContext) {
  const file = await getOwnedFile(fileId, auth);

  if (file.status === 'READY') {
    return json(200, { file: publicFile(file) });
  }

  let head;
  try {
    head = await s3.send(
      new HeadObjectCommand({ Bucket: fileBucket, Key: file.s3Key }),
    );
  } catch {
    throw new HttpError(
      409,
      'upload_missing',
      'The file was not uploaded to storage. Please try again.',
    );
  }

  const size = head.ContentLength ?? 0;
  const contentType = head.ContentType ?? file.contentType;

  if (size <= 0 || size > config.maxFileSize || !config.allowedTypes.has(contentType)) {
    await s3
      .send(new DeleteObjectCommand({ Bucket: fileBucket, Key: file.s3Key }))
      .catch(() => undefined);
    await updateFile(fileId, {
      status: 'REJECTED',
      updatedAt: new Date().toISOString(),
    });

    throw new HttpError(
      400,
      'invalid_upload',
      'The uploaded file is too large or has an unsupported type.',
    );
  }

  await updateFile(fileId, {
    status: 'READY',
    size,
    contentType,
    updatedAt: new Date().toISOString(),
  });

  const updated = await getFile(fileId);
  return json(200, { file: publicFile(updated ?? file) });
}

async function listMyFiles(auth: AuthContext) {
  const [files, usage, shares] = await Promise.all([
    listFiles(auth.sub),
    getUserUsage(auth.sub),
    listSharesForOwner(auth.sub),
  ]);

  const now = Math.floor(Date.now() / 1000);
  const activeLinks = shares.filter(
    (share) => !share.revoked && share.expiresAt > now,
  ).length;

  return json(200, {
    files: files.map(publicFile),
    usage: {
      ...usage,
      activeLinks,
      maxActiveLinks: config.maxActiveSharesPerUser,
    },
  });
}

async function downloadOwnFile(fileId: string, auth: AuthContext) {
  const file = await getOwnedFile(fileId, auth);

  if (file.status !== 'READY') {
    throw new HttpError(409, 'file_not_ready', 'This file is not ready yet.');
  }

  const downloadUrl = await getSignedUrl(
    s3,
    new GetObjectCommand({
      Bucket: fileBucket,
      Key: file.s3Key,
      ResponseContentDisposition: `attachment; filename*=UTF-8''${encodeURIComponent(file.name)}`,
    }),
    { expiresIn: 300 },
  );

  return json(200, { downloadUrl, expiresIn: 300 });
}

async function removeFile(fileId: string, auth: AuthContext) {
  const file = await getOwnedFile(fileId, auth);

  await s3
    .send(new DeleteObjectCommand({ Bucket: fileBucket, Key: file.s3Key }))
    .catch((error) => {
      if (error?.$metadata?.httpStatusCode !== 404) throw error;
    });

  await deleteSharesForFile(fileId);
  await deleteFileItem(fileId);

  return json(200, { ok: true });
}

async function getOwnedFile(fileId: string, auth: AuthContext): Promise<FileRecord> {
  const file = await getFile(fileId);

  // Return 404 for someone else's file so IDs cannot be enumerated.
  if (!file || file.ownerSub !== auth.sub) {
    throw new HttpError(404, 'file_not_found', 'File not found.');
  }

  return file;
}

function publicFile(file: FileRecord) {
  return {
    fileId: file.fileId,
    name: file.name,
    size: file.size,
    contentType: file.contentType,
    status: file.status,
    createdAt: file.createdAt,
  };
}
