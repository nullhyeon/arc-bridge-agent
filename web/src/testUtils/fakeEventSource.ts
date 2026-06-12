type EventSourceListener = (event: MessageEvent<string>) => void;

export class FakeEventSource {
  static instances: FakeEventSource[] = [];

  readonly url: string;
  readonly listeners = new Map<string, Set<EventSourceListener>>();
  closed = false;

  constructor(url: string | URL) {
    this.url = String(url);
    FakeEventSource.instances.push(this);
  }

  addEventListener(type: string, listener: EventListenerOrEventListenerObject) {
    const wrapped = this.wrapListener(listener);
    const listeners = this.listeners.get(type) ?? new Set<EventSourceListener>();
    listeners.add(wrapped);
    this.listeners.set(type, listeners);
  }

  removeEventListener(type: string, listener: EventListenerOrEventListenerObject) {
    const wrapped = this.wrapListener(listener);
    this.listeners.get(type)?.delete(wrapped);
  }

  emit(type: string, payload: Record<string, unknown>) {
    const event = new MessageEvent<string>(type, {
      data: JSON.stringify(payload),
    });
    for (const listener of this.listeners.get(type) ?? []) {
      listener(event);
    }
  }

  close() {
    this.closed = true;
  }

  private wrapListener(listener: EventListenerOrEventListenerObject): EventSourceListener {
    if (typeof listener === 'function') {
      return (event) => listener(event);
    }
    return (event) => listener.handleEvent(event);
  }
}

export function resetFakeEventSources() {
  FakeEventSource.instances = [];
}
