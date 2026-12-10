from .residual import ResidualArc, ResidualNetwork


def _find_path(
    network: ResidualNetwork, source: int, sink: int
) -> list[ResidualArc] | None:
    """Find a residual path between distinct terminals in depth-first order."""
    visited = {source}
    path: list[ResidualArc] = []
    stack = [iter(network.available_from(source))]

    while stack:
        arc = next(stack[-1], None)
        if arc is None:
            stack.pop()
            if path:
                path.pop()
            continue

        if arc.target in visited:
            continue
        visited.add(arc.target)
        path.append(arc)
        if arc.target == sink:
            return path
        stack.append(iter(network.available_from(arc.target)))

    return None
