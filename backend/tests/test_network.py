"""The network screen: what the 4 nodes are doing, and stopping only one of them."""

import pytest

from authlot.network import Network, Refused


class Nodes:
    """Stand-in for Docker and the 4 nodes."""

    def __init__(self):
        self.stopped, self.calls = set(), []

    def run(self, verb, service):
        self.calls.append((verb, service))
        self.stopped.add(service) if verb == "stop" else self.stopped.discard(service)

    def height(self, index):
        service = ["fabricant", "distributeur", "pharmacies", "regulateur"][index]
        return None if service in self.stopped else 100 + index


@pytest.fixture
def nodes():
    return Nodes()


@pytest.fixture
def network(nodes):
    return Network(run=nodes.run, height=nodes.height, blocks=lambda: [])


def test_status_lists_the_four_nodes_and_which_one_is_down(network):
    network.stop("pharmacies")
    state = {n["node"]: (n["up"], n["height"]) for n in network.status()["nodes"]}
    assert state == {"fabricant": (True, 100), "distributeur": (True, 101),
                     "pharmacies": (False, None), "regulateur": (True, 103)}


def test_a_second_node_cannot_be_stopped(network, nodes):
    network.stop("fabricant")
    with pytest.raises(Refused):
        network.stop("regulateur")
    assert nodes.calls == [("stop", "fabricant")]


def test_the_stopped_node_can_be_started_and_then_another_stopped(network, nodes):
    network.stop("fabricant")
    network.start("fabricant")
    network.stop("regulateur")
    assert nodes.stopped == {"regulateur"}


def test_an_unknown_name_never_reaches_docker(network, nodes):
    with pytest.raises(Refused):
        network.stop("--all")
    assert nodes.calls == []
