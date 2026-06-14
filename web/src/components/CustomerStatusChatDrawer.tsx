import { CircleHelp, SendHorizontal, X } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import type { FormEvent } from 'react';
import type { ArcBridgeApi } from '../api/client';
import type { CustomerChatResponse } from '../api/types';
import { journeyStagesForLanguage, type JourneyStage } from '../domain/journey';
import type { CustomerLanguage } from '../domain/language';
import { customerStatusChatCopy, customerStatusChatStagePrompts } from './customerStatusChatCopy';

type CustomerChatApi = Pick<ArcBridgeApi, 'createCustomerChatMessage' | 'listCustomerChatMessages'>;

export function CustomerStatusChatDrawer({
  api,
  caseId,
  activeStage,
  language = 'ko',
}: {
  api: CustomerChatApi;
  caseId?: string;
  activeStage: JourneyStage;
  language?: CustomerLanguage;
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<CustomerChatResponse[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const copy = customerStatusChatCopy[language];
  const prompts = customerStatusChatStagePrompts[language][activeStage];
  const currentStageLabel = useMemo(
    () => journeyStagesForLanguage(language).find((stage) => stage.id === activeStage)?.label ?? activeStage,
    [activeStage, language],
  );

  useEffect(() => {
    if (!isOpen || !caseId) return;
    let isCurrent = true;
    void api.listCustomerChatMessages(caseId)
      .then((history) => {
        if (isCurrent) {
          setMessages(history.messages);
        }
      })
      .catch((error: unknown) => {
        if (isCurrent) {
          setErrorMessage(error instanceof Error ? error.message : copy.historyError);
        }
      });
    return () => {
      isCurrent = false;
    };
  }, [api, caseId, copy.historyError, isOpen]);

  if (!caseId) return null;

  async function sendQuestion(question: string) {
    const trimmed = question.trim();
    if (!trimmed || !caseId) return;
    setIsSending(true);
    setErrorMessage('');
    try {
      const response = await api.createCustomerChatMessage(caseId, trimmed);
      setMessages((currentMessages) => [...currentMessages, response]);
      setInputValue('');
    } catch (error: unknown) {
      setErrorMessage(error instanceof Error ? error.message : copy.answerError);
    } finally {
      setIsSending(false);
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void sendQuestion(inputValue);
  }

  return (
    <div className="customer-chat">
      <button
        className="customer-chat__launcher"
        type="button"
        onClick={() => setIsOpen(true)}
        aria-label={copy.launcher}
      >
        <CircleHelp size={17} aria-hidden="true" />
        <span>{copy.launcher}</span>
      </button>
      {isOpen ? (
        <section className="customer-chat__drawer" aria-label={copy.drawerLabel}>
          <header>
            <h2>{copy.title}</h2>
            <button type="button" onClick={() => setIsOpen(false)} aria-label={copy.close}>
              <X size={18} aria-hidden="true" />
            </button>
          </header>
          <div className="customer-chat__stage-strip" aria-label={copy.currentStageLabel}>
            <span>{copy.currentStageLabel}</span>
            <strong>{currentStageLabel}</strong>
          </div>
          <section className="customer-chat__prompts" aria-label={copy.promptLabel}>
            <h3>{copy.promptLabel}</h3>
            <div>
              {prompts.map((prompt) => (
                <button
                  type="button"
                  key={prompt}
                  onClick={() => void sendQuestion(prompt)}
                  disabled={isSending}
                >
                  {prompt}
                </button>
              ))}
            </div>
          </section>
          <div
            className={`customer-chat__messages${messages.length === 0 ? ' customer-chat__messages--empty' : ''}`}
            role="log"
            aria-live="polite"
            aria-label={copy.messagesLabel}
          >
            {messages.map((message) => (
              <article key={message.message_id}>
                <strong>{message.question}</strong>
                <p>{message.answer}</p>
                {message.suggested_actions.length > 0 ? (
                  <ul>
                    {message.suggested_actions.map((action) => (
                      <li key={action}>{action}</li>
                    ))}
                  </ul>
                ) : null}
              </article>
            ))}
          </div>
          {errorMessage ? <p className="customer-chat__error">{errorMessage}</p> : null}
          <form onSubmit={handleSubmit}>
            <p className="customer-chat__privacy">{copy.privacyNotice}</p>
            <label htmlFor="customer-chat-input">{copy.inputLabel}</label>
            <div>
              <input
                id="customer-chat-input"
                value={inputValue}
                onChange={(event) => setInputValue(event.target.value)}
                placeholder={copy.placeholder}
              />
              <button type="submit" disabled={isSending || !inputValue.trim()}>
                <SendHorizontal size={16} aria-hidden="true" />
                {copy.send}
              </button>
            </div>
          </form>
        </section>
      ) : null}
    </div>
  );
}
