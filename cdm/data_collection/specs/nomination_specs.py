from cdm.data_collection.endpoint_registry import (
    EndpointSpec,
    ParamLocation,
    ParamSpec,
    get_spec,
    register_specs,
)
from cdm.models.other_models import Nomination, NominationListItem

list_spec = EndpointSpec(
    name="nomination_list",
    path_template="/nomination",
    param_specs=[],
    data_key="nominations",
    response_model=NominationListItem,
)

item_spec = EndpointSpec(
    name="nomination_item",
    path_template="/nomination/{path_tail}",
    param_specs=[
        # Only the URL names the part of a split nomination, as in 111/64-3.
        ParamSpec(
            name="path_tail",
            location=ParamLocation.PATH,
            required=True,
            extract_from_url_segment="nomination",
        ),
    ],
    data_key=None,
    unwrap_key="nomination",
    response_model=Nomination,
)

register_specs(list_spec, item_spec)

NOMINATION_LIST_SPEC = get_spec("nomination_list")
NOMINATION_ITEM_SPEC = get_spec("nomination_item")

__all__ = ["NOMINATION_ITEM_SPEC", "NOMINATION_LIST_SPEC"]
