"""Identity aliases for a fresh store: Kidoomi has no platform-corrupted SKUs (yet), so both maps are empty and every SKU
passes through unchanged. The interface matches the real module (YRA/GTV carry CSV-driven maps + probe_sku_rounding.py);
the moment Kidoomi ever grows a mangled SKU, port the real module and its probe.
"""

# The six trailing-space SKUs found 2026-12-05 (orphan zeroing: GET finds them, a PUT/DELETE with the
# stripped spelling answers "SKU does not exist"). The platform holds them WITH the trailing space.
_PAIRS = (
    ("1234569877264", "1234569877264 "),
    ("1234598762869", "1234598762869 "),
    ("123459876603", "123459876603 "),
    ("4908035470071", "4908035470071 "),
    ("5060469988566", "5060469988566 "),
    ("506052301978", "506052301978 "),
)
TO_ONBUY = {true: platform for true, platform in _PAIRS}
TO_TRUE = {platform: true for true, platform in _PAIRS}


def to_onbuy(sku):
    return TO_ONBUY.get(sku, sku)


def to_true(sku):
    return TO_TRUE.get(sku, sku)
