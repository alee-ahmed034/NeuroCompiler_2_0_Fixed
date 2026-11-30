export interface SubsystemStatus {
  name: string;
  status: 'scaffolded' | 'ready' | 'pending_integration' | 'uninitialized';
  description: string;
}

export interface HealthCheckResponse {
  status: string;
  version: string;
  app_name: string;
  environment: string;
  timestamp: string;
  subsystems: Record<string, SubsystemStatus>;
}

export type ConnectionState = 'idle' | 'loading' | 'success' | 'error';

export interface ApiError {
  message: string;
  status?: number;
  details?: unknown;
}
