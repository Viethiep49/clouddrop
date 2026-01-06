import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import FileInfo from '../components/FileInfo';
import PasswordInput from '../components/PasswordInput';
import { useDownload } from '../hooks/useDownload';

export default function Download() {
  const { fileId, shortCode } = useParams<{ fileId?: string; shortCode?: string }>();
  const {
    status,
    fileInfo,
    error,
    needsPassword,
    accessToken,
    loadFileInfo,
    submitPassword,
    download,
  } = useDownload();
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [verifying, setVerifying] = useState(false);

  const actualFileId = fileId || shortCode;

  useEffect(() => {
    if (actualFileId) {
      loadFileInfo(actualFileId);
    }
  }, [actualFileId, loadFileInfo]);

  const handlePasswordSubmit = async (password: string) => {
    if (!actualFileId) return;
    setVerifying(true);
    setPasswordError(null);

    const success = await submitPassword(actualFileId, password);
    if (!success) {
      setPasswordError('Invalid password. Please try again.');
    }
    setVerifying(false);
  };

  const handleDownload = () => {
    if (actualFileId) {
      download(actualFileId);
    }
  };

  // Loading state
  if (status === 'loading') {
    return (
      <div className="max-w-xl mx-auto text-center py-12">
        <div className="animate-spin w-12 h-12 border-4 border-primary-600 border-t-transparent rounded-full mx-auto mb-4" />
        <p className="text-gray-600">Loading file information...</p>
      </div>
    );
  }

  // Error state
  if (status === 'error' && !fileInfo) {
    return (
      <div className="max-w-xl mx-auto">
        <div className="card p-8 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-red-100 flex items-center justify-center">
            <svg
              className="w-8 h-8 text-red-600"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
              />
            </svg>
          </div>
          <h2 className="text-xl font-semibold text-gray-900 mb-2">File Not Found</h2>
          <p className="text-gray-600 mb-6">
            {error || 'This file may have expired or been deleted.'}
          </p>
          <Link to="/" className="btn-primary inline-flex">
            Upload a New File
          </Link>
        </div>
      </div>
    );
  }

  // Password required state
  if (needsPassword && fileInfo) {
    return (
      <div className="max-w-xl mx-auto">
        <PasswordInput
          onSubmit={handlePasswordSubmit}
          error={passwordError}
          loading={verifying}
        />
      </div>
    );
  }

  // File info display
  if (fileInfo) {
    return (
      <div className="max-w-xl mx-auto">
        <FileInfo
          fileInfo={fileInfo}
          onDownload={handleDownload}
          downloading={status === 'downloading'}
          accessToken={accessToken}
        />

        {error && (
          <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-sm text-red-600">{error}</p>
          </div>
        )}
      </div>
    );
  }

  return null;
}
