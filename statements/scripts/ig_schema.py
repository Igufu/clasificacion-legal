"""Single source of truth for the IG roles and relations the pipeline emits.

build_triples.py, validate_report.py and visualize_triples.py all import
from here, and inception_import/annotation.conf mirrors it by hand.

Roles = Excel columns of sheet "DECRETO 31" that hold *text* (one brat entity
label each). The "(Reference to statement)" columns J and M hold statement
numbers, not text, so they are carried as metadata in the jsonl sidecar and
never become spans.
"""

from collections import namedtuple

Role = namedtuple("Role", "key label column header")

# Order matters: it is the T-id order in the .ann and the display order in
# every report.
ROLES = (
    Role("attribute",                "Attribute",              "E", "Attribute"),
    Role("attribute_property",       "AttributeProperty",      "F", "Attribute Property"),
    Role("deontic",                  "Deontic",                "G", "Deontic"),
    Role("direct_object",            "DirectObject",           "I", "Direct Object (Content)"),
    Role("direct_object_property",   "DirectObjectProperty",   "K", "Direct Object Property"),
    Role("indirect_object",          "IndirectObject",         "L", "Indirect Object (Content)"),
    Role("indirect_object_property", "IndirectObjectProperty", "N", "Indirect Object Property"),
)

# Statement-reference columns: kept in the sidecar only.
REFERENCE_COLUMNS = (
    ("direct_object_ref",   "J", "Direct Object (Reference to statement)"),
    ("indirect_object_ref", "M", "Indirect Object (Reference to statement)"),
)

ROLE_KEYS   = tuple(r.key for r in ROLES)
LABEL_OF    = {r.key: r.label for r in ROLES}
COLUMN_OF   = {r.key: r.column for r in ROLES}
ROLE_OF_LABEL = {r.label: r.key for r in ROLES}
ENTITY_LABELS = tuple(r.label for r in ROLES)

# Binary relations, emitted whenever both endpoints are literal spans of the
# same Excel row. Arg1 -> Arg2 direction is fixed here.
#   core:     who (Attribute) / modality (Deontic) / on what (Direct/Indirect Object)
#   property: a component and the property that qualifies it
RELATIONS = {
    "AttrDeontic":          ("attribute",       "deontic"),
    "AttrObject":           ("attribute",       "direct_object"),
    "DeonticObject":        ("deontic",         "direct_object"),
    "AttrIndObject":        ("attribute",       "indirect_object"),
    "DeonticIndObject":     ("deontic",         "indirect_object"),
    "AttrHasProperty":      ("attribute",       "attribute_property"),
    "ObjectHasProperty":    ("direct_object",   "direct_object_property"),
    "IndObjectHasProperty": ("indirect_object", "indirect_object_property"),
}
RELATION_ARG_LABELS = {
    name: (LABEL_OF[a], LABEL_OF[b]) for name, (a, b) in RELATIONS.items()
}

# A property span whose head is not literal is still emitted, but has no
# HasProperty relation. These map property -> head for that report.
PROPERTY_HEAD = {
    "attribute_property":       "attribute",
    "direct_object_property":   "direct_object",
    "indirect_object_property": "indirect_object",
}

# The "core" used for the row status "complete".
CORE_ROLES = ("attribute", "deontic", "direct_object")
