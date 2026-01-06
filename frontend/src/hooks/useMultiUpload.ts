import { useState, useCallback } from 'react';
import { completeUpload, initUpload, uploadToS3 } from '../services/api';
import type { FileUploadItem, MultiUploadState, UploadCompleteData } from '../types';

const generateId = () => Math.random().toString(36).substring(2, 9);

const initialState: MultiUploadState = {
  files: [],
  isUploading: false,
  completedCount: 0,
  totalCount: 0,
};

export function useMultiUpload() {
  const [state, setState] = useState<MultiUploadState>(initialState);

  const addFiles = useCallback((newFiles: File[]) => {
    const fileItems: FileUploadItem[] = newFiles.map((file) => ({
      id: generateId(),
      file,
      status: 'idle',
      progress: 0,
      error: null,
      result: null,
    }));

    setState((prev) => ({
      ...prev,
      files: [...prev.files, ...fileItems],
      totalCount: prev.totalCount + newFiles.length,
    }));

    return fileItems.map((f) => f.id);
  }, []);

  const removeFile = useCallback((fileId: string) => {
    setState((prev) => ({
      ...prev,
      files: prev.files.filter((f) => f.id !== fileId),
      totalCount: Math.max(0, prev.totalCount - 1),
    }));
  }, []);

  const updateFileState = useCallback((fileId: string, updates: Partial<FileUploadItem>) => {
    setState((prev) => ({
      ...prev,
      files: prev.files.map((f) => (f.id === fileId ? { ...f, ...updates } : f)),
    }));
  }, []);

  const uploadSingleFile = async (
    item: FileUploadItem,
    options?: { password?: string; expiresInDays?: number }
  ): Promise<UploadCompleteData | null> => {
    try {
      // Step 1: Initialize upload
      updateFileState(item.id, { status: 'preparing' });

      const initResponse = await initUpload({
        filename: item.file.name,
        size_bytes: item.file.size,
        mime_type: item.file.type || 'application/octet-stream',
        expires_in_days: options?.expiresInDays,
        password: options?.password,
      });

      // Step 2: Upload to S3
      updateFileState(item.id, { status: 'uploading' });

      await uploadToS3(
        initResponse.data.upload_url,
        initResponse.data.upload_fields,
        item.file,
        (progress) => {
          updateFileState(item.id, { progress });
        }
      );

      // Step 3: Complete upload
      updateFileState(item.id, { status: 'completing', progress: 100 });

      const completeResponse = await completeUpload({
        file_id: initResponse.data.file_id,
      });

      updateFileState(item.id, {
        status: 'success',
        progress: 100,
        result: completeResponse.data,
      });

      setState((prev) => ({
        ...prev,
        completedCount: prev.completedCount + 1,
      }));

      return completeResponse.data;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Upload failed';
      updateFileState(item.id, {
        status: 'error',
        error: message,
      });
      return null;
    }
  };

  const uploadAll = useCallback(
    async (options?: { password?: string; expiresInDays?: number }) => {
      const pendingFiles = state.files.filter((f) => f.status === 'idle');
      if (pendingFiles.length === 0) return [];

      setState((prev) => ({ ...prev, isUploading: true }));

      // Upload files in parallel (max 3 concurrent)
      const results: (UploadCompleteData | null)[] = [];
      const concurrency = 3;

      for (let i = 0; i < pendingFiles.length; i += concurrency) {
        const batch = pendingFiles.slice(i, i + concurrency);
        const batchResults = await Promise.all(
          batch.map((item) => uploadSingleFile(item, options))
        );
        results.push(...batchResults);
      }

      setState((prev) => ({ ...prev, isUploading: false }));
      return results.filter((r): r is UploadCompleteData => r !== null);
    },
    [state.files]
  );

  const reset = useCallback(() => {
    setState(initialState);
  }, []);

  const clearCompleted = useCallback(() => {
    setState((prev) => ({
      ...prev,
      files: prev.files.filter((f) => f.status !== 'success'),
      completedCount: 0,
    }));
  }, []);

  const retryFailed = useCallback(async (options?: { password?: string; expiresInDays?: number }) => {
    const failedFiles = state.files.filter((f) => f.status === 'error');

    // Reset failed files to idle
    failedFiles.forEach((f) => {
      updateFileState(f.id, { status: 'idle', progress: 0, error: null });
    });

    // Trigger upload
    return uploadAll(options);
  }, [state.files, updateFileState, uploadAll]);

  return {
    ...state,
    addFiles,
    removeFile,
    uploadAll,
    reset,
    clearCompleted,
    retryFailed,
  };
}

export type UseMultiUploadReturn = ReturnType<typeof useMultiUpload>;
