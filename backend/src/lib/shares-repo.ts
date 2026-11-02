import {
  BatchWriteCommand,
  ddb,
  GetCommand,
  PutCommand,
  QueryCommand,
  shareKey,
  tableName,
  UpdateCommand,
} from './db';

export interface ShareRecord {
  PK: string;
  SK: string;
  GSI2PK: string;
  GSI2SK: string;
  GSI3PK: string;
  GSI3SK: string;
  GSI4PK: string;
  GSI4SK: string;
  shareId: string;
  token: string;
  tokenHash: string;
  fileId: string;
  ownerSub: string;
  createdAt: string;
  expiresAt: number;
  revoked: boolean;
  downloadCount: number;
  maxDownloads: number;
  lastDownloadAt?: string;
  ttl: number;
}

export function makeShareRecord(input: {
  shareId: string;
  token: string;
  tokenHash: string;
  fileId: string;
  ownerSub: string;
  createdAt: string;
  expiresAt: number;
  maxDownloads: number;
}): ShareRecord {
  return {
    ...shareKey(input.shareId),
    GSI2PK: `TOKEN#${input.tokenHash}`,
    GSI2SK: 'META',
    GSI3PK: `FILE#${input.fileId}`,
    GSI3SK: `SHARE#${input.createdAt}#${input.shareId}`,
    GSI4PK: `OWNER#${input.ownerSub}`,
    GSI4SK: `SHARE#${input.createdAt}#${input.shareId}`,
    shareId: input.shareId,
    token: input.token,
    tokenHash: input.tokenHash,
    fileId: input.fileId,
    ownerSub: input.ownerSub,
    createdAt: input.createdAt,
    expiresAt: input.expiresAt,
    revoked: false,
    downloadCount: 0,
    maxDownloads: input.maxDownloads,
    ttl: input.expiresAt + 7 * 24 * 60 * 60,
  };
}

export async function putShare(record: ShareRecord): Promise<void> {
  await ddb.send(new PutCommand({ TableName: tableName, Item: record }));
}

export async function getShare(shareId: string): Promise<ShareRecord | undefined> {
  const result = await ddb.send(
    new GetCommand({
      TableName: tableName,
      Key: shareKey(shareId),
    }),
  );
  return result.Item as ShareRecord | undefined;
}

export async function getShareByTokenHash(
  tokenHash: string,
): Promise<ShareRecord | undefined> {
  const result = await ddb.send(
    new QueryCommand({
      TableName: tableName,
      IndexName: 'TokenIndex',
      KeyConditionExpression: 'GSI2PK = :token',
      ExpressionAttributeValues: { ':token': `TOKEN#${tokenHash}` },
      Limit: 1,
    }),
  );
  return (result.Items?.[0] as ShareRecord | undefined) ?? undefined;
}

export async function listSharesForFile(fileId: string): Promise<ShareRecord[]> {
  const items: ShareRecord[] = [];
  let ExclusiveStartKey: Record<string, unknown> | undefined;

  do {
    const result = await ddb.send(
      new QueryCommand({
        TableName: tableName,
        IndexName: 'FileSharesIndex',
        KeyConditionExpression: 'GSI3PK = :file',
        ExpressionAttributeValues: { ':file': `FILE#${fileId}` },
        ScanIndexForward: false,
        Limit: 100,
        ExclusiveStartKey,
      }),
    );

    items.push(...((result.Items ?? []) as ShareRecord[]));
    ExclusiveStartKey = result.LastEvaluatedKey;
  } while (ExclusiveStartKey && items.length < 100);

  return items;
}

export async function listSharesForOwner(ownerSub: string): Promise<ShareRecord[]> {
  const items: ShareRecord[] = [];
  let ExclusiveStartKey: Record<string, unknown> | undefined;

  do {
    const result = await ddb.send(
      new QueryCommand({
        TableName: tableName,
        IndexName: 'OwnerSharesIndex',
        KeyConditionExpression: 'GSI4PK = :owner',
        ExpressionAttributeValues: { ':owner': `OWNER#${ownerSub}` },
        ScanIndexForward: false,
        Limit: 100,
        ExclusiveStartKey,
      }),
    );

    items.push(...((result.Items ?? []) as ShareRecord[]));
    ExclusiveStartKey = result.LastEvaluatedKey;
  } while (ExclusiveStartKey && items.length < 100);

  return items;
}

export async function revokeShare(shareId: string): Promise<void> {
  await ddb.send(
    new UpdateCommand({
      TableName: tableName,
      Key: shareKey(shareId),
      UpdateExpression: 'SET revoked = :true, revokedAt = :now',
      ExpressionAttributeValues: {
        ':true': true,
        ':now': new Date().toISOString(),
      },
    }),
  );
}

/**
 * Atomically claims one download. Returns false when the link has reached its
 * download cap (or was removed).
 */
export async function claimDownload(shareId: string): Promise<boolean> {
  try {
    await ddb.send(
      new UpdateCommand({
        TableName: tableName,
        Key: shareKey(shareId),
        UpdateExpression:
          'SET downloadCount = if_not_exists(downloadCount, :zero) + :one, lastDownloadAt = :now',
        ConditionExpression:
          'attribute_exists(PK) AND (attribute_not_exists(maxDownloads) OR attribute_not_exists(downloadCount) OR downloadCount < maxDownloads)',
        ExpressionAttributeValues: {
          ':zero': 0,
          ':one': 1,
          ':now': new Date().toISOString(),
        },
      }),
    );
    return true;
  } catch (error: any) {
    if (error?.name === 'ConditionalCheckFailedException') {
      return false;
    }
    throw error;
  }
}

export async function deleteSharesForFile(fileId: string): Promise<void> {
  const shares = await listSharesForFile(fileId);

  for (let index = 0; index < shares.length; index += 25) {
    const batch = shares.slice(index, index + 25);
    await ddb.send(
      new BatchWriteCommand({
        RequestItems: {
          [tableName]: batch.map((share) => ({
            DeleteRequest: { Key: { PK: share.PK, SK: share.SK } },
          })),
        },
      }),
    );
  }
}
