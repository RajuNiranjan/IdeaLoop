import axios, { type AxiosRequestConfig } from "axios";

import { appConfig } from "@/config/app.config";
import { setupInterceptors } from "@/services/api/interceptors";
import type { APIResponse } from "@/types/api";

export const httpClient = axios.create({
  baseURL: appConfig.apiBaseUrl,
  timeout: appConfig.requestTimeoutMs,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

setupInterceptors(httpClient);

export const api = {
  async get<T>(url: string, config?: AxiosRequestConfig): Promise<APIResponse<T>> {
    const response = await httpClient.get<APIResponse<T>>(url, config);
    return response.data;
  },

  async post<T, B = unknown>(
    url: string,
    body?: B,
    config?: AxiosRequestConfig
  ): Promise<APIResponse<T>> {
    const response = await httpClient.post<APIResponse<T>>(url, body, config);
    return response.data;
  },

  async put<T, B = unknown>(
    url: string,
    body?: B,
    config?: AxiosRequestConfig
  ): Promise<APIResponse<T>> {
    const response = await httpClient.put<APIResponse<T>>(url, body, config);
    return response.data;
  },

  async patch<T, B = unknown>(
    url: string,
    body?: B,
    config?: AxiosRequestConfig
  ): Promise<APIResponse<T>> {
    const response = await httpClient.patch<APIResponse<T>>(url, body, config);
    return response.data;
  },

  async delete<T>(url: string, config?: AxiosRequestConfig): Promise<APIResponse<T>> {
    const response = await httpClient.delete<APIResponse<T>>(url, config);
    return response.data;
  },
};
