"""Print how complete the stored records are. Only reads."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pydantic import TypeAdapter

from cdm.config import get_config
from cdm.container import Container
from cdm.contracts.api import (
    CoverageState,
    FieldCoverage,
    IndexCoverage,
)


class CoverageTable:
    """Plain text that also reads well in an issue."""

    _HEADER = f"  {'Field':24}{'Present':>11}{'None':>11}{'Missing':>11}{'Unconfirmed':>13}"

    def __init__(self, congress: int | None) -> None:
        self._congress = congress

    def render(self, item: IndexCoverage) -> str:
        if item.state is not CoverageState.MEASURED:
            detail = item.error or f"{item.records:,} records"
            return f"{item.title}: {item.state.value.replace('_', ' ')} ({detail})"
        records, fields = item.records, item.fields
        if self._congress is not None:
            found = next(
                (c for c in item.congresses if c.congress == self._congress), None
            )
            if found is None:
                return f"{item.title}: no records by Congress {self._congress}"
            records, fields = found.records, found.fields
        facts = [f"{records:,} records"]
        if self._congress is None and item.first_congress is not None:
            facts.append(f"Congress {item.first_congress} to {item.last_congress}")
        if self._congress is None and item.updated_at:
            facts.append(f"newest update {item.updated_at[:10]}")
        return "\n".join(
            [f"{item.title}: {', '.join(facts)}", self._HEADER, *map(self._row, fields)]
        )

    @staticmethod
    def _row(field: FieldCoverage) -> str:
        return (
            f"  {field.title:24}{field.present:>11,}{field.none_at_source:>11,}"
            f"{field.missing:>11,}{field.unconfirmed:>13,}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--resource", help="only this resource, such as bill or hearing")
    parser.add_argument("--congress", type=int, help="only records of this Congress")
    args = parser.parse_args()
    container = Container(get_config())
    service = container.coverage_service
    if args.resource:
        entry = container.coverage_catalog.named(args.resource)
        if entry is None:
            parser.error(f"unknown resource: {args.resource}")
        indexes = [service.measure(entry)]
    else:
        indexes = service.report().indexes
    if args.json:
        print(TypeAdapter(list[IndexCoverage]).dump_json(indexes, indent=2).decode())
        return
    table = CoverageTable(args.congress)
    print("\n\n".join(table.render(item) for item in indexes))


if __name__ == "__main__":
    main()
