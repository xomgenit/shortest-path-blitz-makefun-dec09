import os
from heapq import heappop, heappush

# Shortest Path Blitz solver: reads /input/<id>.in, writes /output/<id>.out
# with the exact shortest directed distance per query, or -1 if unreachable.
#
# Edges and heap keys are packed into single ints (weight/distance shifted
# left 15 bits, node id in the low 15 bits; N <= 25000 < 32768), so the
# Dijkstra inner loop touches plain ints instead of tuples. Queries are
# grouped by source, one search per distinct source, stopping as soon as
# every distinct target of that source is settled. Distances live in one
# shared list reset through the touched-node list, so many-source cases
# never pay for a fresh N-sized list per source. When every edge weight
# is small, a circular Dial bucket queue replaces the heap.
INF = 1 << 62
MASK = 32767


def solve(data):
    nums = list(map(int, data.split()))
    n, m, q = nums[0], nums[1], nums[2]
    answers = [-1] * q
    if m == 0:
        idx = 3
        for i in range(q):
            if nums[idx] == nums[idx + 1]:
                answers[i] = 0
            idx += 2
        return answers
    adj = [[] for _ in range(n)]
    end = 3 + 3 * m
    weights = nums[5:end:3]
    maxw = max(weights)
    for u, v, w in zip(nums[3:end:3], nums[4:end:3], weights):
        adj[u].append((w << 15) | v)
    groups = {}
    for s, t, i in zip(nums[end::2], nums[end + 1::2], range(q)):
        packed = (t << 16) | i
        bucket = groups.get(s)
        if bucket is None:
            groups[s] = [packed]
        else:
            bucket.append(packed)
    del nums
    is_target = bytearray(n)
    dial = maxw <= 64
    # Fresh distance lists win when there are few sources; the touched
    # reset wins when many sources each reach only a small part.
    fresh = len(groups) * n <= 300000
    dist = [INF] * n
    for source, queries in groups.items():
        targets = []
        remaining = 0
        for packed in queries:
            t = packed >> 16
            if not is_target[t]:
                is_target[t] = 1
                targets.append(t)
                remaining += 1
        if is_target[source]:
            is_target[source] = 0
            remaining -= 1
        if fresh:
            dist = [INF] * n
            touched = None
        else:
            touched = [source]
        dist[source] = 0
        if remaining:
            if dial:
                search_dial(adj, dist, is_target, source, remaining,
                            maxw, touched)
            else:
                search_heap(adj, dist, is_target, source, remaining,
                            touched)
        for packed in queries:
            d = dist[packed >> 16]
            if d != INF:
                answers[packed & 65535] = d
        if touched is not None:
            for v in touched:
                dist[v] = INF
        for t in targets:
            is_target[t] = 0
    return answers


def search_heap(adj, dist, is_target, source, remaining, touched):
    heap = [source]
    pop = heappop
    push = heappush
    if touched is None:
        while heap:
            key = pop(heap)
            u = key & MASK
            d = key >> 15
            if d != dist[u]:
                continue
            if is_target[u]:
                remaining -= 1
                if not remaining:
                    return
            for e in adj[u]:
                v = e & MASK
                nd = d + (e >> 15)
                if nd < dist[v]:
                    dist[v] = nd
                    push(heap, (nd << 15) | v)
        return
    while heap:
        key = pop(heap)
        u = key & MASK
        d = key >> 15
        if d != dist[u]:
            continue
        if is_target[u]:
            remaining -= 1
            if not remaining:
                return
        for e in adj[u]:
            v = e & MASK
            nd = d + (e >> 15)
            if nd < dist[v]:
                if dist[v] == INF:
                    touched.append(v)
                dist[v] = nd
                push(heap, (nd << 15) | v)


def search_dial(adj, dist, is_target, source, remaining, maxw, touched):
    # Circular bucket queue: every queued distance lies in
    # [cur, cur + maxw], so a power-of-two ring larger than maxw holds
    # them without collision and empty-bucket scans stay short.
    size = 1
    while size <= maxw:
        size <<= 1
    ring = size - 1
    buckets = [[] for _ in range(size)]
    buckets[0].append(source)
    pending = 1
    cur = 0
    bi = 0
    while pending:
        bucket = buckets[bi]
        if not bucket:
            cur += 1
            bi = (bi + 1) & ring
            continue
        u = bucket.pop()
        pending -= 1
        if dist[u] != cur:
            continue
        if is_target[u]:
            remaining -= 1
            if not remaining:
                return
        for e in adj[u]:
            v = e & MASK
            nd = cur + (e >> 15)
            if nd < dist[v]:
                if dist[v] == INF and touched is not None:
                    touched.append(v)
                dist[v] = nd
                buckets[nd & ring].append(v)
                pending += 1


def main():
    name = [n for n in os.listdir('/input') if n.endswith('.in')][0]
    with open('/input/' + name, 'rb') as handle:
        data = handle.read()
    out = '\n'.join(map(str, solve(data))) + '\n'
    with open('/output/' + name[:-3] + '.out', 'w') as handle:
        handle.write(out)


main()
