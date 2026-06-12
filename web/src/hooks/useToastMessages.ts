import { useCallback, useState } from 'react';
import type { ToastMessage } from '../components/ToastRegion';

let nextToastId = 0;

export function useToastMessages() {
  const [messages, setMessages] = useState<ToastMessage[]>([]);

  const showToast = useCallback((text: string) => {
    const id = `toast-${nextToastId}`;
    nextToastId += 1;
    setMessages((currentMessages) => [...currentMessages.slice(-2), { id, text }]);
  }, []);

  return { messages, showToast };
}
