import axios, { AxiosError } from 'axios';
import type {
  DownloadResponse,
  ErrorResponse,
  FileInfoResponse,
  PreviewResponse,
  StatsResponse,
  UploadCompleteRequest,
  UploadCompleteResponse,
  UploadInitRequest,
  UploadInitResponse,
  VerifyPasswordRequest,
  VerifyPasswordResponse,
} from '../types';

const API_BASE = '/api/v1';

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

export class ApiError extends Error {
  code: string;
  statusCode: number;

  constructor(code: string, message: string, statusCode: number) {
    super(message);
    this.code = code;
    this.statusCode = statusCode;
  }
}

function handleError(error: unknown): never {
  if (axios.isAxiosError(error)) {
    const axiosError = error as AxiosError<ErrorResponse>;
    if (axiosError.response?.data?.error) {
      throw new ApiError(
        axiosError.response.data.error.code,
        axiosError.response.data.error.message,
        axiosError.response.status
      );
    }
    throw new ApiError(
      'NETWORK_ERROR',
      'Network error occurred',
      axiosError.response?.status || 500
    );
  }
  throw error;
}

// Upload APIs

export async function initUpload(data: UploadInitRequest): Promise<UploadInitResponse> {
  try {
    const response = await api.post<UploadInitResponse>('/upload/init', data);
    return response.data;
  } catch (error) {
    handleError(error);
  }
}

export async function uploadToS3(
  uploadUrl: string,
  uploadFields: Record<string, string>,
  file: File,
  onProgress?: (progress: number) => void
): Promise<void> {
  const formData = new FormData();

  // Add all fields from pre-signed URL
  Object.entries(uploadFields).forEach(([key, value]) => {
    formData.append(key, value);
  });

  // Add file last
  formData.append('file', file);

  await axios.post(uploadUrl, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: (progressEvent) => {
      if (progressEvent.total && onProgress) {
        const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onProgress(progress);
      }
    },
  });
}

export async function completeUpload(data: UploadCompleteRequest): Promise<UploadCompleteResponse> {
  try {
    const response = await api.post<UploadCompleteResponse>('/upload/complete', data);
    return response.data;
  } catch (error) {
    handleError(error);
  }
}

// File APIs

export async function getFileInfo(fileId: string): Promise<FileInfoResponse> {
  try {
    const response = await api.get<FileInfoResponse>(`/files/${fileId}`);
    return response.data;
  } catch (error) {
    handleError(error);
  }
}

export async function verifyPassword(
  fileId: string,
  data: VerifyPasswordRequest
): Promise<VerifyPasswordResponse> {
  try {
    const response = await api.post<VerifyPasswordResponse>(`/files/${fileId}/verify`, data);
    return response.data;
  } catch (error) {
    handleError(error);
  }
}

export async function getDownloadUrl(
  fileId: string,
  options?: { password?: string; accessToken?: string }
): Promise<DownloadResponse> {
  try {
    const headers: Record<string, string> = {};
    if (options?.password) {
      headers['X-File-Password'] = options.password;
    }
    if (options?.accessToken) {
      headers['X-Access-Token'] = options.accessToken;
    }

    const response = await api.get<DownloadResponse>(`/files/${fileId}/download`, { headers });
    return response.data;
  } catch (error) {
    handleError(error);
  }
}

export async function getPreviewUrl(
  fileId: string,
  options?: { password?: string; accessToken?: string }
): Promise<PreviewResponse> {
  try {
    const headers: Record<string, string> = {};
    if (options?.password) {
      headers['X-File-Password'] = options.password;
    }
    if (options?.accessToken) {
      headers['X-Access-Token'] = options.accessToken;
    }

    const response = await api.get<PreviewResponse>(`/files/${fileId}/preview`, { headers });
    return response.data;
  } catch (error) {
    handleError(error);
  }
}

export async function deleteFile(fileId: string, deleteToken: string): Promise<void> {
  try {
    await api.delete(`/files/${fileId}`, {
      headers: {
        'X-Delete-Token': deleteToken,
      },
    });
  } catch (error) {
    handleError(error);
  }
}

// Stats API

export async function getStats(): Promise<StatsResponse> {
  try {
    const response = await api.get<StatsResponse>('/stats');
    return response.data;
  } catch (error) {
    handleError(error);
  }
}
