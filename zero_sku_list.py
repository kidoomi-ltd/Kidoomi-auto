"""Take the stock off the SKUs NAMED in a committed list file - in ONE batched PUT (user 2026-12-05: orphan
listings go out of stock until their supplier links are added to the sheet).

zero_listings.py reads and confirms each SKU on its own (3 calls per SKU - fine for a handful, ~290 calls for
96 orphans = more than OnBuy's hourly quota). This tool trusts the list instead: each line is  sku|price
(the listing's own price from the orphan scan - a by-SKU PUT needs a price; the price is sent back unchanged,
only stock goes to 0) and the whole list goes up in batches of 500, exactly as the drift sweep pushes.

SKU spellings are sent EXACTLY as listed (orphan scans print the live platform spelling), bypassing the
sku_aliases translation on purpose. protected_skus.txt is never touched. A SKU that has gained a sheet row
since the scan self-heals on that row's next sync visit (the sheet pushes its own stock back).

Env: LIST_FILE (lines "sku|price", # comments ignored), DRY_RUN (default 1 = print the plan, send nothing).
"""
import logging
import os

import held_skus
from onbuy_client import BASE_URL, OnBuyClient
from retry_utils import raise_for_status, with_retry

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger(__name__)

DRY_RUN = (os.getenv("DRY_RUN") or "1").strip().lower() not in ("0", "no", "false", "")
LIST_FILE = (os.getenv("LIST_FILE") or "").strip()
BATCH = 500


def load_list(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split("|")
            if len(parts) < 2:
                raise SystemExit(f"bad line (want sku|price): {line!r}")
            sku = parts[0].strip()
            try:
                price = float(parts[1].strip())
            except ValueError:
                raise SystemExit(f"bad price on line: {line!r}")
            if not sku or price <= 0:
                raise SystemExit(f"bad line (empty sku / price <= 0): {line!r}")
            out.append((sku, price))
    return out


def main():
    if not LIST_FILE:
        raise SystemExit("LIST_FILE is required")
    items = load_list(os.path.join(os.path.dirname(os.path.abspath(__file__)), LIST_FILE))
    protected = held_skus.load_skus(os.path.join(os.path.dirname(os.path.abspath(__file__)), held_skus.PROTECTED_FILE))
    skipped = [s for s, _p in items if held_skus.is_held(s, protected)]
    items = [(s, p) for s, p in items if not held_skus.is_held(s, protected)]
    log.info("SKUs to zero: %d (protected skipped: %d)", len(items), len(skipped))
    for s in skipped:
        log.info("  protected, left alone: %s", s)
    if DRY_RUN:
        for s, p in items:
            log.info("  would zero %s (price stays %.2f)", s, p)
        log.info("DRY RUN - nothing sent.")
        return

    onbuy = OnBuyClient()
    ok = failed = 0
    for i in range(0, len(items), BATCH):
        part = items[i:i + BATCH]
        payload = {
            "site_id": onbuy.site_id,
            "seller_id": onbuy.seller_id,
            "listings": [{"sku": s, "price": p, "stock": 0, "boost_marketing_commission": 0} for s, p in part],
        }

        def _do(payload=payload, n=len(part)):
            resp = onbuy._send("PUT", f"{BASE_URL}/listings/by-sku", what=f"zero batch ({n})", json=payload, timeout=120)
            raise_for_status(resp, what="zero batch")
            body = resp.json()
            return body.get("results") if isinstance(body, dict) else body

        results = with_retry(_do, what="zero batch", max_attempts=3) or []
        answered = {str(r.get("sku")): r for r in results if isinstance(r, dict)}
        for s, _p in part:
            err = (answered.get(s) or {}).get("error")
            if err:
                failed += 1
                log.warning("FAILED %s: %s", s, err)
            else:
                ok += 1
    log.info("DONE: %d zeroed, %d failed, %d protected skipped", ok, failed, len(skipped))


if __name__ == "__main__":
    main()
