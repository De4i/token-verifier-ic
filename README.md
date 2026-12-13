# Token Verifier — GenLayer Intelligent Contract

Fake token launches copy a project's name and socials in minutes, and
buyers cannot tell whether the launching wallet belongs to the team
behind the project. Token Verifier is an Intelligent Contract that
settles that question on-chain: anyone opens a verification with a
token symbol, the launching wallet, and the project's official page
URL; validators then fetch the page, extract the wallet address it
publishes, and store a verdict under the Equivalence Principle.

## Verdicts

- **verified**: the official page publishes the launching wallet.
- **mismatch**: the page publishes other wallets but not this one, a
  fake-launch signal.
- **undetermined**: the page could not be fetched or publishes no
  wallet, with the rationale stored either way.

## Interface

- `request_verification(token_symbol, launching_wallet, evidence_url)`
  opens a verification and returns its id.
- `resolve_verification(id)` fetches the evidence page
  (`gl.nondet.web.render`), extracts published wallet addresses
  (regex `0x` + 40 hex, 64-hex tx hashes rejected), compares
  case-insensitively with the launching wallet, and stores the verdict,
  published wallet, and rationale on-chain. Consensus uses
  `gl.eq_principle.prompt_comparative` on the verdict category.
- `get_verification(id)`, `get_verdict(id)`, `verification_count()`.

## Live deployment

- Network: GenLayer Studio (chain 61999)
- Contract address: TO_FILL_AFTER_DEPLOY
- Deploy transaction: TO_FILL_AFTER_DEPLOY

## End-to-end demo cases

Run against the deployed contract on Studio 61999, against this repo's
own evidence pages so every verdict is reproducible without accusing
any real project:

1. **Verified**: launching wallet is the agent wallet, evidence
   `evidence/verified.html` publishes that wallet.
   Request tx: TO_FILL_AFTER_DEPLOY. Resolve tx: TO_FILL_AFTER_DEPLOY.
2. **Mismatch**: same launching wallet, evidence
   `evidence/mismatch.html` publishes a different wallet.
   Request tx: TO_FILL_AFTER_DEPLOY. Resolve tx: TO_FILL_AFTER_DEPLOY.
3. **Undetermined**: evidence URL on an `.invalid` host, unreachable.
   Request tx: TO_FILL_AFTER_DEPLOY. Resolve tx: TO_FILL_AFTER_DEPLOY.

## Limits, stated openly

One evidence URL per verification, no staking or appeal, and the check
proves the page publishes the wallet, not who controls the page. It is
an independent demo of the token-verification pattern Ammora and
GenLayer announced for launches, built with the same fetch-and-judge
pattern as my Internet Court demo but a different domain:
wallet-identity verification instead of dispute adjudication.

## Local tests

`scripts/test_extraction.py` exercises the extraction logic against six
cases (verified, case-insensitive, mismatch, multi-address, no-address
undetermined, tx-hash rejected). All six pass:

```
python3 scripts/test_extraction.py
```

## Layout

- `contracts/token_verifier.py` — the Intelligent Contract
- `SPEC.md` — interface and verdict rules
- `evidence/` — static demo evidence pages (GitHub Pages)
- `scripts/test_extraction.py` — local extraction tests
- `scripts/demo.mjs` — Studio deploy and demo-case runner

## Author

derianar (GenLayer Portal).
