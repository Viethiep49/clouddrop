interface ProgressBarProps {
  progress: number;
  status: string;
  filename?: string;
}

export default function ProgressBar({ progress, status, filename }: ProgressBarProps) {
  const getStatusText = () => {
    switch (status) {
      case 'preparing':
        return 'Preparing upload...';
      case 'uploading':
        return `Uploading... ${progress}%`;
      case 'completing':
        return 'Finalizing...';
      case 'success':
        return 'Upload complete!';
      case 'error':
        return 'Upload failed';
      default:
        return '';
    }
  };

  return (
    <div className="card p-6">
      {filename && (
        <div className="flex items-center gap-3 mb-4">
          <svg
            className="w-8 h-8 text-gray-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
            />
          </svg>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-900 truncate">{filename}</p>
            <p className="text-sm text-gray-500">{getStatusText()}</p>
          </div>
        </div>
      )}

      <div className="relative">
        <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
          <div
            className={`h-full transition-all duration-300 ${
              status === 'error' ? 'bg-red-500' : 'bg-primary-600'
            }`}
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {status === 'uploading' && (
        <p className="text-xs text-gray-500 mt-2 text-right">{progress}%</p>
      )}
    </div>
  );
}
