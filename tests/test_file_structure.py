from arc_bridge_agent.workflow import graph as workflow_graph
from arc_bridge_agent.workflow import registry
from arc_bridge_agent.workflow.nodes import conversion, onboarding, settlement


def test_graph_public_api_uses_dedicated_node_registry_module():
    assert workflow_graph.run_demo_case is not None
    assert set(registry.CONTRACT_NODE_NAMES) == set(registry.NODE_HANDLERS)


def test_workflow_nodes_are_grouped_by_case_phase():
    assert onboarding.initialize_case is registry.NODE_HANDLERS["initialize_case"]
    assert settlement.enter_settlement_mode is registry.NODE_HANDLERS["enter_settlement_mode"]
    assert conversion.complete_case is registry.NODE_HANDLERS["complete_case"]
