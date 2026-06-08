import { CheckCircle2, Circle, Clock3 } from 'lucide-react';
import type { JourneyStage } from '../domain/journey';
import { journeyStages } from '../domain/journey';

export function JourneyRail({ activeStage }: { activeStage: JourneyStage }) {
  const activeIndex = journeyStages.findIndex((stage) => stage.id === activeStage);

  return (
    <nav className="journey-rail" aria-label="Case journey">
      {journeyStages.map((stage, index) => {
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
