import { CheckCircle2, FileCheck2, Trash2, UploadCloud } from 'lucide-react';
import { useState } from 'react';
import type { DocumentUploadInput } from '../api/client';
import type { DocumentType, PlaybookId } from '../api/types';
import type { CustomerLanguage } from '../domain/language';
import type { DocumentSlot } from '../domain/playbooks';
import { requiredDocumentsForPlaybook } from '../domain/playbooks';
import { documentChecklistCopy, localizedDocumentSlot } from './documentChecklistCopy';
import { ProgressList } from './ProgressList';

export function DocumentChecklistUpload({
  playbookId,
  onUpload,
  isBusy,
  progressLabel,
  language = 'ko',
}: {
  playbookId: PlaybookId;
  onUpload: (inputs: DocumentUploadInput[]) => void;
  isBusy: boolean;
  progressLabel: string;
  language?: CustomerLanguage;
}) {
  const [files, setFiles] = useState<Partial<Record<DocumentType, File>>>({});
  const [inputVersions, setInputVersions] = useState<Partial<Record<DocumentType, number>>>({});
  const [hasSubmitted, setHasSubmitted] = useState(false);
  const slots = requiredDocumentsForPlaybook(playbookId);
  const ready = slots.every((slot) => files[slot.documentType]);
  const copy = documentChecklistCopy[language];
  const groupedSlots = groupDocumentSlots(slots);
  const showProgress = hasSubmitted || isDocumentProcessing(progressLabel);

  function selectFile(documentType: DocumentType, selectedFile: File) {
    setFiles((current) => ({ ...current, [documentType]: selectedFile }));
  }

  function removeFile(documentType: DocumentType) {
    setFiles((current) => {
      const next = { ...current };
      delete next[documentType];
      return next;
    });
    setInputVersions((current) => ({ ...current, [documentType]: (current[documentType] ?? 0) + 1 }));
    setHasSubmitted(false);
  }

  function submit() {
    setHasSubmitted(true);
    onUpload(slots.map((slot) => ({ documentType: slot.documentType, file: files[slot.documentType]! })));
  }

  return (
    <section className="workspace-panel">
      <div className="section-heading section-heading--stacked">
        <UploadCloud size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">{copy.eyebrow}</p>
          <h1>{copy.title}</h1>
          <p>{copy.description}</p>
        </div>
      </div>
      <div className="document-slot-list">
        {groupedSlots.map((group) => (
          <section className="document-slot-group" key={group.id} aria-labelledby={`document-group-${group.id}`}>
            <h2 id={`document-group-${group.id}`}>{group.id === 'basic' ? copy.basicGroup : copy.serviceGroup}</h2>
            <div className="document-slot-group__items">
              {group.slots.map((slot) => {
                const displaySlot = localizedDocumentSlot(slot, language);
                const selectedFile = files[slot.documentType];

                return (
                  <div className="document-slot" key={slot.documentType} role="group" aria-label={displaySlot.label}>
                    <div className="document-slot__icon">
                      <FileCheck2 size={18} aria-hidden="true" />
                    </div>
                    <div className="document-slot__body">
                      <strong>{displaySlot.label}</strong>
                      <small>{displaySlot.description}</small>
                      <span className="document-slot__format">{copy.format}</span>
                      {selectedFile ? <em>{selectedFile.name}</em> : null}
                    </div>
                    <div className="document-slot__actions">
                      <span className={`document-slot__status ${selectedFile ? 'document-slot__status--ready' : ''}`}>
                        {selectedFile ? <CheckCircle2 size={14} aria-hidden="true" /> : null}
                        {selectedFile ? copy.selected : copy.pending}
                      </span>
                      <label className="document-slot__picker">
                        {selectedFile ? copy.replace : copy.picker}
                        <input
                          key={`${slot.documentType}:${inputVersions[slot.documentType] ?? 0}`}
                          type="file"
                          accept=".pdf,.png,.jpg,.jpeg"
                          aria-label={fileInputLabel(
                            displaySlot.label,
                            selectedFile ? copy.fileReplaceSuffix : copy.fileInputSuffix,
                            language,
                          )}
                          onChange={(event) => {
                            const nextFile = event.target.files?.[0];
                            if (nextFile) {
                              selectFile(slot.documentType, nextFile);
                            }
                          }}
                        />
                      </label>
                      {selectedFile ? (
                        <button
                          className="document-slot__delete"
                          type="button"
                          aria-label={`${displaySlot.label} ${copy.delete}`}
                          onClick={() => removeFile(slot.documentType)}
                        >
                          <Trash2 size={14} aria-hidden="true" />
                          {copy.delete}
                        </button>
                      ) : null}
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        ))}
      </div>
      {showProgress ? (
        <ProgressList
          language={language}
          items={[
            { id: 'upload', label: copy.uploadStep, status: ready ? 'done' : 'pending' },
            {
              id: 'parse',
              label: copy.parseStep,
              status: isBusy && progressLabel.includes('Parsing') ? 'running' : 'pending',
            },
            {
              id: 'agent',
              label: copy.agentStep,
              status: isBusy && progressLabel.includes('agent') ? 'running' : 'pending',
            },
          ]}
        />
      ) : null}
      <div className="document-submit-footer">
        <button
          className="primary-button"
          disabled={!ready || isBusy}
          type="button"
          onClick={submit}
        >
          {copy.submit}
        </button>
      </div>
    </section>
  );
}

function fileInputLabel(label: string, suffix: string, language: CustomerLanguage) {
  if (language === 'en') return `${label} ${suffix}`;
  return `${label} ${suffix}`;
}

function groupDocumentSlots(slots: DocumentSlot[]) {
  const basicDocumentTypes = new Set<DocumentType>(['passport', 'visa', 'residence_proof']);
  const basic = slots.filter((slot) => basicDocumentTypes.has(slot.documentType));
  const service = slots.filter((slot) => !basicDocumentTypes.has(slot.documentType));
  return [
    { id: 'basic', slots: basic },
    { id: 'service', slots: service },
  ].filter((group) => group.slots.length > 0);
}

function isDocumentProcessing(progressLabel: string) {
  return progressLabel.includes('Parsing') || progressLabel.includes('Running agent');
}
