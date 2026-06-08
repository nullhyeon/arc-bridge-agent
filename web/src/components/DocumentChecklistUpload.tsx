import { UploadCloud } from 'lucide-react';
import { useState } from 'react';
import type { DocumentUploadInput } from '../api/client';
import type { DocumentType, PlaybookId } from '../api/types';
import { requiredDocumentsForPlaybook } from '../domain/playbooks';
import { ProgressList } from './ProgressList';

export function DocumentChecklistUpload({
  playbookId,
  onUpload,
  isBusy,
  progressLabel,
}: {
  playbookId: PlaybookId;
  onUpload: (inputs: DocumentUploadInput[]) => void;
  isBusy: boolean;
  progressLabel: string;
}) {
  const [files, setFiles] = useState<Partial<Record<DocumentType, File>>>({});
  const slots = requiredDocumentsForPlaybook(playbookId);
  const ready = slots.every((slot) => files[slot.documentType]);

  return (
    <section className="workspace-panel">
      <div className="section-heading section-heading--stacked">
        <UploadCloud size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">Customer View</p>
          <h1>문서 업로드/파싱</h1>
        </div>
      </div>
      <div className="document-slot-list">
        {slots.map((slot) => (
          <label className="document-slot" key={slot.documentType}>
            <span>
              <strong>{slot.label}</strong>
              <small>{slot.description}</small>
            </span>
            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.txt"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) {
                  setFiles((current) => ({ ...current, [slot.documentType]: file }));
                }
              }}
            />
            <em>{files[slot.documentType] ? 'Uploaded' : 'Empty'}</em>
          </label>
        ))}
      </div>
      <ProgressList
        items={[
          { id: 'upload', label: 'Upload files', status: ready ? 'done' : 'pending' },
          {
            id: 'parse',
            label: 'Parse Documents',
            status: isBusy && progressLabel.includes('Parsing') ? 'running' : 'pending',
          },
          {
            id: 'agent',
            label: 'Run Agent',
            status: isBusy && progressLabel.includes('agent') ? 'running' : 'pending',
          },
        ]}
      />
      <button
        className="primary-button"
        disabled={!ready || isBusy}
        type="button"
        onClick={() => onUpload(slots.map((slot) => ({ documentType: slot.documentType, file: files[slot.documentType]! })))}
      >
        업로드 후 Agent 실행
      </button>
    </section>
  );
}
