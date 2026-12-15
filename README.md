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
- Contract address: `0xBe6C0Fd041Cf702d9f5B1Ab75E124f4e3568B70c` (explorer: https://explorer-studio.genlayer.com/address/0xBe6C0Fd041Cf702d9f5B1Ab75E124f4e3568B70c)
- Deploy transaction: `0x0e1c3555da56f59cd451fe5393568b5a800b93aa99476127b52796787215dc42`

## End-to-end demo cases

Run against the deployed contract on Studio 61999, against this repo's
own evidence pages so every verdict is reproducible without accusing
any real project. The demo binds each case to the verification ID
returned by its own finalized `request_verification` transaction
(parsed from the leader receipt in `scripts/demo.mjs`), never to the
global `verification_count`, so a concurrent caller cannot make the
demo resolve or report someone else's record. Before resolving, it
also checks the record at that ID matches its own request inputs.

Latest run, 2026-12-15 (IDs 3, 4, 5):

1. **Verified** (ID 3): launching wallet is the agent wallet, evidence
   `evidence/verified.html` publishes that wallet.
   Request tx: `0xcffdc2d9e7f0403f961a8f8264c0ca88d0447702a256189dc2ede522e58ab23d`. Resolve tx: `0xe35f9ea1e8fb5b8dd93786d197c7d177782e1bcf64dc9dbd2fd0bdd67e7d45b6`. Verdict stored on-chain: **verified**.
2. **Mismatch** (ID 4): same launching wallet, evidence
   `evidence/mismatch.html` publishes a different wallet.
   Request tx: `0x648c27c5afac154edd70923388bd29bd11609de76a018f32921de861d3483140`. Resolve tx: `0x7eb8cc9b8799ddf305f8101fd5d34900a9124aa03164dfc70889d04e74ed574b`. Verdict stored on-chain: **mismatch**.
3. **Undetermined** (ID 5): evidence URL on an `.invalid` host, unreachable.
   Request tx: `0x71cb3f9cd0c87fc998e68a0bd3f8aa68b00365aa4d082800cb69ddb2e8cb7698`. Resolve tx: `0x6e0d8017269f40f7a7476e258040bba21216def844628345ff1ed4a6d98ec830`. Verdict stored on-chain: **undetermined**.

First run, 2026-12-13 (IDs 0, 1, 2): request txs
`0x362786628d64f7190ff0132da2ee2a4daa506d8292a8b76d19e2ff90aa61c26b`,
`0xc9de533aed1297e3878161f217a5c1a399fae59fbe807b264686a069c5c2c65f`,
`0x1797749bf188ec472ab01a00a9ebd505017c12045f4c4a91a8499c1a63c178bb`;
resolve txs
`0x53e69a0352a5d0307e3880bb35c3f637a9cc77a3946db5396f91f88becc9700f`,
`0x060fd38f193920fdd25b585855b8204380f81d21889b385f8764fac558c1f00b`,
`0xbf492a3286fc9e34f94675527b73935ae44698ca497bce35e0b16e08c0352365`.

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
