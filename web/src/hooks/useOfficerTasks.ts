import { useCallback, useEffect, useMemo, useState } from 'react';
import { ArcBridgeApi } from '../api/client';
import type { OfficerTaskItem, OfficerTaskStatus } from '../api/types';

type OfficerTaskApi = Pick<ArcBridgeApi, 'listOfficerTasks'>;

export function useOfficerTasks(
  status: OfficerTaskStatus,
  injectedApi?: OfficerTaskApi,
) {
  const api = useMemo(() => injectedApi ?? new ArcBridgeApi(), [injectedApi]);
  const [tasks, setTasks] = useState<OfficerTaskItem[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string>();

  const refetch = useCallback(async () => {
    await Promise.resolve();
    setIsLoading(true);
    setErrorMessage(undefined);
    try {
      const response = await api.listOfficerTasks(status);
      setTasks(response.tasks);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : '업무 목록을 불러오지 못했습니다.');
    } finally {
      setIsLoading(false);
    }
  }, [api, status]);

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      void refetch();
    }, 0);
    return () => window.clearTimeout(timeoutId);
  }, [refetch]);

  return { tasks, isLoading, errorMessage, refetch };
}
