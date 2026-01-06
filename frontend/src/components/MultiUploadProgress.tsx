import type { FileUploadItem } from '../types';

interface MultiUploadProgressProps {
  files: FileUploadItem[];
  onRemove: (fileId: string) => void;
}

function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function getStatusColor(status: string): string {
  switch (status) {
    case 'success':
      return 'bg-green-500';
    case 'error':
      return 'bg-red-500';
    case 'uploading':
    case 'preparing':
    case 'completing':
      return 'bg-primary-500';
    default:
      return 'bg-gray-300';
  }
}

function getStatusText(status: string): string {
  switch (status) {
    case 'idle':
      return 'Pending';
    case 'preparing':
      return 'Preparing...';
    case 'uploading':
      return 'Uploading...';
    case 'completing':
      return 'Completing...';
    case 'success':
      return 'Completed';
    case 'error':
      return 'Failed';
    default:
      return status;
  }
}

export default function MultiUploadProgress({ files, onRemove }: MultiUploadProgressProps) {
  if (files.length === 0) return null;

  return (
    <div className="space-y-3">
      {files.map((item) => (
        <div
          key={item.id}
          className={`p-4 rounded-lg border ${
            item.status === 'error' ? 'border-red-200 bg-red-50' : 'border-gray-200 bg-white'
          }`}
        >
          <div className="flex items-center justify-between mb-2">
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-900 truncate">{item.file.name}</p>
              <p className="text-xs text-gray-500">{formatFileSize(item.file.size)}</p>
            </div>

            <div className="flex items-center gap-3">
              <span
                className={`text-xs px-2 py-1 rounded-full ${
                  item.status === 'success'
                    ? 'bg-green-100 text-green-700'
                    : item.status === 'error'
                    ? 'bg-red-100 text-red-700'
                    : 'bg-gray-100 text-gray-600'
                }`}
              >
                {getStatusText(item.status)}
              </span>

              {(item.status === 'idle' || item.status === 'error') && (
                <button
                  onClick={() => onRemove(item.id)}
                  className="p-1 text-gray-400 hover:text-gray-600"
                  title="Remove"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M6 18L18 6M6 6l12 12"
                    />
                  </svg>
                </button>
              )}

              {item.status === 'success' && (
                <svg className="w-5 h-5 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M5 13l4 4L19 7"
                  />
                </svg>
              )}
            </div>
          </div>

          {/* Progress bar */}
          {(item.status === 'uploading' || item.status === 'preparing' || item.status === 'completing') && (
            <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
              <div
                className={`h-full transition-all duration-300 ${getStatusColor(item.status)}`}
                style={{ width: `${item.progress}%` }}
              />
            </div>
          )}

          {/* Error message */}
          {item.status === 'error' && item.error && (
            <p className="text-xs text-red-600 mt-1">{item.error}</p>
          )}

          {/* Success share URL */}
          {item.status === 'success' && item.result && (
            <div className="mt-2 flex items-center gap-2">
              <input
                type="text"
                value={item.result.share_url}
                readOnly
                className="flex-1 text-xs px-2 py-1 bg-gray-50 border border-gray-200 rounded"
              />
              <button
                onClick={() => navigator.clipboard.writeText(item.result!.share_url)}
                className="text-xs text-primary-600 hover:text-primary-700"
              >
                Copy
              </button>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
