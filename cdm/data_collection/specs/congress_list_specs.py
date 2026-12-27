from cdm.data_collection.endpoint_registry import (
    EndpointSpec,
    ParamLocation,
    ParamSpec,
    get_spec,
    register_spec,
)

# First Congress in the Congress.gov list of each resource that also exists as
# /<root>/{congress}.
FIRST_LISTED_CONGRESS: dict[str, int] = {
    "amendment": 97,
    "committee_meeting": 112,
    "committee_print": 94,
    "committee_report": 103,
    "hearing": 104,
    "house_communication": 114,
    "house_vote": 117,
    "nomination": 97,
    "senate_communication": 96,
    "treaty": 81,
}


def _by_congress(base: EndpointSpec) -> EndpointSpec:
    fields = {name: getattr(base, name) for name in type(base).model_fields}
    fields["name"] = f"{base.name}_by_congress"
    fields["path_template"] = f"{base.path_template}/{{congress}}"
    fields["param_specs"] = [
        ParamSpec(
            name="congress",
            location=ParamLocation.PATH,
            required=True,
            source_field="congress",
        ),
        *base.param_specs,
    ]
    return EndpointSpec(**fields)


for _resource in FIRST_LISTED_CONGRESS:
    register_spec(_by_congress(get_spec(f"{_resource}_list")))
