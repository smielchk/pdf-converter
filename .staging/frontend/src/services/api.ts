// services/api.ts

import axios from 'axios';
import type { AxiosError, AxiosRequestConfig, InternalAxiosRequestConfig } from 'axios';
import type { ErrorResponse } from '@/types/api';

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 300_000, // 5 min for uploads
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    return config;
  },
  (error: AxiosError) => {
    return Promise.reject(error);
  }
);

// Response interceptor — unwrap error messages
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ErrorResponse>) => {
    if (error.response?.data?.error) {
      const { code, message } = error.response.data.error;
      const enhancedError = new Error(message) as Error & { code: string; status: number };
      enhancedError.code = code;
      enhancedError.status = error.response.status;
      return Promise.reject(enhancedError);
    }

    if (error.code === 'ECONNABORTED') {
      const timeoutError = new Error('请求超时，请稍后重试') as Error & { code: string };
      timeoutError.code = 'TIMEOUT';
      return Promise.reject(timeoutError);
    }

    if (!error.response) {
      const networkError = new Error('网络连接失败，请检查网络后重试') as Error & { code: string };
      networkError.code = 'NETWORK_ERROR';
      return Promise.reject(networkError);
    }

    return Promise.reject(error);
  }
);

export default api;
export type { AxiosRequestConfig };
