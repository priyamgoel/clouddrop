import { S3Client } from '@aws-sdk/client-s3';

export const s3 = new S3Client({});

export const fileBucket = process.env.FILE_BUCKET as string;
