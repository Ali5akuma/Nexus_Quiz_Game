"""Purposeful Data Structures and Algorithms powering the quiz platform.

Every structure here mirrors and extends the original C++ implementation
(`dsa code.cpp.txt`) with real runtime responsibilities:
1. DoublyLinkedList: Bidirectional quiz question traversal & dynamic reordering.
2. UndoStack: LIFO navigation & answer state history (prevents score farming).
3. HashTable: Separate-chaining O(1) average lookup for questions & users.
4. PriorityQueue: Min/Max binary heap for ranked matchmaking & adaptive challenge selection.
5. SocialGraph: Adjacency-list graph with BFS shortest path & friend-of-friend recommendations.
6. Algorithms: Fisher-Yates shuffle, MergeSort (stable leaderboard sorting),
   Binary Search (sorted ID/prefix lookup), and Jaccard similarity duplicate detection.
"""

from __future__ import annotations

import random
import re
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Generic, TypeVar

T = TypeVar("T")


# ---------------------------------------------------------------------------
# 1. Doubly Linked List (Preserved & enhanced from dsa code.cpp.txt)
# ---------------------------------------------------------------------------

@dataclass
class DLLNode(Generic[T]):
    data: T
    prev: DLLNode[T] | None = None
    next: DLLNode[T] | None = None


class DoublyLinkedList(Generic[T]):
    """Bidirectional doubly linked list for quiz question navigation."""

    def __init__(self) -> None:
        self.head: DLLNode[T] | None = None
        self.tail: DLLNode[T] | None = None
        self.count: int = 0

    def append(self, item: T) -> DLLNode[T]:
        node = DLLNode(data=item, prev=self.tail, next=None)
        if self.head is None:
            self.head = self.tail = node
        else:
            assert self.tail is not None
            self.tail.next = node
            self.tail = node
        self.count += 1
        return node

    def get_at(self, index: int) -> DLLNode[T] | None:
        if index < 0 or index >= self.count:
            return None
        # Choose shorter traversal direction (head->forward or tail->backward)
        if index <= self.count // 2:
            curr = self.head
            for _ in range(index):
                curr = curr.next if curr else None
            return curr
        curr = self.tail
        for _ in range(self.count - 1 - index):
            curr = curr.prev if curr else None
        return curr

    def move_to_end(self, index: int) -> bool:
        """Used by Skip lifeline to defer a question or inspect traversal."""
        node = self.get_at(index)
        if node is None or node is self.tail:
            return False
        if node.prev:
            node.prev.next = node.next
        else:
            self.head = node.next
        if node.next:
            node.next.prev = node.prev
        node.prev = self.tail
        node.next = None
        if self.tail:
            self.tail.next = node
        self.tail = node
        return True

    def to_list(self) -> list[T]:
        result: list[T] = []
        curr = self.head
        while curr is not None:
            result.append(curr.data)
            curr = curr.next
        return result

    def __len__(self) -> int:
        return self.count


# ---------------------------------------------------------------------------
# 2. Stack (Preserved & enhanced from dsa code.cpp.txt for Undo)
# ---------------------------------------------------------------------------

class UndoStack(Generic[T]):
    """LIFO stack tracking question navigation & answer snapshots."""

    def __init__(self, max_depth: int = 100) -> None:
        self._items: list[T] = []
        self._max_depth = max_depth

    def push(self, state: T) -> None:
        if len(self._items) >= self._max_depth:
            self._items.pop(0)
        self._items.append(state)

    def pop(self) -> T | None:
        if not self._items:
            return None
        return self._items.pop()

    def peek(self) -> T | None:
        return self._items[-1] if self._items else None

    def is_empty(self) -> bool:
        return len(self._items) == 0

    def size(self) -> int:
        return len(self._items)

    def to_list(self) -> list[T]:
        return list(self._items)


# ---------------------------------------------------------------------------
# 3. Hash Table (Separate Chaining for O(1) average lookup)
# ---------------------------------------------------------------------------

