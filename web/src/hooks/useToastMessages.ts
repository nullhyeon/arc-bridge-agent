import { useCallback, useEffect, useRef, useState } from 'react';
import type { ToastMessage } from '../components/ToastRegion';

let nextToastId = 0;
const TOAST_DISMISS_DELAY_MS = 3_000;

export function useToastMessages() {
  const [messages, setMessages] = useState<ToastMessage[]>([]);
  const timeoutIdsRef = useRef<Set<number>>(new Set());

  useEffect(() => {
    const timeoutIds = timeoutIdsRef.current;
    return () => {
      timeoutIds.forEach((timeoutId) => window.clearTimeout(timeoutId));
      timeoutIds.clear();
    };
  }, []);

  const showToast = useCallback((text: string) => {
    const id = `toast-${nextToastId}`;
    nextToastId += 1;
    setMessages((currentMessages) => [...currentMessages.slice(-2), { id, text }]);
    const timeoutId = window.setTimeout(() => {
      setMessages((currentMessages) => currentMessages.filter((message) => message.id !== id));
      timeoutIdsRef.current.delete(timeoutId);
    }, TOAST_DISMISS_DELAY_MS);
    timeoutIdsRef.current.add(timeoutId);
  }, []);

  return { messages, showToast };
}
