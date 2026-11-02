# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Close the removed neck at its original skinned suit boundary."""
from collections import defaultdict
import numpy as np


def build_cover(node, body, neck, close_open=False):
    vertices = node['vertices']
    keys = [tuple(round(c, 6) for c in vertex[:3]) for vertex in vertices]
    body_edges = defaultdict(list)
    neck_edges = set()
    for indices, destination in ((body, body_edges), (neck, neck_edges)):
        for offset in range(0, len(indices), 3):
            face = indices[offset:offset + 3]
            for a, b in zip(face, face[1:] + face[:1]):
                edge = tuple(sorted((keys[a], keys[b])))
                if destination is body_edges:
                    destination[edge].append((a, b))
                else:
                    destination.add(edge)
    boundary = set(body_edges) & neck_edges
    if close_open and not boundary:
        # Segmented/robot models can have independent, already closed parts.
        result = dict(node)
        result['vertices'], result['indices'] = [], []
        return result
    assert boundary, 'No neck opening found'
    adjacent = defaultdict(list)
    source_vertex = {}
    for edge in boundary:
        assert len(body_edges[edge]) == 1, 'Non-manifold neck boundary'
        a, b = body_edges[edge][0]
        adjacent[keys[a]].append(keys[b])
        adjacent[keys[b]].append(keys[a])
        source_vertex.setdefault(keys[a], a)
        source_vertex.setdefault(keys[b], b)
    if close_open:
        # Open jackets can end the cut at two original mesh borders. Close
        # each connected chain with a chord instead of bridging other layers.
        visited = set()
        for key in list(adjacent):
            if key in visited:
                continue
            stack, component = [key], set()
            while stack:
                current = stack.pop()
                if current in component:
                    continue
                component.add(current); stack.extend(adjacent[current])
            visited.update(component)
            ends = sorted(p for p in component if len(adjacent[p]) == 1)
            if len(ends) == 2:
                a, b = ends
                edge = tuple(sorted((a, b)))
                adjacent[a].append(b); adjacent[b].append(a)
                boundary.add(edge)
                body_edges[edge] = [(source_vertex[a], source_vertex[b])]
    assert all(len(neighbors) == 2 for neighbors in adjacent.values()), 'Open neck boundary'

    remaining = set(boundary)
    cover_vertices, cover_indices = [], []
    while remaining:
        edge = min(remaining)
        a, b = body_edges[edge][0]
        # Reverse the body's boundary winding to close it consistently.
        start, previous, current = keys[b], keys[b], keys[a]
        ring = [start]
        remaining.remove(edge)
        while current != start:
            ring.append(current)
            following = next(p for p in adjacent[current] if p != previous)
            remaining.remove(tuple(sorted((current, following))))
            previous, current = current, following
        assert len(ring) >= 3
        samples = [vertices[source_vertex[key]] for key in ring]
        first = len(cover_vertices)
        cover_vertices.extend(list(vertex) for vertex in samples)
        center = np.mean(np.array(samples), axis=0).tolist()
        center[3:6] = [0, 1, 0]
        influences = defaultdict(float)
        for vertex in samples:
            for joint, weight in zip(vertex[15:19], vertex[11:15]):
                if weight > 0:
                    influences[int(joint)] += weight / len(samples)
        if close_open and len(influences) > 4:
            influences = dict(sorted(influences.items(), key=lambda item: -item[1])[:4])
        assert len(influences) <= 4, 'Neck cover exceeds source skin influence count'
        center[11:19] = [0] * 8
        total = sum(influences.values())
        for slot, (joint, weight) in enumerate(sorted(influences.items())):
            center[11 + slot] = weight / total
            center[15 + slot] = joint
        center_index = len(cover_vertices)
        cover_vertices.append(center)
        for index in range(len(ring)):
            cover_indices.extend((first + index, first + (index + 1) % len(ring), center_index))
    result = dict(node)
    result['vertices'], result['indices'] = cover_vertices, cover_indices
    return result