class HashTable(Generic[T]):
    """Custom hash table with separate chaining and dynamic rehashing."""

    def __init__(self, initial_capacity: int = 32) -> None:
        self._capacity = max(8, initial_capacity)
        self._buckets: list[list[tuple[str, T]]] = [[] for _ in range(self._capacity)]
        self._size = 0

    def _hash(self, key: str) -> int:
        # Polynomial rolling hash (FNV-1a style) for deterministic bucket indexing
        h = 2166136261
        for ch in key:
            h ^= ord(ch)
            h = (h * 16777619) & 0xFFFFFFFF
        return h % self._capacity

    def _rehash(self) -> None:
        old_buckets = self._buckets
        self._capacity *= 2
        self._buckets = [[] for _ in range(self._capacity)]
        self._size = 0
        for bucket in old_buckets:
            for k, v in bucket:
                self.put(k, v)

    def put(self, key: str, value: T) -> None:
        if self._size / self._capacity > 0.75:
            self._rehash()
        idx = self._hash(key)
        bucket = self._buckets[idx]
        for i, (existing_k, _) in enumerate(bucket):
            if existing_k == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1

    def get(self, key: str, default: T | None = None) -> T | None:
        idx = self._hash(key)
        for existing_k, val in self._buckets[idx]:
            if existing_k == key:
                return val
        return default

    def delete(self, key: str) -> bool:
        idx = self._hash(key)
        bucket = self._buckets[idx]
        for i, (existing_k, _) in enumerate(bucket):
            if existing_k == key:
                bucket.pop(i)
                self._size -= 1
                return True
        return False

    def stats(self) -> dict[str, Any]:
        non_empty = sum(1 for b in self._buckets if b)
        max_chain = max((len(b) for b in self._buckets), default=0)
        return {
            "size": self._size,
            "capacity": self._capacity,
            "load_factor": round(self._size / self._capacity, 3),
            "non_empty_buckets": non_empty,
            "max_chain_length": max_chain,
        }


# ---------------------------------------------------------------------------
# 4. Priority Queue (Binary Heap for matchmaking & challenge prioritization)
# ---------------------------------------------------------------------------

class PriorityQueue(Generic[T]):
    """Binary heap supporting min-heap or max-heap priority ordering."""

    def __init__(self, max_heap: bool = False) -> None:
        self._heap: list[tuple[float, int, T]] = []
        self._counter = 0
        self._sign = -1.0 if max_heap else 1.0

    def push(self, priority: float, item: T) -> None:
        self._counter += 1
        entry = (self._sign * priority, self._counter, item)
        self._heap.append(entry)
        self._sift_up(len(self._heap) - 1)

    def pop(self) -> tuple[float, T] | None:
        if not self._heap:
            return None
        top = self._heap[0]
        last = self._heap.pop()
        if self._heap:
            self._heap[0] = last
            self._sift_down(0)
        return (self._sign * top[0], top[2])

    def peek(self) -> tuple[float, T] | None:
        if not self._heap:
            return None
        top = self._heap[0]
        return (self._sign * top[0], top[2])

    def _sift_up(self, idx: int) -> None:
        while idx > 0:
            parent = (idx - 1) // 2
            if self._heap[idx] < self._heap[parent]:
                self._heap[idx], self._heap[parent] = self._heap[parent], self._heap[idx]
                idx = parent
            else:
                break

    def _sift_down(self, idx: int) -> None:
        n = len(self._heap)
        while True:
            smallest = idx
            left = 2 * idx + 1
            right = 2 * idx + 2
            if left < n and self._heap[left] < self._heap[smallest]:
                smallest = left
            if right < n and self._heap[right] < self._heap[smallest]:
                smallest = right
            if smallest != idx:
                self._heap[idx], self._heap[smallest] = self._heap[smallest], self._heap[idx]
                idx = smallest
            else:
                break

    def __len__(self) -> int:
        return len(self._heap)


# ---------------------------------------------------------------------------
# 5. Graph (Adjacency List for Friends Network & Social Recommendations)
# ---------------------------------------------------------------------------

