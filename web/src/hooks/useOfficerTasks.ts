import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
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
  const refetchSeq = useRef(0);

  const refetch = useCallback(async () => {
    await Promise.resolve();
    const seq = ++refetchSeq.current;
    setIsLoading(true);
    setErrorMessage(undefined);
    try {
      const response = await api.listOfficerTasks(status);
      // SSE bursts trigger overlapping refetches; only the latest request
      // may write, otherwise a slow old response overwrites fresh data.
      if (seq !== refetchSeq.current) return;
      setTasks(response.tasks);
    } catch (error) {
      if (seq !== refetchSeq.current) return;
      setErrorMessage(error instanceof Error ? error.message : '업무 목록을 불러오지 못했습니다.');
    } finally {
      if (seq === refetchSeq.current) {
        setIsLoading(false);
      }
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
