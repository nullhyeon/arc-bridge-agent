export interface ToastMessage {
  id: string;
  text: string;
}

export function ToastRegion({ messages }: { messages: readonly ToastMessage[] }) {
  if (messages.length === 0) return null;

  return (
    <div className="toast-region" role="status" aria-live="polite" aria-label="실시간 알림">
      {messages.map((message) => (
        <div className="toast-message" key={message.id}>
          {message.text}
        </div>
      ))}
    </div>
  );
}
