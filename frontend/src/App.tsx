import { useCallback, useEffect, useState } from 'react';
import { api, uploadToS3 } from './api';
import { getSessionEmail, signOutUser } from './auth';
import { AuthScreen } from './components/AuthScreen';
import { Dashboard } from './components/Dashboard';
import type { FileItem } from './types';

export default function App() {
  const [booting, setBooting] = useState(true);
  const [email, setEmail] = useState<string | null>(null);
  const [files, setFiles] = useState<FileItem[]>([]);
  const [usedBytes, setUsedBytes] = useState(0);
  const [activeLinks, setActiveLinks] = useState(0);
  const [maxActiveLinks, setMaxActiveLinks] = useState(5);
  const [loadingFiles, setLoadingFiles] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');

  const loadFiles = useCallback(async () => {
    setLoadingFiles(true);
    setError('');

    try {
      const result = await api.listFiles();
      setFiles(result.files);
      setUsedBytes(result.usage.usedBytes);
      setActiveLinks(result.usage.activeLinks);
      setMaxActiveLinks(result.usage.maxActiveLinks);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not load your files.');
    } finally {
      setLoadingFiles(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;

    (async () => {
      const sessionEmail = await getSessionEmail();

      if (cancelled) return;

      if (sessionEmail) {
        setEmail(sessionEmail);
        await loadFiles();
      }

      if (!cancelled) setBooting(false);
    })();

    return () => {
      cancelled = true;
    };
  }, [loadFiles]);

  async function handleUpload(file: File) {
    setUploading(true);
    setProgress(0);
    setError('');

    try {
      const created = await api.createUpload(file);
      await uploadToS3(file, created.upload, setProgress);
      await api.completeUpload(created.fileId);
      await loadFiles();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Upload failed. Please try again.');
    } finally {
      setUploading(false);
      setProgress(0);
    }
  }

  async function handleSignOut() {
    await signOutUser();
    setEmail(null);
    setFiles([]);
    setUsedBytes(0);
    setActiveLinks(0);
    setMaxActiveLinks(5);
  }

  if (booting) {
    return (
      <div className="boot-screen">
        <div className="brand-mark">CD</div>
        <p>Loading CloudDrop...</p>
      </div>
    );
  }

  if (!email) {
    return (
      <AuthScreen
        onSignedIn={(signedInEmail) => {
          setEmail(signedInEmail);
          void loadFiles();
        }}
      />
    );
  }

  return (
    <Dashboard
      email={email}
      files={files}
      usedBytes={usedBytes}
      activeLinks={activeLinks}
      maxActiveLinks={maxActiveLinks}
      loading={loadingFiles}
      uploading={uploading}
      progress={progress}
      error={error}
      onClearError={() => setError('')}
      onRefresh={() => void loadFiles()}
      onSignOut={() => void handleSignOut()}
      onUpload={(file) => void handleUpload(file)}
    />
  );
}
