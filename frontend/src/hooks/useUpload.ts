import { useState, useCallback } from 'react';
import { completeUpload, initUpload, uploadToS3 } from '../services/api';
import type { UploadState, UploadCompleteData } from '../types';

const initialState: UploadState = {
  status: 'idle',
  progress: 0,
  file: null,
  error: null,
  result: null,
};

export function useUpload() {
  const [state, setState] = useState<UploadState>(initialState);

  const upload = useCallback(async (file: File, options?: { password?: string; expiresInDays?: number }) => {
    setState({
      status: 'preparing',
      progress: 0,
      file,
      error: null,
      result: null,
    });

    try {
      // Step 1: Initialize upload
      const initResponse = await initUpload({
        filename: file.name,
        size_bytes: file.size,
        mime_type: file.type || 'application/octet-stream',
        expires_in_days: options?.expiresInDays,
        password: options?.password,
      });

      setState((prev) => ({ ...prev, status: 'uploading' }));

      // Step 2: Upload to S3
      await uploadToS3(
        initResponse.data.upload_url,
        initResponse.data.upload_fields,
        file,
        (progress) => {
          setState((prev) => ({ ...prev, progress }));
        }
      );

      setState((prev) => ({ ...prev, status: 'completing', progress: 100 }));

      // Step 3: Complete upload
      const completeResponse = await completeUpload({
        file_id: initResponse.data.file_id,
      });

      setState({
        status: 'success',
        progress: 100,
        file,
        error: null,
        result: completeResponse.data,
      });

      return completeResponse.data;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Upload failed';
      setState((prev) => ({
        ...prev,
        status: 'error',
        error: message,
      }));
      throw error;
    }
  }, []);

  const reset = useCallback(() => {
    setState(initialState);
  }, []);

  return {
    ...state,
    upload,
    reset,
  };
}

export type UseUploadReturn = ReturnType<typeof useUpload>;
