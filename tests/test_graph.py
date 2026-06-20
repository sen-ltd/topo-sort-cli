"""Unit tests for parsing, topological sort, and cycle detection."""

import pytest

from src.graph import GraphError, parse_graph, topo_sort


def order_of(text):
    return topo_sort(parse_graph(text)).order


def is_valid_topo(order, edges):
    """Every prerequisite must appear before its dependent."""
    pos = {n: i for i, n in enumerate(order)}
    return all(pos[u] < pos[v] for u, v in edges)


# ── parsing ──

def test_parse_basic():
    g = parse_graph("a: b c\nb:\nc:\n")
    assert g.nodes == {"a", "b", "c"}
    # b and c are prerequisites of a
    assert g.adj["b"] == {"a"}
    assert g.adj["c"] == {"a"}


def test_parse_implicit_nodes():
    # 'c' is never declared on its own line but appears as a dep
    g = parse_graph("a: c\n")
    assert g.nodes == {"a", "c"}


def test_parse_comments_and_blanks():
    g = parse_graph("# header\n\na: b   # inline\n\n")
    assert g.nodes == {"a", "b"}


def test_parse_errors():
    with pytest.raises(GraphError):
        parse_graph("no colon here\n")
    with pytest.raises(GraphError):
        parse_graph(": b\n")            # empty name
    with pytest.raises(GraphError):
        parse_graph("two words: b\n")   # multi-token name


# ── topological sort ──

def test_simple_chain():
    # c before b before a
    assert order_of("a: b\nb: c\nc:\n") == ["c", "b", "a"]


def test_deterministic_tiebreak():
    # three independent nodes → lexicographic order
    assert order_of("b:\na:\nc:\n") == ["a", "b", "c"]


def test_diamond():
    text = "deploy: build test\nbuild: compile\ntest: compile\ncompile:\n"
    order = order_of(text)
    edges = [("compile", "build"), ("compile", "test"),
             ("build", "deploy"), ("test", "deploy")]
    assert is_valid_topo(order, edges)
    assert order[0] == "compile"
    assert order[-1] == "deploy"


def test_all_nodes_present():
    order = order_of("a: b\nb: c\nd: a\n")
    assert sorted(order) == ["a", "b", "c", "d"]


def test_single_node():
    assert order_of("solo:\n") == ["solo"]


# ── cycle detection ──

def test_self_loop_is_cycle():
    res = topo_sort(parse_graph("a: a\n"))
    assert res.order is None
    assert res.cycle == ["a", "a"]


def test_two_node_cycle():
    res = topo_sort(parse_graph("a: b\nb: a\n"))
    assert res.order is None
    # cycle is reported as a path that returns to its start
    assert res.cycle[0] == res.cycle[-1]
    assert set(res.cycle) == {"a", "b"}


def test_three_node_cycle_path():
    res = topo_sort(parse_graph("a: b\nb: c\nc: a\n"))
    assert res.order is None
    cyc = res.cycle
    assert cyc[0] == cyc[-1]
    # the three distinct nodes all participate
    assert set(cyc) == {"a", "b", "c"}
    # consecutive pairs are real edges (u precedes v ⇒ v depends on u)
    for u, v in zip(cyc, cyc[1:]):
        assert v in parse_graph("a: b\nb: c\nc: a\n").adj[u]


def test_cycle_with_innocent_tail():
    # x -> y is fine; a <-> b is the cycle. Must still be detected.
    res = topo_sort(parse_graph("x: y\ny:\na: b\nb: a\n"))
    assert res.order is None
    assert set(res.cycle) <= {"a", "b"}
    assert res.cycle[0] == res.cycle[-1]
