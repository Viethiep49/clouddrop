import { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';

interface UploadZoneProps {
  onFileSelect?: (file: File) => void;
  onFilesSelect?: (files: File[]) => void;
  disabled?: boolean;
  maxSize?: number;
  multiple?: boolean;
  maxFiles?: number;
}

const MAX_SIZE = 100 * 1024 * 1024; // 100MB
const MAX_FILES = 10;

export default function UploadZone({
  onFileSelect,
  onFilesSelect,
  disabled = false,
  maxSize = MAX_SIZE,
  multiple = false,
  maxFiles = MAX_FILES,
}: UploadZoneProps) {
  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      if (acceptedFiles.length > 0) {
        if (multiple && onFilesSelect) {
          onFilesSelect(acceptedFiles);
        } else if (onFileSelect) {
          onFileSelect(acceptedFiles[0]);
        }
      }
    },
    [onFileSelect, onFilesSelect, multiple]
  );

  const { getRootProps, getInputProps, isDragActive, fileRejections } = useDropzone({
    onDrop,
    disabled,
    maxSize,
    multiple,
    maxFiles: multiple ? maxFiles : 1,
  });

  const sizeError = fileRejections.length > 0 && fileRejections.some(r => r.errors.some(e => e.code === 'file-too-large'));
  const tooManyFilesError = fileRejections.length > 0 && fileRejections.some(r => r.errors.some(e => e.code === 'too-many-files'));

  return (
    <div
      {...getRootProps()}
      className={`
        relative border-2 border-dashed rounded-xl p-12 text-center cursor-pointer
        transition-colors duration-200
        ${isDragActive ? 'border-primary-500 bg-primary-50' : 'border-gray-300 hover:border-gray-400'}
        ${disabled ? 'opacity-50 cursor-not-allowed' : ''}
      `}
    >
      <input {...getInputProps()} />

      <div className="flex flex-col items-center gap-4">
        <div
          className={`
            w-16 h-16 rounded-full flex items-center justify-center
            ${isDragActive ? 'bg-primary-100' : 'bg-gray-100'}
          `}
        >
          <svg
            className={`w-8 h-8 ${isDragActive ? 'text-primary-600' : 'text-gray-400'}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
            />
          </svg>
        </div>

        {isDragActive ? (
          <p className="text-lg font-medium text-primary-600">
            Drop {multiple ? 'files' : 'file'} here
          </p>
        ) : (
          <>
            <div>
              <p className="text-lg font-medium text-gray-700">
                Drag and drop {multiple ? 'files' : 'a file'} here
              </p>
              <p className="text-sm text-gray-500 mt-1">or click to select</p>
            </div>
            <p className="text-xs text-gray-400">
              Maximum file size: {Math.round(maxSize / 1024 / 1024)}MB
              {multiple && ` · Up to ${maxFiles} files`}
            </p>
          </>
        )}

        {sizeError && (
          <p className="text-sm text-red-500">
            File is too large. Maximum size is {Math.round(maxSize / 1024 / 1024)}MB.
          </p>
        )}

        {tooManyFilesError && (
          <p className="text-sm text-red-500">
            Too many files. Maximum is {maxFiles} files.
          </p>
        )}
      </div>
    </div>
  );
}
