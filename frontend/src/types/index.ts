// API Response types

export interface BaseResponse {
  success: boolean;
}

export interface ErrorDetail {
  code: string;
  message: string;
}

export interface ErrorResponse extends BaseResponse {
  success: false;
  error: ErrorDetail;
}

// Upload types

export interface UploadInitRequest {
  filename: string;
  size_bytes: number;
  mime_type: string;
  expires_in_days?: number;
  password?: string;
}

export interface UploadInitData {
  file_id: string;
  upload_url: string;
  upload_fields: Record<string, string>;
  expires_at: string;
}

export interface UploadInitResponse extends BaseResponse {
  data: UploadInitData;
}

export interface UploadCompleteRequest {
  file_id: string;
}

export interface UploadCompleteData {
  file_id: string;
  share_url: string;
  short_code: string;
  expires_at: string;
  delete_token: string;
}

export interface UploadCompleteResponse extends BaseResponse {
  data: UploadCompleteData;
}

// File types

export interface FileInfo {
  file_id: string;
  filename: string;
  size_bytes: number;
  mime_type: string;
  upload_date: string;
  expires_at: string;
  download_count: number;
  is_password_protected: boolean;
  is_previewable: boolean;
}

export interface PreviewData {
  preview_url: string;
  filename: string;
  mime_type: string;
  expires_at: string;
  is_previewable: boolean;
}

export interface PreviewResponse extends BaseResponse {
  data: PreviewData;
}

export interface FileInfoResponse extends BaseResponse {
  data: FileInfo;
}

export interface DownloadData {
  download_url: string;
  filename: string;
  expires_at: string;
}

export interface DownloadResponse extends BaseResponse {
  data: DownloadData;
}

export interface VerifyPasswordRequest {
  password: string;
}

export interface VerifyPasswordData {
  valid: boolean;
  token?: string;
}

export interface VerifyPasswordResponse extends BaseResponse {
  data: VerifyPasswordData;
}

// Upload state

export type UploadStatus = 'idle' | 'preparing' | 'uploading' | 'completing' | 'success' | 'error';

export interface UploadState {
  status: UploadStatus;
  progress: number;
  file: File | null;
  error: string | null;
  result: UploadCompleteData | null;
}

// Multi-file upload state
export interface FileUploadItem {
  id: string;
  file: File;
  status: UploadStatus;
  progress: number;
  error: string | null;
  result: UploadCompleteData | null;
}

export interface MultiUploadState {
  files: FileUploadItem[];
  isUploading: boolean;
  completedCount: number;
  totalCount: number;
}

// Download state

export type DownloadStatus = 'idle' | 'loading' | 'ready' | 'downloading' | 'error';

export interface DownloadState {
  status: DownloadStatus;
  fileInfo: FileInfo | null;
  error: string | null;
  needsPassword: boolean;
  accessToken: string | null;
}

// Analytics types

export interface FileStatItem {
  file_id: string;
  filename: string;
  download_count?: number;
  upload_date?: string;
  size_bytes: number;
}

export interface StatsData {
  total_files: number;
  active_files: number;
  pending_files: number;
  expired_files: number;
  deleted_files: number;
  total_downloads: number;
  total_size_bytes: number;
  top_downloads: FileStatItem[];
  recent_uploads: FileStatItem[];
}

export interface StatsResponse extends BaseResponse {
  data: StatsData;
}
