import { useRef, useState, type DragEvent } from 'react';
import { api } from '../api';
import { formatBytes, formatDate, fileExtension } from '../lib/format';
import type { FileItem } from '../types';
import { ShareDialog } from './ShareDialog';

interface Props {
  email: string;
  files: FileItem[];
  usedBytes: number;
  activeLinks: number;
  maxActiveLinks: number;
  loading: boolean;
  uploading: boolean;
  progress: number;
  error: string;
  onClearError: () => void;
  onRefresh: () => void;
  onSignOut: () => void;
  onUpload: (file: File) => void;
}

const ALLOWED_EXTENSIONS = ['.pdf', '.png', '.jpg', '.jpeg', '.webp', '.txt', '.docx'];

export function Dashboard({
  email,
  files,
  usedBytes,
  activeLinks,
  maxActiveLinks,
  loading,
  uploading,
  progress,
  error,
  onClearError,
  onRefresh,
  onSignOut,
  onUpload,
}: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragActive, setDragActive] = useState(false);
  const [shareFile, setShareFile] = useState<FileItem | null>(null);
  const [downloadingId, setDownloadingId] = useState('');
  const [deletingId, setDeletingId] = useState('');
  const [actionError, setActionError] = useState('');

  const storagePercent = Math.min(100, Math.round((usedBytes / (100 * 1024 * 1024)) * 100));
  const initial = email.trim().charAt(0).toUpperCase() || 'C';

  function pickFile(file: File) {
    setActionError('');

    if (file.size > 2 * 1024 * 1024) {
      setActionError('Files must be 2 MB or smaller.');
      return;
    }

    if (!ALLOWED_EXTENSIONS.includes(fileExtension(file.name))) {
      setActionError(`Unsupported file type. Allowed: ${ALLOWED_EXTENSIONS.join(', ')}`);
      return;
    }

    onUpload(file);
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragActive(false);
    const file = event.dataTransfer.files?.[0];
    if (file) pickFile(file);
  }

  async function downloadFile(file: FileItem) {
    setDownloadingId(file.fileId);
    setActionError('');

    try {
      const result = await api.downloadFile(file.fileId);
      window.location.assign(result.downloadUrl);
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : 'Could not download the file.');
    } finally {
      setDownloadingId('');
    }
  }

  async function deleteFile(file: FileItem) {
    if (!window.confirm(`Delete "${file.name}" and all of its share links?`)) return;

    setDeletingId(file.fileId);
    setActionError('');

    try {
      await api.deleteFile(file.fileId);
      onRefresh();
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : 'Could not delete the file.');
    } finally {
      setDeletingId('');
    }
  }

  return (
    <div className="workspace">
      <header className="site-nav workspace-nav">
        <a className="brand" href="/" aria-label="CloudDrop workspace">
          <span className="brand-mark">CD</span>
          <span className="brand-word">CloudDrop</span>
          <span className="nav-divider" aria-hidden="true" />
          <span className="nav-context">Workspace</span>
        </a>

        <div className="header-actions">
          <span className="user-chip" title={email}>
            <span className="avatar">{initial}</span>
            <span className="user-email">{email}</span>
          </span>
          <button className="button ghost small" type="button" onClick={onSignOut}>
            Sign out
          </button>
        </div>
      </header>

      <main className="workspace-main">
        <section className="workspace-hero">
          <div>
            <span className="eyebrow">Your workspace</span>
            <h1>Files, links, and control.</h1>
            <p>
              Upload a document, create a link with an expiry, and revoke it whenever you
              want. Every download is checked server-side first.
            </p>
          </div>

          <div className="stats-row">
            <div className="stat-card">
              <span>Per file</span>
              <strong>2 MB</strong>
            </div>
            <div className="stat-card">
              <span>Storage / 100 MB</span>
              <strong>{formatBytes(usedBytes)}</strong>
            </div>
            <div className="stat-card stat-accent">
              <span>Active links</span>
              <strong>
                {activeLinks} / {maxActiveLinks}
              </strong>
            </div>
          </div>
        </section>

        {(error || actionError) && (
          <div className="alert error dismissible">
            <span>{error || actionError}</span>
            <button
              type="button"
              onClick={() => {
                setActionError('');
                onClearError();
              }}
              aria-label="Dismiss error"
            >
              x
            </button>
          </div>
        )}

        <section className="workspace-grid">
          <div className="upload-panel">
            <div className="panel-head">
              <div>
                <h2>Upload a file</h2>
                <p>Straight to private storage. No server in the middle.</p>
              </div>
              <span className="chip ready">Private</span>
            </div>

            <div
              className={dragActive ? 'dropzone active' : 'dropzone'}
              onDragOver={(event) => {
                event.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={handleDrop}
              onClick={() => !uploading && inputRef.current?.click()}
              onKeyDown={(event) => {
                if (!uploading && (event.key === 'Enter' || event.key === ' ')) {
                  inputRef.current?.click();
                }
              }}
              role="button"
              tabIndex={0}
            >
              <input
                ref={inputRef}
                type="file"
                accept={ALLOWED_EXTENSIONS.join(',')}
                hidden
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  if (file) pickFile(file);
                  event.target.value = '';
                }}
              />

              <div className="upload-visual">
                <span>+</span>
              </div>
              <div className="dropzone-copy">
                <strong>{uploading ? 'Uploading your file...' : 'Drop a file here'}</strong>
                <span>
                  {uploading
                    ? `${progress}% complete`
                    : 'or click to browse. PDF, image, DOCX, or TXT up to 2 MB.'}
                </span>
              </div>
              {!uploading && <span className="dropzone-action">Browse</span>}
            </div>

            {uploading && (
              <div className="progress-track" aria-label="Upload progress">
                <div className="progress-bar" style={{ width: `${progress}%` }} />
              </div>
            )}

            <div className="upload-meta">
              <span>PDF, PNG, JPG, WEBP, TXT, DOCX</span>
              <span>2 MB per file - 100 MB per account</span>
            </div>

            <div className="quota-meter">
              <div className="quota-head">
                <span>Storage used</span>
                <strong>{formatBytes(usedBytes)} of 100 MB</strong>
              </div>
              <div className="quota-track" aria-hidden="true">
                <div className="quota-fill" style={{ width: `${storagePercent}%` }} />
              </div>
              <div className="quota-foot">
                <span>No file-count limit</span>
                <span>Up to 5 active links</span>
              </div>
            </div>

            <div className="upload-footnote">
              <span className="live-dot" />
              Encrypted at rest with SSE-S3. Every download is checked first.
            </div>
          </div>

          <aside className="share-guide">
            <span className="eyebrow">How sharing works</span>
            <ol>
              <li>
                <span>01</span>
                <div>
                  <strong>Upload</strong>
                  <p>Your file goes straight to a private S3 bucket.</p>
                </div>
              </li>
              <li>
                <span>02</span>
                <div>
                  <strong>Create a link</strong>
                  <p>Pick an expiry from five minutes to seven days.</p>
                </div>
              </li>
              <li>
                <span>03</span>
                <div>
                  <strong>Revoke anytime</strong>
                  <p>DynamoDB is checked before every single download.</p>
                </div>
              </li>
            </ol>
            <div className="guide-limits">
              <span className="eyebrow">Link limits</span>
              <ul>
                <li>
                  <strong>5</strong>
                  <span>active links per account</span>
                </li>
                <li>
                  <strong>50</strong>
                  <span>downloads per link</span>
                </li>
                <li>
                  <strong>7 days</strong>
                  <span>maximum expiry</span>
                </li>
              </ul>
            </div>

            <div className="guide-note">
              <span className="live-dot" />
              Links never expose your bucket.
            </div>
          </aside>
        </section>

        <section className="files-panel">
          <div className="panel-head">
            <div>
              <h2>Your files</h2>
              <p>Only you can see these files and manage their links.</p>
            </div>
            <button className="button secondary small" type="button" onClick={onRefresh} disabled={loading}>
              {loading ? 'Refreshing...' : 'Refresh'}
            </button>
          </div>

          {loading && files.length === 0 ? (
            <div className="empty-state">
              <div className="empty-visual" aria-hidden="true">
                <span />
                <span />
                <span />
              </div>
              <strong>Loading your files...</strong>
            </div>
          ) : files.length === 0 ? (
            <div className="empty-state">
              <div className="empty-visual" aria-hidden="true">
                <span />
                <span />
                <span />
              </div>
              <strong>No files yet.</strong>
              <p>Upload your first document to create a share link.</p>
            </div>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>File</th>
                    <th>Size</th>
                    <th>Uploaded</th>
                    <th>Status</th>
                    <th className="right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {files.map((file) => {
                    const extension = fileExtension(file.name).replace('.', '') || 'file';

                    return (
                      <tr key={file.fileId}>
                        <td>
                          <div className="file-name">
                            <span className={`file-icon ${extension}`}>
                              {extension}
                            </span>
                            <span title={file.name}>{file.name}</span>
                          </div>
                        </td>
                        <td>{formatBytes(file.size)}</td>
                        <td>{formatDate(file.createdAt)}</td>
                        <td>
                          <span className={`chip ${file.status.toLowerCase()}`}>
                            {file.status.toLowerCase()}
                          </span>
                        </td>
                        <td>
                          <div className="row-actions">
                            <button
                              className="button ghost small"
                              type="button"
                              onClick={() => downloadFile(file)}
                              disabled={downloadingId === file.fileId || file.status !== 'READY'}
                            >
                              {downloadingId === file.fileId ? '...' : 'Download'}
                            </button>
                            <button
                              className="button secondary small"
                              type="button"
                              onClick={() => setShareFile(file)}
                              disabled={file.status !== 'READY'}
                            >
                              Share
                            </button>
                            <button
                              className="button danger small"
                              type="button"
                              onClick={() => deleteFile(file)}
                              disabled={deletingId === file.fileId}
                            >
                              {deletingId === file.fileId ? '...' : 'Delete'}
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>

      <footer className="workspace-footer">
        <div className="brand small">
          <span className="brand-mark small">CD</span>
          <span className="brand-word">CloudDrop</span>
        </div>
        <span>Cognito - S3 - Lambda - DynamoDB - API Gateway</span>
        <span>Links validated server-side on every open.</span>
      </footer>

      {shareFile && (
        <ShareDialog
          file={shareFile}
          onClose={() => {
            setShareFile(null);
            onRefresh();
          }}
        />
      )}
    </div>
  );
}
