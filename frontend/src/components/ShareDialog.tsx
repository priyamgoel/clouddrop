import { useEffect, useState } from 'react';
import { api } from '../api';
import { formatDate, formatRemaining } from '../lib/format';
import type { FileItem, ShareItem } from '../types';

interface Props {
  file: FileItem;
  onClose: () => void;
}

const EXPIRY_OPTIONS = [
  { value: 300, label: '5 minutes' },
  { value: 3600, label: '1 hour' },
  { value: 86_400, label: '24 hours' },
  { value: 604_800, label: '7 days' },
];

export function ShareDialog({ file, onClose }: Props) {
  const [shares, setShares] = useState<ShareItem[]>([]);
  const [expiresIn, setExpiresIn] = useState(3600);
  const [latestLink, setLatestLink] = useState('');
  const [latestShareId, setLatestShareId] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const [copiedShareId, setCopiedShareId] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    void loadShares();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [file.fileId]);

  async function loadShares() {
    setLoading(true);
    try {
      const result = await api.listShares(file.fileId);
      setShares(result.shares);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not load share links.');
    } finally {
      setLoading(false);
    }
  }

  async function createLink() {
    setBusy(true);
    setError('');
    setCopied(false);

    try {
      const result = await api.createShare(file.fileId, expiresIn);
      setLatestLink(result.url);
      setLatestShareId(result.shareId);
      await loadShares();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not create the link.');
    } finally {
      setBusy(false);
    }
  }

  async function revoke(shareId: string) {
    setBusy(true);
    setError('');

    try {
      await api.revokeShare(shareId);
      if (shareId === latestShareId) {
        setLatestLink('');
        setLatestShareId('');
      }
      await loadShares();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not revoke the link.');
    } finally {
      setBusy(false);
    }
  }

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(latestLink);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setError('Could not copy automatically. Select the link and copy it manually.');
    }
  }

  async function copyExisting(share: ShareItem) {
    if (!share.url) return;

    try {
      await navigator.clipboard.writeText(share.url);
      setCopiedShareId(share.shareId);
      window.setTimeout(
        () => setCopiedShareId((current) => (current === share.shareId ? '' : current)),
        2000,
      );
    } catch {
      setError('Could not copy automatically. Open the link in a new tab instead.');
    }
  }

  const activeCount = shares.filter((share) => share.status === 'active').length;

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="share-title"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="modal-header">
          <div>
            <span className="eyebrow">Share link</span>
            <h2 id="share-title">{file.name}</h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Close">
            x
          </button>
        </div>

        <div className="share-builder">
          <label className="field compact">
            <span>Link expires after</span>
            <select
              value={expiresIn}
              onChange={(event) => setExpiresIn(Number(event.target.value))}
            >
              {EXPIRY_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>

          <button
            className="button primary"
            type="button"
            onClick={createLink}
            disabled={busy}
          >
            {busy ? 'Working...' : 'Create link'}
          </button>
        </div>

        <p className="fine-print">
          Up to 5 active links per account. Each link allows 50 downloads.
        </p>

        {latestLink && (
          <div className="link-output">
            <input readOnly value={latestLink} onFocus={(event) => event.target.select()} />
            <button className="button secondary" type="button" onClick={copyLink}>
              {copied ? 'Copied' : 'Copy'}
            </button>
          </div>
        )}

        {latestLink && (
          <p className="fine-print">
            Open this in an incognito window to confirm anonymous access. It stops working
            after expiry, after 50 downloads, or when revoked.
          </p>
        )}

        {error && <div className="alert error">{error}</div>}

        <div className="share-list-header">
          <h3>Existing links</h3>
          <div className="share-list-tools">
            <span className="share-meta">{activeCount} active of 5</span>
            <button className="link-button" type="button" onClick={loadShares} disabled={loading}>
              Refresh
            </button>
          </div>
        </div>

        {loading ? (
          <div className="muted">Loading links...</div>
        ) : shares.length === 0 ? (
          <div className="empty-inline">No links yet. Create one above.</div>
        ) : (
          <ul className="share-list">
            {shares.map((share) => (
              <li key={share.shareId}>
                <div>
                  <span className={`chip ${share.status}`}>{share.status}</span>
                  <span className="share-meta">
                    {formatDate(share.createdAt)} -{' '}
                    {share.status === 'active'
                      ? formatRemaining(share.expiresAt)
                      : formatDate(share.expiresAt)}
                  </span>
                  <span className="share-meta">
                    {share.downloadCount} / {share.maxDownloads} downloads
                  </span>
                </div>
                <div className="share-row-actions">
                  {share.status === 'active' && share.url && (
                    <button
                      className="button secondary small"
                      type="button"
                      onClick={() => copyExisting(share)}
                      title={share.url}
                    >
                      {copiedShareId === share.shareId ? 'Copied' : 'Copy link'}
                    </button>
                  )}
                  {share.status === 'active' && (
                    <button
                      className="button danger small"
                      type="button"
                      onClick={() => revoke(share.shareId)}
                      disabled={busy}
                    >
                      Revoke
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
