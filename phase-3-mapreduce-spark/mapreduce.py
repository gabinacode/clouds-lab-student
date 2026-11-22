
"""Word-count MapReduce — the primitives you implement, run two ways.

This is the Lecture-5 core: you implement the three MapReduce primitives —
map, shuffle, reduce. They are then executed:

* locally by word_count (provided) — one process, the reference answer; and
* in the cloud by main.py + workflow.yaml — each map task is a Cloud Run
  function invocation, Cloud Storage is the shuffle medium, and Cloud
  Workflows is the job tracker that fans tasks out and retries failures.

Pure Python, no heavy dependencies.
"""

from __future__ import annotations

import re
import zlib

_WORD = re.compile(r"[a-z]+")

# A small stop-word list so counts focus on content words (provided).
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "of", "to", "in", "on", "at", "by", "for",
    "with", "is", "are", "was", "were", "be", "been", "it", "its", "this", "that",
    "these", "those", "as", "i", "you", "he", "she", "we", "they", "not", "no", "do",
}


def tokenize(text: str) -> list[str]:
    """Lower-case, keep alphabetic words of length >= 2, drop stop-words."""
    return [
        w for w in _WORD.findall(text.lower())
        if len(w) >= 2 and w not in STOPWORDS
    ]


def partition(word: str, num_reducers: int) -> int:
    """Which reducer owns word (provided) — Hadoop's Partitioner.

    Every map task must send the same word to the same reducer, or counts
    for that word could be split across two output files.

    zlib.crc32 is stable across processes, unlike Python's built-in hash().
    """
    return zlib.crc32(word.encode("utf-8")) % num_reducers


# --------------------------------------------------------------------------- #
# The three MapReduce primitives
# --------------------------------------------------------------------------- #

def map_wc(text: str) -> list[tuple[str, int]]:
    """MAP: emit a (word, 1) pair for every token in one document."""
    return [(word, 1) for word in tokenize(text)]


def shuffle(pairs: list[tuple[str, int]]) -> dict[str, list[int]]:
    """SHUFFLE: group mapped pairs by key -> {word: [1, 1, ...]}."""
    grouped = {}

    for word, value in pairs:
        grouped.setdefault(word, []).append(value)

    return grouped


def reduce_wc(grouped: dict[str, list[int]]) -> dict[str, int]:
    """REDUCE: sum each key's values -> {word: count}."""
    return {
        word: sum(values)
        for word, values in grouped.items()
    }


# --------------------------------------------------------------------------- #
# Local reference runner (provided)
# --------------------------------------------------------------------------- #

def word_count(documents: list[tuple[int, str]]) -> dict[str, int]:
    """Full MapReduce word count over [(doc_id, text), ...] in one process.

    Map every document, shuffle all the pairs, and reduce.
    This is the reference answer the cloud job is checked against.
    """
    pairs = [
        pair
        for _, text in documents
        for pair in map_wc(text)
    ]

    return reduce_wc(shuffle(pairs))
