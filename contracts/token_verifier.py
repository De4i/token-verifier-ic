# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *
from dataclasses import dataclass
import json
import re
import typing

ADDRESS_RE = re.compile(r"0x[0-9a-fA-F]{40}(?![0-9a-fA-F])")


@allow_storage
@dataclass
class Verification:
    requester: str
    token_symbol: str
    launching_wallet: str
    evidence_url: str
    status: str  # "open" | "resolved"
    verdict: str  # "" | "verified" | "mismatch" | "undetermined"
    published_wallet: str
    rationale: str


class TokenVerifier(gl.Contract):
    """
    Token Verifier: an Intelligent Contract that checks whether a token's
    launching wallet is the wallet the project's official page publishes.

    This is an independent demo of the verification pattern Ammora and
    GenLayer announced for token launches: validators fetch the project's
    official page, extract the wallet address it publishes, and compare it
    with the launching wallet. The verdict is stored on-chain:

    - verified: the official page publishes the launching wallet.
    - mismatch: the official page publishes wallet addresses, but the
      launching wallet is not one of them (a fake-launch signal: the
      launch copied the project's name without its team's wallet).
    - undetermined: the page cannot be fetched, or it publishes no wallet
      address at all. The rationale says which, instead of failing.

    Flow:
    1. Anyone opens a verification with a token symbol, the launching
       wallet, and the project's official evidence URL.
    2. Anyone can trigger resolution: validators fetch the evidence page
       and run the extraction and comparison under the Equivalence
       Principle (prompt_comparative on the verdict category), so the
       stored verdict does not depend on a single fetcher.

    Limits, stated openly: one evidence URL per verification, no staking
    or appeal, and the check proves only that the page publishes the
    wallet, not who controls the page.
    """

    verifications: TreeMap[u32, Verification]
    next_id: u32

    def __init__(self):
        self.next_id = u32(0)

    @gl.public.write
    def request_verification(
        self, token_symbol: str, launching_wallet: str, evidence_url: str
    ) -> u32:
        token_symbol = token_symbol.strip()
        launching_wallet = launching_wallet.strip()
        evidence_url = evidence_url.strip()
        if not token_symbol:
            raise gl.vm.UserError("token_symbol must not be empty")
        if len(token_symbol) > 32:
            raise gl.vm.UserError("token_symbol too long (max 32 chars)")
        if not ADDRESS_RE.fullmatch(launching_wallet):
            raise gl.vm.UserError("launching_wallet must be a 0x address (42 chars)")
        if not (evidence_url.startswith("http://") or evidence_url.startswith("https://")):
            raise gl.vm.UserError("evidence_url must start with http:// or https://")
        if len(evidence_url) > 500:
            raise gl.vm.UserError("evidence_url too long (max 500 chars)")
        verification_id = self.next_id
        self.verifications[verification_id] = Verification(
            requester=str(gl.message.sender_address),
            token_symbol=token_symbol,
            launching_wallet=launching_wallet,
            evidence_url=evidence_url,
            status="open",
            verdict="",
            published_wallet="",
            rationale="",
        )
        self.next_id = u32(verification_id + 1)
        return verification_id

    @gl.public.write
    def resolve_verification(self, verification_id: u32) -> str:
        verification = self.verifications.get(verification_id)
        if verification is None:
            raise gl.vm.UserError("verification not found")
        if verification.status != "open":
            raise gl.vm.UserError("verification already resolved")

        # Copy everything the non-deterministic block needs into memory:
        # nondet code cannot touch storage directly.
        token_symbol = verification.token_symbol
        launching_wallet = verification.launching_wallet
        evidence_url = verification.evidence_url

        def check() -> str:
            try:
                page = gl.nondet.web.render(evidence_url, mode="text")
                evidence = page if isinstance(page, str) else str(getattr(page, "body", page))
                evidence = evidence.strip()
                if not evidence:
                    raise Exception("empty evidence page")
            except Exception:
                return json.dumps(
                    {
                        "verdict": "undetermined",
                        "published_wallet": "",
                        "rationale": "The official page could not be fetched, so the launching wallet cannot be checked against it.",
                    },
                    sort_keys=True,
                )
            found = []
            seen = set()
            for match in ADDRESS_RE.findall(evidence):
                lowered = match.lower()
                if lowered not in seen:
                    seen.add(lowered)
                    found.append(match)
            if not found:
                return json.dumps(
                    {
                        "verdict": "undetermined",
                        "published_wallet": "",
                        "rationale": f"The official page for {token_symbol} was fetched but publishes no wallet address, so there is nothing to compare the launching wallet against.",
                    },
                    sort_keys=True,
                )
            target = launching_wallet.lower()
            for candidate in found:
                if candidate.lower() == target:
                    return json.dumps(
                        {
                            "verdict": "verified",
                            "published_wallet": candidate,
                            "rationale": f"The official page publishes {candidate}, which is the launching wallet of {token_symbol}.",
                        },
                        sort_keys=True,
                    )
            return json.dumps(
                {
                    "verdict": "mismatch",
                    "published_wallet": found[0],
                    "rationale": f"The official page publishes {found[0]} (and {len(found)} address(es) in total), but the launching wallet {launching_wallet} is not among them, so this launch does not match the project's published wallet.",
                },
                sort_keys=True,
            )

        result = gl.eq_principle.prompt_comparative(
            check,
            principle=(
                "Both outputs are JSON objects with a verdict field. They are equivalent "
                "if and only if the verdict values are identical (verified, mismatch, or "
                "undetermined), the published_wallet values name the same address ignoring "
                "letter case (or are both empty), and both rationales are consistent with "
                "that verdict and with the fetched page. Two undetermined verdicts caused "
                "by an unreachable page are equivalent."
            ),
        )
        parsed = json.loads(result)
        verdict = str(parsed.get("verdict", "undetermined")).strip().lower()
        if verdict not in ("verified", "mismatch", "undetermined"):
            verdict = "undetermined"
        verification.verdict = verdict
        verification.published_wallet = str(parsed.get("published_wallet", ""))[:42]
        verification.rationale = str(parsed.get("rationale", ""))[:500]
        verification.status = "resolved"
        self.verifications[verification_id] = verification
        return verdict

    @gl.public.view
    def get_verification(self, verification_id: u32) -> typing.Any:
        verification = self.verifications.get(verification_id)
        if verification is None:
            raise gl.vm.UserError("verification not found")
        return {
            "verification_id": int(verification_id),
            "requester": verification.requester,
            "token_symbol": verification.token_symbol,
            "launching_wallet": verification.launching_wallet,
            "evidence_url": verification.evidence_url,
            "status": verification.status,
            "verdict": verification.verdict,
            "published_wallet": verification.published_wallet,
            "rationale": verification.rationale,
        }

    @gl.public.view
    def get_verdict(self, verification_id: u32) -> typing.Any:
        verification = self.verifications.get(verification_id)
        if verification is None:
            raise gl.vm.UserError("verification not found")
        return {
            "verification_id": int(verification_id),
            "status": verification.status,
            "verdict": verification.verdict,
            "published_wallet": verification.published_wallet,
            "rationale": verification.rationale,
        }

    @gl.public.view
    def verification_count(self) -> u32:
        return self.next_id
