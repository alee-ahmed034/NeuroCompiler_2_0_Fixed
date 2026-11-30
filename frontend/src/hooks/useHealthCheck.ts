import { useState, useEffect, useCallback } from 'react';
import { apiClient } from '../services/api';
import type { HealthCheckResponse, ConnectionState } from '../types/api';

export interface UseHealthCheckResult {
  state: ConnectionState;
  data: HealthCheckResponse | null;
  error: string | null;
  lastChecked: Date | null;
  refetch: () => Promise<void>;
  latencyMs: number | null;
}

export function useHealthCheck(): UseHealthCheckResult {
  const [state, setState] = useState<ConnectionState>('loading');
  const [data, setData] = useState<HealthCheckResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lastChecked, setLastChecked] = useState<Date | null>(null);
  const [latencyMs, setLatencyMs] = useState<number | null>(null);

  const fetchHealth = useCallback(async () => {
    setState('loading');
    setError(null);
    const startTime = performance.now();

    try {
      const response = await apiClient.getHealth();
      const elapsed = Math.round(performance.now() - startTime);
      setData(response);
      setLatencyMs(elapsed);
      setState('success');
      setError(null);
    } catch (err: unknown) {
      setData(null);
      setLatencyMs(null);
      setState('error');
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError('Unknown connection error occurred.');
      }
    } finally {
      setLastChecked(new Date());
    }
  }, []);

  useEffect(() => {
    fetchHealth();
  }, [fetchHealth]);

  return {
    state,
    data,
    error,
    lastChecked,
    refetch: fetchHealth,
    latencyMs,
  };
}
