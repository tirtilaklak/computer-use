"""Check the launch page without running JavaScript or collecting responses."""
import hashlib
import json
from pathlib import Path
import re
import sys

PAGE = "ecb956ca3006f1de104b11bba5186f7641d33db632ad0134ff3526b993236a1d"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(raw):
    require(hashlib.sha256(raw).hexdigest() == PAGE, "Page differs from launch")
    packet, = re.findall(rb"^const packet=(.+);$", raw, re.MULTILINE)
    data = json.loads(packet)
    require(data["version"] == "CU-inventory-1.0" and data["limit"] == 20000,
            "Version or time limit changed")
    orders = {(f"{a}{x}", f"{1-a}{y}") for a in (0, 1)
              for x, y in (("scores", "ids"), ("ids", "scores"))}
    require(len(data["schedule"]) == 4 and
            {tuple(s) for s in data["schedule"]} == orders, "Unexpected order")
    require(set(data["blocks"]) == {b for order in orders for b in order},
            "Unexpected blocks")
    seen = set()
    for block, cards in data["blocks"].items():
        require(len(cards) == 6, "Incomplete block")
        shown = block.endswith("ids")
        for card in cards:
            fields = {"case", "credit", "ids"} if shown else {"case", "credit"}
            require(set(card) == fields and card["case"] not in seen, "Card mismatch")
            seen.add(card["case"])
            require(len(card["credit"]) == 4 and set(card["credit"]) <= {0, 1},
                    "Invalid credit labels")
            if shown:
                require(len(card["ids"]) == 4 and
                        all(re.fullmatch(r"[A-F0-9]{4}", v) for v in card["ids"]),
                        "Invalid recording identifiers")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the local copy of the launch HTML.")
    try:
        verify(Path(sys.argv[1]).read_bytes())
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc))
    print("Launch page verified. Four orders, two blocks per order, twelve decisions.")
