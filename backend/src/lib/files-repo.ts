import { UpdateCommand } from '@aws-sdk/lib-dynamodb';
import { ddb, DeleteCommand, GetCommand, PutCommand, QueryCommand, tableName } from './db';

export type FileStatus = 'PENDING' | 'READY' | 'REJECTED';

export interface FileRecord {
  PK: string;
  SK: string;
  GSI1PK: string;
  GSI1SK: string;
  fileId: string;
  ownerSub: string;
  ownerEmail?: string;
  name: string;
  size: number;
  contentType: string;
  s3Key: string;
  status: FileStatus;
  createdAt: string;
  updatedAt: string;
}

export function makeFileRecord(input: {
  fileId: string;
  ownerSub: string;
  ownerEmail?: string;
  name: string;
  size: number;
  contentType: string;
  s3Key: string;
  now: string;
}): FileRecord {
  return {
    PK: `FILE#${input.fileId}`,
    SK: 'META',
    GSI1PK: `OWNER#${input.ownerSub}`,
    GSI1SK: `FILE#${input.now}#${input.fileId}`,
    fileId: input.fileId,
    ownerSub: input.ownerSub,
    ownerEmail: input.ownerEmail,
    name: input.name,
    size: input.size,
    contentType: input.contentType,
    s3Key: input.s3Key,
    status: 'PENDING',
    createdAt: input.now,
    updatedAt: input.now,
  };
}

export async function getFile(fileId: string): Promise<FileRecord | undefined> {
  const result = await ddb.send(
    new GetCommand({
      TableName: tableName,
      Key: { PK: `FILE#${fileId}`, SK: 'META' },
    }),
  );
  return result.Item as FileRecord | undefined;
}

export async function putFile(record: FileRecord): Promise<void> {
  await ddb.send(new PutCommand({ TableName: tableName, Item: record }));
}

export async function updateFile(
  fileId: string,
  values: Partial<Pick<FileRecord, 'status' | 'size' | 'contentType' | 'updatedAt'>>,
): Promise<void> {
  const names: Record<string, string> = {};
  const attrs: Record<string, unknown> = {};
  const sets: string[] = [];

  for (const [key, value] of Object.entries(values)) {
    if (value === undefined) continue;
    const nameKey = `#${key}`;
    const valueKey = `:${key}`;
    names[nameKey] = key;
    attrs[valueKey] = value;
    sets.push(`${nameKey} = ${valueKey}`);
  }

  if (sets.length === 0) return;

  await ddb.send(
    new UpdateCommand({
      TableName: tableName,
      Key: { PK: `FILE#${fileId}`, SK: 'META' },
      UpdateExpression: `SET ${sets.join(', ')}`,
      ExpressionAttributeNames: names,
      ExpressionAttributeValues: attrs,
    }),
  );
}

export async function deleteFileItem(fileId: string): Promise<void> {
  await ddb.send(
    new DeleteCommand({
      TableName: tableName,
      Key: { PK: `FILE#${fileId}`, SK: 'META' },
    }),
  );
}

export async function getUserUsage(ownerSub: string): Promise<{ usedBytes: number }> {
  let usedBytes = 0;
  let ExclusiveStartKey: Record<string, unknown> | undefined;

  do {
    const result = await ddb.send(
      new QueryCommand({
        TableName: tableName,
        IndexName: 'OwnerIndex',
        KeyConditionExpression: 'GSI1PK = :owner',
        ExpressionAttributeValues: { ':owner': `OWNER#${ownerSub}` },
        Limit: 100,
        ExclusiveStartKey,
      }),
    );

    for (const item of (result.Items ?? []) as FileRecord[]) {
      if (item.status !== 'REJECTED') {
        usedBytes += item.size || 0;
      }
    }

    ExclusiveStartKey = result.LastEvaluatedKey;
  } while (ExclusiveStartKey);

  return { usedBytes };
}

export async function listFiles(ownerSub: string): Promise<FileRecord[]> {
  const items: FileRecord[] = [];
  let ExclusiveStartKey: Record<string, unknown> | undefined;

  do {
    const result = await ddb.send(
      new QueryCommand({
        TableName: tableName,
        IndexName: 'OwnerIndex',
        KeyConditionExpression: 'GSI1PK = :owner',
        ExpressionAttributeValues: { ':owner': `OWNER#${ownerSub}` },
        ScanIndexForward: false,
        Limit: 100,
        ExclusiveStartKey,
      }),
    );

    items.push(...((result.Items ?? []) as FileRecord[]));
    ExclusiveStartKey = result.LastEvaluatedKey;
  } while (ExclusiveStartKey && items.length < 100);

  return items;
}
