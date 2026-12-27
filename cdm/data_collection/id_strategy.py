"""Applies an endpoint's ``id_strategy`` to a coerced model instance.

Conservative by design: failures are logged and the instance is returned
unchanged rather than raised.
"""

from __future__ import annotations

import logging

from pydantic import BaseModel

from cdm.data_collection.id_utils import UrlIdParser
from cdm.models.endpoint_spec import EndpointSpec, ReferenceSource

logger = logging.getLogger(__name__)


class IdStrategyApplier:
    """Populates ``reference_id`` on instances."""

    def __init__(self, url_parser: type[UrlIdParser] = UrlIdParser) -> None:
        self._url_parser = url_parser

    def apply[T: BaseModel](self, inst: T, spec: EndpointSpec) -> T:
        """Return ``inst`` with the reference id from ``spec.id_strategy`` applied."""
        strategy = spec.id_strategy
        url = getattr(inst, "url", None)
        if (
            strategy is None
            or strategy.reference_from != ReferenceSource.URL
            or not url
            or getattr(inst, "reference_id", None)
        ):
            return inst
        try:
            reference_id = self._url_parser.parse(str(url))
        except (TypeError, ValueError):
            logger.exception("Failed to parse reference id from url")
            return inst
        return inst.model_copy(update={"reference_id": reference_id})
