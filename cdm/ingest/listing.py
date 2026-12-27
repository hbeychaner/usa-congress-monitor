"""Plans which lists to read, and knows when a resource's list is complete.

Congress.gov does not keep a stable order between the pages of a long list: one
pass repeats some records and leaves others out. Short lists lose fewer, and a
pass with another page size moves the page borders, so it finds what was missed.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field

from pydantic import BaseModel


@dataclass(frozen=True)
class ListScope:
    """One list endpoint; without a Congress it covers the whole resource."""

    url: str
    congress: int | None = None


@dataclass(frozen=True)
class ListPass:
    """One reading of a scope from start to end."""

    scope: ListScope
    page_size: int
    is_repeat: bool = False

    @property
    def file_label(self) -> str:
        """Suffix that keeps the resume files of every pass apart."""
        labels = []
        if self.scope.congress is not None:
            labels.append(str(self.scope.congress))
        if self.is_repeat:
            labels.append(f"by{self.page_size}")
        return "".join(f"-{label}" for label in labels)


@dataclass
class ListCoverage:
    """Distinct records read so far, and how many the source has beyond them."""

    models: list[BaseModel] = field(default_factory=list)
    keys: set[str] = field(default_factory=set)
    # A record can appear in several scopes, so each one is counted by itself.
    scope_keys: set[str] = field(default_factory=set)
    missing: int = 0

    def add(self, model: BaseModel, key: str | None) -> bool:
        """Keep a record unless it was read before."""
        if key is not None:
            self.scope_keys.add(key)
            if key in self.keys:
                return False
            self.keys.add(key)
        self.models.append(model)
        return True

    def start_scope(self, *, everything: bool = False) -> None:
        """Count a new scope, or the whole resource with what is already known."""
        self.scope_keys = set(self.keys) if everything else set()


class PassPlanner:
    """Repeats a scope with other page sizes until its records are all there."""

    MAX_PASSES = 6
    # Stop when this many passes in a row bring nothing new.
    MAX_IDLE_PASSES = 2
    PAGE_SIZE_STEP = 0.08

    def __init__(self, page_size: int) -> None:
        self._page_size = page_size

    def page_sizes(self) -> Iterator[int]:
        """The configured size first, then smaller ones."""
        sizes = (
            max(1, round(self._page_size * (1 - self.PAGE_SIZE_STEP * step)))
            for step in range(self.MAX_PASSES)
        )
        yield from dict.fromkeys(sizes)

    @staticmethod
    def is_complete(found: int, total: int) -> bool:
        """Whether every record of the stated total was found."""
        return total > 0 and found >= total
