"""agent_core/models/chunks.py — the CodeChunk dataclass.

A CodeChunk is a slice of source (one function, class, or module)
handed to the LLM and RAG. Unchanged from the reference build.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CodeChunk:
    file: str
    start_line: int
    end_line: int
    text: str
    kind: str = "function"  # function | class | module

    def to_dict(self) -> dict:
        return {
            "file": self.file,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "text": self.text,
            "kind": self.kind,
        }
