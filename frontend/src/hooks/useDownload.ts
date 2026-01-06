import { useState, useCallback } from 'react';
import { getFileInfo, getDownloadUrl, verifyPassword } from '../services/api';
import type { DownloadState, FileInfo } from '../types';

const initialState: DownloadState = {
  status: 'idle',
  fileInfo: null,
  error: null,
  needsPassword: false,
  accessToken: null,
};

export function useDownload() {
  const [state, setState] = useState<DownloadState>(initialState);

  const loadFileInfo = useCallback(async (fileId: string) => {
    setState({
      status: 'loading',
      fileInfo: null,
      error: null,
      needsPassword: false,
      accessToken: null,
    });

    try {
      const response = await getFileInfo(fileId);
      setState({
        status: 'ready',
        fileInfo: response.data,
        error: null,
        needsPassword: response.data.is_password_protected,
        accessToken: null,
      });
      return response.data;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to load file info';
      setState((prev) => ({
        ...prev,
        status: 'error',
        error: message,
      }));
      throw error;
    }
  }, []);

  const submitPassword = useCallback(async (fileId: string, password: string) => {
    try {
      const response = await verifyPassword(fileId, { password });
      if (response.data.valid && response.data.token) {
        setState((prev) => ({
          ...prev,
          needsPassword: false,
          accessToken: response.data.token || null,
        }));
        return true;
      }
      setState((prev) => ({
        ...prev,
        error: 'Invalid password',
      }));
      return false;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Password verification failed';
      setState((prev) => ({
        ...prev,
        error: message,
      }));
      return false;
    }
  }, []);

  const download = useCallback(async (fileId: string) => {
    setState((prev) => ({ ...prev, status: 'downloading' }));

    try {
      const response = await getDownloadUrl(fileId, {
        accessToken: state.accessToken || undefined,
      });

      // Trigger download
      const link = document.createElement('a');
      link.href = response.data.download_url;
      link.download = response.data.filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      setState((prev) => ({ ...prev, status: 'ready' }));
      return response.data;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Download failed';
      setState((prev) => ({
        ...prev,
        status: 'error',
        error: message,
      }));
      throw error;
    }
  }, [state.accessToken]);

  const reset = useCallback(() => {
    setState(initialState);
  }, []);

  return {
    ...state,
    loadFileInfo,
    submitPassword,
    download,
    reset,
  };
}

export type UseDownloadReturn = ReturnType<typeof useDownload>;