class SocialGraph:
    """Undirected adjacency-list graph for user friend networks."""

    def __init__(self) -> None:
        self.adj: dict[int, set[int]] = {}

    def add_user(self, user_id: int) -> None:
        if user_id not in self.adj:
            self.adj[user_id] = set()

    def add_friendship(self, u: int, v: int) -> None:
        self.add_user(u)
        self.add_user(v)
        if u != v:
            self.adj[u].add(v)
            self.adj[v].add(u)

    def bfs_shortest_path(self, start: int, target: int) -> list[int]:
        """Find shortest connection chain between two players using BFS."""
        if start not in self.adj or target not in self.adj:
            return []
        if start == target:
            return [start]
        visited = {start}
        parent: dict[int, int | None] = {start: None}
        queue = deque([start])
        while queue:
            curr = queue.popleft()
            for nbr in self.adj.get(curr, ()):
                if nbr not in visited:
                    visited.add(nbr)
                    parent[nbr] = curr
                    if nbr == target:
                        path: list[int] = []
                        node: int | None = target
                        while node is not None:
                            path.append(node)
                            node = parent[node]
                        path.reverse()
                        return path
                    queue.append(nbr)
        return []

    def recommend_friends(self, user_id: int, limit: int = 5) -> list[tuple[int, int]]:
        """Recommend friends-of-friends ranked by mutual connection count."""
        direct = self.adj.get(user_id, set())
        mutual_counts: dict[int, int] = {}
        for friend in direct:
            for fof in self.adj.get(friend, set()):
                if fof != user_id and fof not in direct:
                    mutual_counts[fof] = mutual_counts.get(fof, 0) + 1
        pq: PriorityQueue[int] = PriorityQueue(max_heap=True)
        for candidate, count in mutual_counts.items():
            pq.push(float(count), candidate)
        recommendations: list[tuple[int, int]] = []
        while len(pq) > 0 and len(recommendations) < limit:
            popped = pq.pop()
            if popped:
                score, cid = popped
                recommendations.append((cid, int(score)))
        return recommendations

    def connected_component_size(self, user_id: int) -> int:
        if user_id not in self.adj:
            return 0
        visited = {user_id}
        q = deque([user_id])
        while q:
            curr = q.popleft()
            for nbr in self.adj.get(curr, ()):
                if nbr not in visited:
                    visited.add(nbr)
                    q.append(nbr)
        return len(visited)


# ---------------------------------------------------------------------------
# 6. Algorithms: Fisher-Yates, MergeSort, Binary Search, Duplicate Detection
# ---------------------------------------------------------------------------

def fisher_yates_shuffle(items: list[T], rng: random.Random | None = None) -> list[T]:
    """In-place unbiased O(n) Fisher-Yates shuffle on a copy of items."""
    arr = list(items)
    r = rng or random
    for i in range(len(arr) - 1, 0, -1):
        j = r.randint(0, i)
        arr[i], arr[j] = arr[j], arr[i]
    return arr


def merge_sort(items: list[T], key: Callable[[T], Any], reverse: bool = False) -> list[T]:
    """Stable O(n log n) Merge Sort used for leaderboard & question ranking."""
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid], key=key, reverse=reverse)
    right = merge_sort(items[mid:], key=key, reverse=reverse)
    merged: list[T] = []
    i = j = 0
    while i < len(left) and j < len(right):
        lk = key(left[i])
        rk = key(right[j])
        take_left = (lk >= rk) if reverse else (lk <= rk)
        if take_left:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def binary_search_by_id(sorted_items: list[dict[str, Any]], target_id: int, id_field: str = "id") -> dict[str, Any] | None:
    """O(log n) Binary Search on an ascending ID-sorted collection."""
    low = 0
    high = len(sorted_items) - 1
    while low <= high:
        mid = (low + high) // 2
        mid_val = int(sorted_items[mid][id_field])
        if mid_val == target_id:
            return sorted_items[mid]
        if mid_val < target_id:
            low = mid + 1
        else:
            high = mid - 1
    return None


def tokenize_text(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def is_duplicate_question(candidate_text: str, existing_texts: list[str], threshold: float = 0.72) -> bool:
    """Detect duplicate or near-duplicate questions using Jaccard token similarity."""
    cand_tokens = tokenize_text(candidate_text)
    if not cand_tokens:
        return True
    norm_cand = " ".join(sorted(cand_tokens))
    for existing in existing_texts:
        ex_tokens = tokenize_text(existing)
        if not ex_tokens:
            continue
        if norm_cand == " ".join(sorted(ex_tokens)):
            return True
        intersection = len(cand_tokens & ex_tokens)
        union = len(cand_tokens | ex_tokens)
        if union > 0 and (intersection / union) >= threshold:
            return True
    return False
