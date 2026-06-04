from arc_bridge_agent import graph
from arc_bridge_agent import graph_nodes
from arc_bridge_agent.workflow import graph as workflow_graph
from arc_bridge_agent.workflow import registry
from arc_bridge_agent.workflow.nodes import conversion, onboarding, settlement


def test_graph_public_api_uses_dedicated_node_registry_module():
    assert graph.CONTRACT_NODE_NAMES is registry.CONTRACT_NODE_NAMES
    assert graph.NODE_HANDLERS is registry.NODE_HANDLERS
    assert graph_nodes.NODE_HANDLERS is registry.NODE_HANDLERS
    assert graph.run_demo_case is workflow_graph.run_demo_case
    assert set(registry.CONTRACT_NODE_NAMES) == set(registry.NODE_HANDLERS)


def test_workflow_nodes_are_grouped_by_case_phase():
    assert onboarding.initialize_case is registry.NODE_HANDLERS["initialize_case"]
    assert settlement.enter_settlement_mode is registry.NODE_HANDLERS["enter_settlement_mode"]
    assert conversion.complete_case is registry.NODE_HANDLERS["complete_case"]
