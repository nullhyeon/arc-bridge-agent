import { CheckCircle2, Circle, Clock3 } from 'lucide-react';
import type { CustomerLanguage } from '../domain/language';
import type { JourneyStage } from '../domain/journey';
import { journeyStagesForLanguage } from '../domain/journey';

export function JourneyRail({
  activeStage,
  language = 'ko',
}: {
  activeStage: JourneyStage;
  language?: CustomerLanguage;
}) {
  const stages = journeyStagesForLanguage(language);
  const activeIndex = stages.findIndex((stage) => stage.id === activeStage);

  return (
    <nav className="journey-rail" aria-label="서비스 진행 현황">
      {stages.map((stage, index) => {
        const state = index < activeIndex ? 'done' : index === activeIndex ? 'active' : 'pending';
        const Icon = state === 'done' ? CheckCircle2 : state === 'active' ? Clock3 : Circle;

        return (
          <div className={`journey-step journey-step--${state}`} key={stage.id}>
            <Icon size={16} aria-hidden="true" />
            <span>{stage.label}</span>
          </div>
        );
      })}
    </nav>
  );
}
