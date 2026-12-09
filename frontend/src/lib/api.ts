export interface BaseResponse<T> {
  data: T;
  error?: string;
}

const defaultHeaders = {
  "Content-Type": "application/json",
};

export async function fetchApi<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const url = endpoint.startsWith("/api") ? endpoint : `/api${endpoint}`;

  
  const response = await fetch(url, {
    ...options,
    headers: {
      ...defaultHeaders,
      ...options?.headers,
    },
  });

  // Handle No Content
  if (response.status === 204) {
    return {} as T;
  }

  const data = await response.json();
  
  if (!response.ok) {
    throw new Error(data.detail || data.error || `HTTP error! status: ${response.status}`);
  }

  return data;
}
