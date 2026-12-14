"""Chunking and BM25 search over a folder of Markdown files (no external dependencies)."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

TOKEN = re.compile(r"\w+", re.UNICODE)
HEADING = re.compile(r"^#{1,6}\s+(.*)$")


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN.findall(text)]


@dataclass
class Chunk:
    path: str
    heading: str
    start_line: int
    text: str


def chunk_markdown(path: str, text: str, max_lines: int = 60) -> list[Chunk]:
    chunks, heading, start, buf = [], "", 1, []
    for i, line in enumerate(text.splitlines(), 1):
        m = HEADING.match(line)
        if (m or len(buf) >= max_lines) and buf:
            chunks.append(Chunk(path, heading, start, "\n".join(buf)))
            buf, start = [], i
        if m:
            heading = m.group(1).strip()
        buf.append(line)
    if buf:
        chunks.append(Chunk(path, heading, start, "\n".join(buf)))
    return chunks


class DocsIndex:
    def __init__(self, root: str | Path, k1: float = 1.5, b: float = 0.75):
        self.root = Path(root).resolve()
        self.k1, self.b = k1, b
        self.reload()

    def reload(self) -> None:
        self.chunks: list[Chunk] = []
        for p in sorted(self.root.rglob("*.md")):
            rel = str(p.relative_to(self.root))
            self.chunks += chunk_markdown(rel, p.read_text(encoding="utf-8", errors="replace"))
        self.tfs = [Counter(tokenize(c.heading + " " + c.text)) for c in self.chunks]
        self.lengths = [sum(tf.values()) for tf in self.tfs]
        self.avg_len = sum(self.lengths) / max(len(self.lengths), 1)
        df = Counter(t for tf in self.tfs for t in tf)
        n = len(self.chunks)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, k: int = 5) -> list[dict]:
        terms = tokenize(query)
        scored = []
        for i, tf in enumerate(self.tfs):
            score = 0.0
            for t in terms:
                if t in tf:
                    f = tf[t]
                    norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / self.avg_len)
                    score += self.idf[t] * f * (self.k1 + 1) / (f + norm)
            if score > 0:
                scored.append((score, i))
        scored.sort(reverse=True)
        out = []
        for score, i in scored[:k]:
            c = self.chunks[i]
            out.append(
                {
                    "path": c.path,
                    "heading": c.heading,
                    "line": c.start_line,
                    "score": round(score, 3),
                    "snippet": c.text[:600],
                }
            )
        return out

    def safe_path(self, rel: str) -> Path:
        p = (self.root / rel).resolve()
        if not p.is_relative_to(self.root) or p.suffix != ".md" or not p.is_file():
            raise ValueError(f"'{rel}' is not a document of this collection")
        return p

    def read(self, rel: str, start_line: int = 1, max_lines: int = 200) -> str:
        lines = self.safe_path(rel).read_text(encoding="utf-8").splitlines()
        start = max(start_line, 1)
        part = lines[start - 1 : start - 1 + max_lines]
        footer = (
            f"\n[... {len(lines) - (start - 1 + len(part))} more lines]"
            if start - 1 + len(part) < len(lines)
            else ""
        )
        return "\n".join(f"{start + i}: {ln}" for i, ln in enumerate(part)) + footer

    def list(self) -> list[str]:
        return sorted({c.path for c in self.chunks})
