# MPTokenAuthorize evidence pack

Source evidence for the `MPTokenAuthorize` transaction (type 57) in
`postfiatorg/postfiatd` at pinned commit
`0085a1ff885d6a446369cf73a4430f75af22be55`. The report covers the
transaction format (required issuance ID, optional holder), the
`featureMPTokensV1` gate, the flag mask admitting `tfMPTUnauthorize` as
the only transaction-specific bit, the self-holder preflight rejection,
the holder-path preclaim checks (delete and create), the issuer-path
preclaim checks (holder account, issuance, issuer, require-auth, holder
entry, pseudo-account), and the apply path through `authorizeMPToken`
(holder delete, holder create with reserve check, issuer flag set/clear)
plus the `createMPToken` helper, result codes, negative cases, and
limitations. A synthetic standard-library harness mirrors that branch
order in 56 cases; it does not execute postfiatd and observes no ledger.

Evidence lives in `evidence/2026-12-26-mptokenauthorize/`:
`REPORT.md` (cited analysis), `INDEX.md` (one row per harness case),
`harness/model.py`, `logs/harness.json` and `logs/harness.log` (unedited
harness output), `scripts/verify-upstream-pin.sh` (fresh-fetch anchor
check against the pinned commit), `clean-clone-transcript.txt`, and
`MANIFEST.sha256` covering seven files.

CI (`.github/workflows/ci.yml`) runs on push and manual dispatch: it
reruns the harness and asserts overall pass while printing
passed/total/digest, verifies the upstream pin anchors, checks the
manifest, confirms that a one-byte tamper of `REPORT.md` in a copy is
detected, and reruns the harness plus manifest check in a clean clone of
the pushed commit. `.github/workflows/tamper-abort.yml` is a manual
expected-failure workflow performing the same tamper check on its own.

See `ci-evidence.md` for the local verification record and the hosted
verification placeholder to be completed after push.
