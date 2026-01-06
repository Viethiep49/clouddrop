import { useState } from 'react';
import UploadZone from '../components/UploadZone';
import ProgressBar from '../components/ProgressBar';
import ShareLink from '../components/ShareLink';
import MultiUploadProgress from '../components/MultiUploadProgress';
import { useUpload } from '../hooks/useUpload';
import { useMultiUpload } from '../hooks/useMultiUpload';

export default function Home() {
  // Single file upload
  const { status, progress, file, error, result, upload, reset } = useUpload();
  // Multi file upload
  const multiUpload = useMultiUpload();

  const [password, setPassword] = useState('');
  const [expiryDays, setExpiryDays] = useState(7);
  const [showOptions, setShowOptions] = useState(false);
  const [multiMode, setMultiMode] = useState(false);

  const handleFileSelect = async (selectedFile: File) => {
    await upload(selectedFile, {
      password: password || undefined,
      expiresInDays: expiryDays,
    });
  };

  const handleFilesSelect = (files: File[]) => {
    multiUpload.addFiles(files);
  };

  const handleMultiUpload = async () => {
    await multiUpload.uploadAll({
      password: password || undefined,
      expiresInDays: expiryDays,
    });
  };

  const handleReset = () => {
    reset();
    multiUpload.reset();
    setPassword('');
    setShowOptions(false);
  };

  // Show success state for single upload
  if (!multiMode && status === 'success' && result) {
    return (
      <div className="max-w-xl mx-auto">
        <ShareLink data={result} onReset={handleReset} />
      </div>
    );
  }

  // Show upload progress for single upload
  if (!multiMode && status !== 'idle' && status !== 'error') {
    return (
      <div className="max-w-xl mx-auto">
        <ProgressBar progress={progress} status={status} filename={file?.name} />
      </div>
    );
  }

  const pendingFiles = multiUpload.files.filter((f) => f.status === 'idle');
  const hasFailedFiles = multiUpload.files.some((f) => f.status === 'error');
  const allCompleted = multiUpload.files.length > 0 && multiUpload.files.every((f) => f.status === 'success');

  return (
    <div className="max-w-xl mx-auto">
      {/* Hero section */}
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Share Files Instantly</h1>
        <p className="text-gray-600">
          Upload {multiMode ? 'files' : 'a file'} and get shareable links. No account required.
        </p>
      </div>

      {/* Mode toggle */}
      <div className="flex justify-center mb-6">
        <div className="inline-flex rounded-lg border border-gray-200 p-1 bg-gray-50">
          <button
            onClick={() => { setMultiMode(false); multiUpload.reset(); }}
            className={`px-4 py-2 text-sm font-medium rounded-md transition-colors ${
              !multiMode ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            Single File
          </button>
          <button
            onClick={() => { setMultiMode(true); reset(); }}
            className={`px-4 py-2 text-sm font-medium rounded-md transition-colors ${
              multiMode ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            Multiple Files
          </button>
        </div>
      </div>

      {/* Upload zone */}
      <div className="mb-6">
        {multiMode ? (
          <UploadZone
            onFilesSelect={handleFilesSelect}
            disabled={multiUpload.isUploading}
            multiple={true}
            maxFiles={10}
          />
        ) : (
          <UploadZone onFileSelect={handleFileSelect} disabled={status !== 'idle'} />
        )}
      </div>

      {/* Multi-file upload list */}
      {multiMode && multiUpload.files.length > 0 && (
        <div className="mb-6">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-medium text-gray-700">
              {multiUpload.files.length} file{multiUpload.files.length !== 1 ? 's' : ''} selected
              {multiUpload.completedCount > 0 && ` · ${multiUpload.completedCount} completed`}
            </h3>
            {allCompleted && (
              <button onClick={handleReset} className="text-sm text-primary-600 hover:text-primary-700">
                Upload More
              </button>
            )}
          </div>

          <MultiUploadProgress files={multiUpload.files} onRemove={multiUpload.removeFile} />

          {/* Upload button */}
          {pendingFiles.length > 0 && !multiUpload.isUploading && (
            <button onClick={handleMultiUpload} className="btn-primary w-full mt-4">
              Upload {pendingFiles.length} file{pendingFiles.length !== 1 ? 's' : ''}
            </button>
          )}

          {/* Retry failed */}
          {hasFailedFiles && !multiUpload.isUploading && (
            <button
              onClick={() => multiUpload.retryFailed({ password: password || undefined, expiresInDays: expiryDays })}
              className="btn btn-secondary w-full mt-2"
            >
              Retry Failed Uploads
            </button>
          )}

          {/* Clear completed */}
          {multiUpload.completedCount > 0 && (
            <button onClick={multiUpload.clearCompleted} className="btn btn-secondary w-full mt-2">
              Clear Completed
            </button>
          )}
        </div>
      )}

      {/* Error display */}
      {!multiMode && error && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
          <div className="flex gap-3">
            <svg
              className="w-5 h-5 text-red-600 flex-shrink-0"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
            <div>
              <p className="text-sm font-medium text-red-800">Upload failed</p>
              <p className="text-sm text-red-600 mt-1">{error}</p>
            </div>
          </div>
        </div>
      )}

      {/* Options toggle */}
      <button
        onClick={() => setShowOptions(!showOptions)}
        className="w-full flex items-center justify-center gap-2 text-sm text-gray-600 hover:text-gray-900 transition-colors"
      >
        <svg
          className={`w-4 h-4 transition-transform ${showOptions ? 'rotate-180' : ''}`}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
        {showOptions ? 'Hide options' : 'Show options'}
      </button>

      {/* Options panel */}
      {showOptions && (
        <div className="mt-4 p-4 bg-gray-50 rounded-lg space-y-4">
          {/* Expiry selector */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Expires in
            </label>
            <select
              value={expiryDays}
              onChange={(e) => setExpiryDays(Number(e.target.value))}
              className="input"
            >
              <option value={1}>1 day</option>
              <option value={3}>3 days</option>
              <option value={7}>7 days</option>
              <option value={14}>14 days</option>
              <option value={30}>30 days</option>
            </select>
          </div>

          {/* Password protection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Password protection (optional)
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="input"
              placeholder="Leave empty for no password"
            />
            <p className="mt-1 text-xs text-gray-500">
              Anyone with the link will need this password to download
            </p>
          </div>
        </div>
      )}

      {/* Features section */}
      <div className="mt-12 grid grid-cols-3 gap-6">
        <div className="text-center">
          <div className="w-10 h-10 mx-auto mb-3 rounded-full bg-primary-100 flex items-center justify-center">
            <svg className="w-5 h-5 text-primary-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
          <h3 className="text-sm font-medium text-gray-900">Fast</h3>
          <p className="text-xs text-gray-500 mt-1">Direct upload to cloud</p>
        </div>
        <div className="text-center">
          <div className="w-10 h-10 mx-auto mb-3 rounded-full bg-primary-100 flex items-center justify-center">
            <svg className="w-5 h-5 text-primary-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
            </svg>
          </div>
          <h3 className="text-sm font-medium text-gray-900">Secure</h3>
          <p className="text-xs text-gray-500 mt-1">Password protection</p>
        </div>
        <div className="text-center">
          <div className="w-10 h-10 mx-auto mb-3 rounded-full bg-primary-100 flex items-center justify-center">
            <svg className="w-5 h-5 text-primary-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <h3 className="text-sm font-medium text-gray-900">Auto-expire</h3>
          <p className="text-xs text-gray-500 mt-1">Files auto-delete</p>
        </div>
      </div>
    </div>
  );
}
