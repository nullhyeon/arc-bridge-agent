from arc_bridge_agent import graph
from arc_bridge_agent import graph_nodes


def test_graph_public_api_uses_dedicated_node_registry_module():
    assert graph.NODE_HANDLERS is graph_nodes.NODE_HANDLERS
    assert set(graph.CONTRACT_NODE_NAMES) == set(graph_nodes.NODE_HANDLERS)
