import { useMemo, useState } from 'react';
import type { PlaybookId } from './api/types';
import { JourneyRail } from './components/JourneyRail';
import { RightInspector } from './components/RightInspector';
import { TopBar } from './components/TopBar';
import { buildTimeline } from './domain/timeline';
import './styles.css';

export default function App() {
  const [playbookId, setPlaybookId] = useState<PlaybookId>('student');
  const [selectedTimelineId, setSelectedTimelineId] = useState<string>();
  const timeline = useMemo(() => buildTimeline({ auditEvents: [], gates: [], transactions: [] }), []);

  return (
    <main className="app-shell">
      <TopBar playbookId={playbookId} onPlaybookChange={setPlaybookId} accountStatus="none" />
      <JourneyRail activeStage="case_setup" />
      <div className="workspace-grid">
        <section className="main-workspace">
          <div className="workspace-panel">
            <p className="eyebrow">Customer View</p>
            <h1>고객정보</h1>
            <p>Case setup will render here.</p>
          </div>
        </section>
        <RightInspector timeline={timeline} selectedId={selectedTimelineId} onSelect={setSelectedTimelineId} />
      </div>
    </main>
  );
}
