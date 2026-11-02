import { DynamoDBClient } from '@aws-sdk/client-dynamodb';
import {
  BatchWriteCommand,
  DeleteCommand,
  DynamoDBDocumentClient,
  GetCommand,
  PutCommand,
  QueryCommand,
  UpdateCommand,
} from '@aws-sdk/lib-dynamodb';

export const ddb = DynamoDBDocumentClient.from(new DynamoDBClient({}), {
  marshallOptions: { removeUndefinedValues: true },
});

export const tableName = process.env.TABLE_NAME as string;

export function fileKey(fileId: string) {
  return { PK: `FILE#${fileId}`, SK: 'META' };
}

export function shareKey(shareId: string) {
  return { PK: `SHARE#${shareId}`, SK: 'META' };
}

export { BatchWriteCommand, DeleteCommand, GetCommand, PutCommand, QueryCommand, UpdateCommand };
