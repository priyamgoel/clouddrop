function required(name: string): string {
  const value = process.env[name];
  if (!value) {
    throw new Error(`Missing required environment variable: ${name}`);
  }
  return value;
}

const DEFAULT_TYPES = [
  'application/pdf',
  'image/png',
  'image/jpeg',
  'image/webp',
  'text/plain',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
];

export const config = {
  tableName: required('TABLE_NAME'),
  fileBucket: required('FILE_BUCKET'),
  frontendUrl: process.env.FRONTEND_URL || '',
  maxFileSize: Number(process.env.MAX_FILE_SIZE || 2 * 1024 * 1024),
  maxUserStorageBytes: Number(process.env.MAX_USER_STORAGE || 100 * 1024 * 1024),
  maxActiveSharesPerUser: Number(process.env.MAX_ACTIVE_SHARES || 5),
  maxDownloadsPerShare: Number(process.env.MAX_DOWNLOADS_PER_SHARE || 50),
  uploadUrlTtl: Number(process.env.UPLOAD_URL_TTL || 300),
  downloadUrlTtl: Number(process.env.DOWNLOAD_URL_TTL || 60),
  allowedTypes: new Set(
    (process.env.ALLOWED_TYPES || DEFAULT_TYPES.join(','))
      .split(',')
      .map((value) => value.trim())
      .filter(Boolean),
  ),
};
