export interface FileItem {
  fileId: string;
  name: string;
  size: number;
  contentType: string;
  status: 'PENDING' | 'READY' | 'REJECTED';
  createdAt: string;
}

export interface ShareItem {
  shareId: string;
  createdAt: string;
  expiresAt: string;
  revoked: boolean;
  downloadCount: number;
  maxDownloads: number;
  status: 'active' | 'expired' | 'revoked';
  url?: string;
}

export interface PresignedUpload {
  fileId: string;
  upload: {
    url: string;
    fields: Record<string, string>;
  };
  expiresIn: number;
}
