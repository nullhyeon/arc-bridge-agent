import { IdCard, UploadCloud } from 'lucide-react';
import { useState } from 'react';
import type { DocumentUploadInput } from '../api/client';

export function ArcConversionPanel({
  onUpload,
  isBusy,
  progressLabel,
}: {
  onUpload: (input: DocumentUploadInput) => void | Promise<void>;
  isBusy: boolean;
  progressLabel: string;
}) {
  const [file, setFile] = useState<File>();

  return (
    <section className="workspace-panel">
      <div className="section-heading">
        <IdCard size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">Customer View</p>
          <h1>ARC 등록</h1>
        </div>
      </div>
      <div className="arc-upload-box">
        <UploadCloud size={22} aria-hidden="true" />
        <div>
          <strong>ARC 카드 파일 업로드</strong>
          <p>Agent가 기존 고객정보, 여권, 온보딩 이력과 ARC 정보를 비교합니다.</p>
        </div>
        <input
          type="file"
          accept=".pdf,.png,.jpg,.jpeg,.txt"
          onChange={(event) => setFile(event.target.files?.[0])}
        />
      </div>
      <div className="panel-footer">
        <p>{progressLabel}</p>
        <button
          className="primary-button"
          disabled={!file || isBusy}
          type="button"
          onClick={() => file && onUpload({ documentType: 'arc', file })}
        >
          ARC 업로드 후 전환 심사
        </button>
      </div>
    </section>
  );
}
