from __future__ import annotations

import argparse
import json
from pathlib import Path

from arc_bridge_agent.audit import JsonlAuditLogger
from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.graph import run_demo_case


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ARC Bridge Agent demo cases.")
    parser.add_argument(
        "--playbook",
        choices=["student", "foreign_worker", "all"],
        default="all",
    )
    parser.add_argument("--audit-log", default="data/audit_events.jsonl")
    args = parser.parse_args()

    config = AppConfig.from_env()
    playbooks = ["student", "foreign_worker"] if args.playbook == "all" else [args.playbook]
    audit_logger = JsonlAuditLogger(Path(args.audit_log))
    summaries = []
    for playbook_id in playbooks:
        state = run_demo_case(playbook_id, audit_logger=audit_logger, config=config)
        summaries.append(
            {
                "case_id": state.case_id,
                "playbook": state.selected_playbook,
                "status": state.onboarding_status.value,
                "findings": [finding.finding_type for finding in state.validation_findings],
                "review_packet": state.review_packet.packet_id if state.review_packet else None,
                "recovery_actions": [action.actions for action in state.recovery_actions],
                "conversion_packet": state.conversion_packet.packet_id
                if state.conversion_packet
                else None,
            }
        )
    print(json.dumps(summaries, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

