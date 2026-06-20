"""Dependency graph parsing, topological sort, and cycle reporting.

No third-party deps — standard library only.

Input format (one declaration per line):

    deploy: build test
    build: compile
    test: compile
    compile:

A line ``A: B C`` means "A depends on B and C" — B and C must come *before*
A. Internally that is stored as edges B -> A and C -> A (a prerequisite
points to the thing that needs it), so a topological sort with
prerequisites-first ordering yields a valid build/install order.

Blank lines and ``#`` comments are ignored. A node may appear only as a
dependency (e.g. ``compile`` above need not have its own line, though it may).
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field


class GraphError(Exception):
    """Raised for malformed input."""


@dataclass
class Graph:
    # adjacency: prerequisite -> set of dependents (edge u -> v means u before v)
    adj: dict[str, set[str]] = field(default_factory=dict)
    nodes: set[str] = field(default_factory=set)

    def add_node(self, n: str) -> None:
        self.nodes.add(n)
        self.adj.setdefault(n, set())

    def add_dependency(self, dependent: str, prerequisite: str) -> None:
        """Record that ``dependent`` depends on ``prerequisite``."""
        self.add_node(dependent)
        self.add_node(prerequisite)
        self.adj[prerequisite].add(dependent)

    def indegrees(self) -> dict[str, int]:
        indeg = {n: 0 for n in self.nodes}
        for _, dependents in self.adj.items():
            for v in dependents:
                indeg[v] += 1
        return indeg


def parse_graph(text: str) -> Graph:
    g = Graph()
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if ":" not in line:
            raise GraphError(f"line {lineno}: expected 'node: deps...', got {raw!r}")
        name, _, rest = line.partition(":")
        name = name.strip()
        if not name:
            raise GraphError(f"line {lineno}: empty node name")
        if " " in name or "\t" in name:
            raise GraphError(f"line {lineno}: node name must be a single token: {name!r}")
        g.add_node(name)
        for dep in rest.split():
            g.add_dependency(name, dep)
    return g


@dataclass
class SortResult:
    order: list[str] | None       # topological order, or None if cyclic
    cycle: list[str] | None       # one concrete cycle (e.g. [A, B, C, A]) if cyclic


def topo_sort(g: Graph) -> SortResult:
    """Kahn's algorithm with deterministic (lexicographic) tie-breaking.

    Returns the prerequisites-first order, or a concrete cycle if one exists.
    """
    indeg = g.indegrees()
    # min-heap so ready nodes are emitted in stable, lexicographic order
    ready = [n for n, d in indeg.items() if d == 0]
    heapq.heapify(ready)

    order: list[str] = []
    while ready:
        n = heapq.heappop(ready)
        order.append(n)
        for v in sorted(g.adj[n]):
            indeg[v] -= 1
            if indeg[v] == 0:
                heapq.heappush(ready, v)

    if len(order) == len(g.nodes):
        return SortResult(order=order, cycle=None)
    # Not everything was emitted → at least one cycle. Find a concrete one.
    return SortResult(order=None, cycle=_find_cycle(g))


def _find_cycle(g: Graph) -> list[str]:
    """Return one concrete cycle as a path ``[a, b, ..., a]`` via DFS.

    Uses white/gray/black coloring: hitting a GRAY node means we've looped
    back onto the current recursion stack, and the stack slice from that node
    is the cycle.
    """
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {n: WHITE for n in g.nodes}
    stack: list[str] = []

    def dfs(u: str) -> list[str] | None:
        color[u] = GRAY
        stack.append(u)
        for v in sorted(g.adj[u]):
            if color[v] == GRAY:
                # found a back-edge: cycle is stack[idx..] + v
                idx = stack.index(v)
                return stack[idx:] + [v]
            if color[v] == WHITE:
                found = dfs(v)
                if found is not None:
                    return found
        stack.pop()
        color[u] = BLACK
        return None

    for n in sorted(g.nodes):
        if color[n] == WHITE:
            found = dfs(n)
            if found is not None:
                return found
    return []  # unreachable when a cycle truly exists
