"""Command-line interface for topo-sort."""

from __future__ import annotations

import argparse
import sys

from src.graph import GraphError, parse_graph, topo_sort


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="toposort",
        description="Topologically sort a dependency graph (prerequisites first). "
        "On a cycle, report the offending nodes and exit non-zero.",
    )
    p.add_argument(
        "file",
        nargs="?",
        help="dependency file ('node: deps...' per line). Reads stdin if omitted.",
    )
    p.add_argument(
        "-r", "--reverse",
        action="store_true",
        help="emit dependents-first instead of prerequisites-first",
    )
    p.add_argument(
        "--numbered",
        action="store_true",
        help="prefix each line with its 1-based position",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.file:
        try:
            with open(args.file, encoding="utf-8") as fh:
                text = fh.read()
        except OSError as e:
            print(f"error: cannot read {args.file}: {e}", file=sys.stderr)
            return 2
    else:
        text = sys.stdin.read()

    try:
        graph = parse_graph(text)
    except GraphError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if not graph.nodes:
        print("error: no nodes in input", file=sys.stderr)
        return 2

    result = topo_sort(graph)

    if result.cycle is not None:
        print("error: graph has a cycle:", file=sys.stderr)
        print("  " + " -> ".join(result.cycle), file=sys.stderr)
        return 1

    order = result.order or []
    if args.reverse:
        order = list(reversed(order))

    for i, node in enumerate(order, 1):
        if args.numbered:
            print(f"{i:>3}. {node}")
        else:
            print(node)
    return 0
