# topo-sort-cli (`toposort`)

Topologically sort a dependency graph — prerequisites first — and, when the
graph can't be ordered, **tell you exactly which nodes form the cycle**.
Python, standard library only, no dependencies.

```
$ toposort examples/build.deps
fetch-deps
compile
build
docs
test
deploy
release

$ toposort examples/cycle.deps
error: graph has a cycle:
  auth -> db -> cache -> auth
$ echo $?
1
```

## Input format

One declaration per line. `A: B C` means **A depends on B and C** (B and C
come first). `#` comments and blank lines are ignored. A node may appear only
as a dependency.

```
deploy: build test
build: compile
test: compile
compile:
```

## Run

No live demo — it's a CLI.

```sh
python3 main.py examples/build.deps
python3 -m pytest          # 21 tests
cat deps.txt | python3 main.py     # reads stdin
```

Or via Docker (alpine, non-root):

```sh
docker build -t toposort .
docker run --rm -i toposort < examples/build.deps
```

Flags: `--reverse` (dependents first), `--numbered` (1-based positions).

## Two hinges

### 1. Kahn's algorithm with deterministic output

Topological sort via in-degree counting: start from nodes with no
prerequisites, emit them, decrement their dependents' in-degrees, repeat. A
**min-heap** of ready nodes makes the output stable (lexicographic) instead of
arbitrary:

```python
indeg = g.indegrees()
ready = [n for n, d in indeg.items() if d == 0]
heapq.heapify(ready)
order = []
while ready:
    n = heapq.heappop(ready)          # smallest ready node → stable order
    order.append(n)
    for v in sorted(g.adj[n]):
        indeg[v] -= 1
        if indeg[v] == 0:
            heapq.heappush(ready, v)
```

If `len(order) != len(nodes)`, some nodes never reached in-degree 0 — there's
a cycle.

### 2. Reporting the actual cycle, not just "there is one"

Kahn tells you a cycle *exists*; it doesn't tell you *where*. A second pass —
DFS with white/gray/black coloring — extracts a concrete cycle: hitting a
**gray** node (one still on the recursion stack) means a back-edge, and the
stack slice from that node is the cycle:

```python
def dfs(u):
    color[u] = GRAY
    stack.append(u)
    for v in sorted(g.adj[u]):
        if color[v] == GRAY:                 # back-edge → cycle found
            return stack[stack.index(v):] + [v]
        if color[v] == WHITE:
            found = dfs(v)
            if found: return found
    stack.pop(); color[u] = BLACK
```

So you get `auth -> db -> cache -> auth`, an actionable message, instead of a
bare "cycle detected."

## Architecture

```
src/graph.py — parse, Kahn's topo sort, DFS cycle extraction (stdlib only)
src/cli.py   — argparse CLI, file/stdin, exit codes
main.py      — entry point
```

21 tests in `tests/` (`pytest`): parsing, ordering validity, deterministic
tie-breaking, self-loops, 2- and 3-node cycles, and cycles hidden behind
acyclic tails.

## License

MIT

<!-- sen-publish:links -->
## Links

- 📝 記事: https://qiita.com/sen-ltd/items/5a81e07cab58560e2b51
- 📝 dev.to: https://dev.to/sendotltd/a-topological-sort-cli-in-python-kahns-algorithm-and-a-dfs-that-names-the-cycle-3f1d
<!-- /sen-publish:links -->
