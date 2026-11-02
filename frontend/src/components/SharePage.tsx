import { useEffect, useState } from 'react';
import { formatBytes, formatRemaining, fileExtension } from '../lib/format';
import {
  getShareDownload,
  getShareInfo,
  ShareError,
  type ShareInfo,
} from '../public-api';

interface Props {
  token: string;
}

interface ErrorCopy {
  title: string;
  detail: string;
}

const ERROR_COPY: Record<string, ErrorCopy> = {
  link_expired: {
    title: 'This link has expired',
    detail: 'Ask the owner for a new link if you still need the file.',
  },
  link_revoked: {
    title: 'This link was revoked',
    detail: 'The owner has turned off access to this file.',
  },
  file_unavailable: {
    title: 'This file is no longer available',
    detail: 'The owner may have deleted it.',
  },
  download_limit_reached: {
    title: 'This link has reached its download limit',
    detail: 'Ask the owner for a new link if you still need the file.',
  },
  link_not_found: {
    title: "This link isn't valid",
    detail: 'Check that you copied the whole link, or ask the owner for a new one.',
  },
  network_error: {
    title: 'CloudDrop is unreachable',
    detail: 'Check your connection and try again.',
  },
};

export function SharePage({ token }: Props) {
  const [info, setInfo] = useState<ShareInfo | null>(null);
  const [error, setError] = useState<ShareError | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [previewText, setPreviewText] = useState('');
  const [previewFailed, setPreviewFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;

    (async () => {
      try {
        const share = await getShareInfo(token);
        if (cancelled) return;
        setInfo(share);

        if (share.previewType === 'text' && share.previewUrl) {
          try {
            const response = await fetch(share.previewUrl);
            const text = await response.text();
            if (!cancelled) setPreviewText(text.slice(0, 20_000));
          } catch {
            if (!cancelled) setPreviewFailed(true);
          }
        }
      } catch (cause) {
        if (!cancelled) {
          setError(
            cause instanceof ShareError
              ? cause
              : new ShareError(0, 'unknown', 'Something went wrong.'),
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [token]);

  async function download() {
    setDownloading(true);

    try {
      const result = await getShareDownload(token);
      window.location.assign(result.downloadUrl);
    } catch (cause) {
      setError(
        cause instanceof ShareError
          ? cause
          : new ShareError(0, 'unknown', 'Something went wrong.'),
      );
      setInfo(null);
    } finally {
      setDownloading(false);
    }
  }

  if (loading) {
    return (
      <div className="share-page">
        <ShareHeader />
        <main className="share-main">
          <section className="share-card share-loading">
            <span className="spinner" aria-hidden="true" />
            <strong>Checking this link...</strong>
            <p>CloudDrop is verifying that the share is still active.</p>
          </section>
        </main>
        <ShareFooter />
      </div>
    );
  }

  if (error) {
    const copy = ERROR_COPY[error.code] ?? {
      title: 'This link could not be opened',
      detail: error.message,
    };

    return (
      <div className="share-page">
        <ShareHeader />
        <main className="share-main">
          <section className="share-card share-state">
            <span className="share-state-icon">
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <rect x="5" y="10" width="14" height="10" rx="3" stroke="currentColor" strokeWidth="1.6" />
                <path d="M8.5 10V7.8a3.5 3.5 0 1 1 7 0V10" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
                <path d="m9.5 14 5 4m0-4-5 4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
              </svg>
            </span>
            <span className="eyebrow">Link unavailable</span>
            <h1>{copy.title}</h1>
            <p>{copy.detail}</p>
            <a className="button secondary" href="/">
              Go to CloudDrop
            </a>
          </section>
        </main>
        <ShareFooter />
      </div>
    );
  }

  if (!info) return null;

  const extension = fileExtension(info.fileName).replace('.', '') || 'file';
  const remaining = formatRemaining(info.expiresAt);
  const expiryText =
    remaining === 'Expired' ? 'Expired' : `Expires in ${remaining.replace(' left', '')}`;

  return (
    <div className="share-page">
      <ShareHeader />

      <main className="share-main">
        <section className="share-card share-card-ready">
          <div className="share-file-head">
            <span className={`file-icon ${extension}`}>{extension}</span>
            <div>
              <span className="eyebrow">Shared via CloudDrop</span>
              <h1>{info.fileName}</h1>
              <p className="share-file-meta">
                {formatBytes(info.size)} - {expiryText}
              </p>
            </div>
          </div>

          <div className={`share-preview preview-${info.previewType}`}>
            {info.previewType === 'image' && info.previewUrl && (
              <img src={info.previewUrl} alt={`Preview of ${info.fileName}`} />
            )}

            {info.previewType === 'pdf' && info.previewUrl && (
              <iframe src={info.previewUrl} title={`Preview of ${info.fileName}`} />
            )}

            {info.previewType === 'text' && (
              previewFailed || !previewText ? (
                <div className="preview-empty">
                  <span className={`file-icon ${extension}`}>{extension}</span>
                  <p>Preview is not available. Download the file to read it.</p>
                </div>
              ) : (
                <pre>{previewText}</pre>
              )
            )}

            {info.previewType === 'none' && (
              <div className="preview-empty">
                <span className={`file-icon ${extension}`}>{extension}</span>
                <p>Preview is not available for this file type. Download it to open.</p>
              </div>
            )}
          </div>

          <div className="share-actions">
            <button
              className="button primary share-download-button"
              type="button"
              onClick={download}
              disabled={downloading}
            >
              <DownloadIcon />
              {downloading ? 'Preparing...' : 'Download file'}
            </button>
            <div className="share-security-note">
              <span className="live-dot" />
              <span>
                Link checked just now. The download URL expires in 60 seconds.
              </span>
            </div>
          </div>
        </section>
      </main>

      <ShareFooter />
    </div>
  );
}

function ShareHeader() {
  return (
    <header className="site-nav share-nav">
      <a className="brand" href="/" aria-label="CloudDrop home">
        <span className="brand-mark">CD</span>
        <span className="brand-word">CloudDrop</span>
      </a>
      <span className="nav-badge">
        <span className="live-dot" />
        Secure share link
      </span>
    </header>
  );
}

function ShareFooter() {
  return (
    <footer className="share-footer">
      <span>CloudDrop - private document sharing on AWS.</span>
      <span>If you were not expecting this file, ask the sender before downloading.</span>
    </footer>
  );
}

function DownloadIcon() {
  return (
    <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M10 3.5v9m0 0 3.2-3.2M10 12.5 6.8 9.3M4 15.5h12" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
