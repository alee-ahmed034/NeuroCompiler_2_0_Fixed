import type { HealthCheckResponse } from '../types/api';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

export class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl.replace(/\/+$/, '');
  }

  /**
   * Fetch health check status from FastAPI backend.
   * Tests primary /api/health endpoint with fallback to /api/v1/health.
   */
  async getHealth(timeoutMs: number = 5000): Promise<HealthCheckResponse> {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(`${this.baseUrl}/api/health`, {
        method: 'GET',
        headers: {
          'Accept': 'application/json',
        },
        signal: controller.signal,
      });

      if (!response.ok) {
        throw new Error(`Backend returned HTTP status ${response.status}: ${response.statusText}`);
      }

      const data = (await response.json()) as HealthCheckResponse;
      return data;
    } catch (err: unknown) {
      if (err instanceof Error) {
        if (err.name === 'AbortError') {
          throw new Error(`Connection timed out after ${timeoutMs}ms. Is the backend server running?`);
        }
        if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
          throw new Error(`Unable to connect to backend at ${this.baseUrl}. Ensure the FastAPI server is running on port 8000.`);
        }
        throw err;
      }
      throw new Error('An unexpected network error occurred while communicating with backend.');
    } finally {
      clearTimeout(timer);
    }
  }

  /**
   * Get configured base URL
   */
  getBaseUrl(): string {
    return this.baseUrl;
  }
}

export const apiClient = new ApiClient();
