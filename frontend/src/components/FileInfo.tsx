import { useState, useEffect } from 'react';
import type { FileInfo as FileInfoType } from '../types';
import { getPreviewUrl } from '../services/api';

interface FileInfoProps {
  fileInfo: FileInfoType;
  onDownload: () => void;
  downloading?: boolean;
  accessToken?: string | null;
}

function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function getFileIcon(mimeType: string): JSX.Element {
  if (mimeType.startsWith('image/')) {
    return (
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
      />
    );
  }
  if (mimeType.startsWith('video/')) {
    return (
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"
      />
    );
  }
  if (mimeType.startsWith('audio/')) {
    return (
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3"
      />
    );
  }
  return (
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
    />
  );
}

export default function FileInfo({ fileInfo, onDownload, downloading = false, accessToken }: FileInfoProps) {
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [showPreview, setShowPreview] = useState(false);

  const isImage = fileInfo.mime_type.startsWith('image/');
  const isVideo = fileInfo.mime_type.startsWith('video/');
  const isAudio = fileInfo.mime_type.startsWith('audio/');
  const isPdf = fileInfo.mime_type === 'application/pdf';

  useEffect(() => {
    // Auto-load preview for images (they're small and quick)
    if (isImage && fileInfo.is_previewable && !fileInfo.is_password_protected) {
      loadPreview();
    }
  }, [fileInfo.file_id, isImage]);

  const loadPreview = async () => {
    if (previewUrl || previewLoading) return;

    setPreviewLoading(true);
    try {
      const response = await getPreviewUrl(fileInfo.file_id, { accessToken: accessToken || undefined });
      setPreviewUrl(response.data.preview_url);
      setShowPreview(true);
    } catch (err) {
      console.error('Failed to load preview:', err);
    } finally {
      setPreviewLoading(false);
    }
  };

  const togglePreview = () => {
    if (!previewUrl && !previewLoading) {
      loadPreview();
    } else {
      setShowPreview(!showPreview);
    }
  };

  return (
    <div className="card p-6">
      {/* File header */}
      <div className="flex items-start gap-4 mb-6">
        <div className="w-14 h-14 rounded-lg bg-primary-100 flex items-center justify-center flex-shrink-0">
          <svg className="w-7 h-7 text-primary-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            {getFileIcon(fileInfo.mime_type)}
          </svg>
        </div>
        <div className="flex-1 min-w-0">
          <h2 className="text-lg font-semibold text-gray-900 truncate">{fileInfo.filename}</h2>
          <p className="text-sm text-gray-500">{formatFileSize(fileInfo.size_bytes)}</p>
        </div>
      </div>

      {/* Preview Section */}
      {fileInfo.is_previewable && (
        <div className="mb-6">
          {/* Preview toggle button */}
          {!showPreview && (
            <button
              onClick={togglePreview}
              disabled={previewLoading}
              className="btn btn-secondary w-full mb-4"
            >
              {previewLoading ? (
                <>
                  <svg className="animate-spin -ml-1 mr-2 h-4 w-4" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  Loading Preview...
                </>
              ) : (
                <>
                  <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                  </svg>
                  Preview File
                </>
              )}
            </button>
          )}

          {/* Preview content */}
          {showPreview && previewUrl && (
            <div className="relative rounded-lg overflow-hidden bg-gray-100 mb-4">
              <button
                onClick={() => setShowPreview(false)}
                className="absolute top-2 right-2 z-10 p-1 bg-black/50 hover:bg-black/70 rounded-full text-white"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>

              {isImage && (
                <img
                  src={previewUrl}
                  alt={fileInfo.filename}
                  className="w-full h-auto max-h-96 object-contain"
                />
              )}

              {isVideo && (
                <video
                  src={previewUrl}
                  controls
                  className="w-full max-h-96"
                >
                  Your browser does not support the video tag.
                </video>
              )}

              {isAudio && (
                <div className="p-4">
                  <audio src={previewUrl} controls className="w-full">
                    Your browser does not support the audio tag.
                  </audio>
                </div>
              )}

              {isPdf && (
                <iframe
                  src={previewUrl}
                  className="w-full h-96"
                  title={fileInfo.filename}
                />
              )}
            </div>
          )}
        </div>
      )}

      {/* File details */}
      <div className="space-y-3 mb-6">
        <div className="flex justify-between text-sm">
          <span className="text-gray-500">Type</span>
          <span className="text-gray-900">{fileInfo.mime_type}</span>
        </div>
        <div className="flex justify-between text-sm">
          <span className="text-gray-500">Uploaded</span>
          <span className="text-gray-900">{formatDate(fileInfo.upload_date)}</span>
        </div>
        <div className="flex justify-between text-sm">
          <span className="text-gray-500">Expires</span>
          <span className="text-gray-900">{formatDate(fileInfo.expires_at)}</span>
        </div>
        <div className="flex justify-between text-sm">
          <span className="text-gray-500">Downloads</span>
          <span className="text-gray-900">{fileInfo.download_count}</span>
        </div>
      </div>

      {/* Download button */}
      <button onClick={onDownload} disabled={downloading} className="btn-primary w-full">
        {downloading ? (
          <>
            <svg className="animate-spin -ml-1 mr-2 h-4 w-4" fill="none" viewBox="0 0 24 24">
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="4"
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
              />
            </svg>
            Preparing Download...
          </>
        ) : (
          <>
            <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
              />
            </svg>
            Download File
          </>
        )}
      </button>
    </div>
  );
}
