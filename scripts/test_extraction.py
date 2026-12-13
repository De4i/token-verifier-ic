"""Local mirror test for the Token Verifier extraction logic.

Runs the same address extraction and comparison the contract's nondet
block performs, against fixture page texts, without GenLayer. The three
cases match the end-to-end demo cases: verified, mismatch, undetermined
(no address published). The unreachable-page case is covered by the
contract's fetch exception path and is exercised on Studio, not here.
"""

import re

ADDRESS_RE = re.compile(r"0x[0-9a-fA-F]{40}(?![0-9a-fA-F])")

DEMO_WALLET = "0x0f11C1038Bbab0b8161c67133b72AeB14021E409"
OTHER_WALLET = "0x1111111111111111111111111111111111111111"


def check(evidence: str, launching_wallet: str) -> tuple[str, str]:
    found = []
    seen = set()
    for match in ADDRESS_RE.findall(evidence):
        lowered = match.lower()
        if lowered not in seen:
            seen.add(lowered)
            found.append(match)
    if not found:
        return "undetermined", ""
    target = launching_wallet.lower()
    for candidate in found:
        if candidate.lower() == target:
            return "verified", candidate
    return "mismatch", found[0]


def main() -> None:
    verified_page = (
        "Demo Token official page. Our launching wallet is "
        f"{DEMO_WALLET}. Beware of copies."
    )
    verdict, published = check(verified_page, DEMO_WALLET)
    assert verdict == "verified" and published == DEMO_WALLET, (verdict, published)

    # Case-insensitive match: page publishes the address in lowercase.
    verdict, _ = check(verified_page.lower(), DEMO_WALLET)
    assert verdict == "verified", verdict

    mismatch_page = f"Demo Token official page. Official wallet: {OTHER_WALLET}."
    verdict, published = check(mismatch_page, DEMO_WALLET)
    assert verdict == "mismatch" and published == OTHER_WALLET, (verdict, published)

    # Multiple addresses: verified when the launching wallet is among them.
    multi_page = f"Treasury {OTHER_WALLET}, launch wallet {DEMO_WALLET}."
    verdict, _ = check(multi_page, DEMO_WALLET)
    assert verdict == "verified", verdict

    no_address_page = "Demo Token official page. Launching soon, follow us for updates."
    verdict, published = check(no_address_page, DEMO_WALLET)
    assert verdict == "undetermined" and published == "", (verdict, published)

    # A 64-hex tx hash is not a wallet and must not match.
    long_hex_page = "tx 0x" + "a" * 64
    verdict, published = check(long_hex_page, DEMO_WALLET)
    assert verdict == "undetermined" and published == "", (verdict, published)

    print("all extraction cases passed")


if __name__ == "__main__":
    main()
