export interface PaginationMeta {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface APIResponse<T> {
  success: boolean;
  message: string;
  data: T;
  meta: PaginationMeta & {
    unread_count?: number;
    [key: string]: unknown;
  };
}

export interface APIValidationErrorDetail {
  field?: string | null;
  message: string;
  type?: string | null;
}

export interface APIErrorPayload {
  success: false;
  message: string;
  errors: APIValidationErrorDetail[];
  error_code?: string;
  request_id?: string;
}

export class ApiClientError extends Error {
  public readonly statusCode: number;
  public readonly errorCode: string;
  public readonly errors: APIValidationErrorDetail[];
  public readonly requestId?: string;
  public readonly isNetworkError: boolean;

  constructor(params: {
    message: string;
    statusCode: number;
    errorCode?: string;
    errors?: APIValidationErrorDetail[];
    requestId?: string;
    isNetworkError?: boolean;
  }) {
    super(params.message);
    this.name = "ApiClientError";
    this.statusCode = params.statusCode;
    this.errorCode = params.errorCode ?? "API_ERROR";
    this.errors = params.errors ?? [];
    this.requestId = params.requestId;
    this.isNetworkError = params.isNetworkError ?? false;
  }
}

export interface PaginationQuery {
  page?: number;
  page_size?: number;
}
