# MPTokenAuthorize — source evidence report

Pinned upstream: `postfiatorg/postfiatd` at commit `0085a1ff885d6a446369cf73a4430f75af22be55`. Every line citation
below was taken from a local checkout of that commit with `grep -n` / direct reading; no other source was used for
line numbers.

Labels: [FAKTA] is a fact read directly from the pinned source, with its citation. [ANALISIS] is modelled inference
about how those facts compose. [ESTIMASI] is a numeric example computed from a stated rule, not a measured value. The
accompanying harness (`harness/model.py`) is synthetic: it does not execute postfiatd, builds and links no upstream
code, and observes no ledger. It mirrors branch order only.

Source-proven below means read from the pinned source text. Modelled means exercised only by the synthetic harness.
Unproven / not executed means no claim is made from running upstream code; no upstream binary was built or run for
this pack.

## A1. Format, feature gate, and flags

- [FAKTA] The transaction type is `ttMPTOKEN_AUTHORIZE`, numeric type 57, handled by class `MPTokenAuthorize`
  (`include/xrpl/protocol/detail/transactions.macro:752`).
- [FAKTA] The macro entry marks the type `Delegation::delegatable`
  (`include/xrpl/protocol/detail/transactions.macro:753`), gates it on `featureMPTokensV1`
  (`include/xrpl/protocol/detail/transactions.macro:754`), and assigns the `mustAuthorizeMPT` privilege
  (`include/xrpl/protocol/detail/transactions.macro:755`).
- [FAKTA] The format lists exactly two transaction-specific fields, `{sfMPTokenIssuanceID, soeREQUIRED}` and
  `{sfHolder, soeOPTIONAL}` (`include/xrpl/protocol/detail/transactions.macro:756-759`).
- [FAKTA] `sfMPTokenIssuanceID` is a 192-bit field, UINT192 code 1
  (`include/xrpl/protocol/detail/sfields.macro:181`); `sfHolder` is ACCOUNT code 11
  (`include/xrpl/protocol/detail/sfields.macro:334`).
- [FAKTA] Transaction construction applies the type template and may throw (`src/libxrpl/protocol/STTx.cpp:90-94`); a
  missing required field is therefore rejected before any result code exists.
- [ANALISIS] The harness labels that outcome `format_rejected`; it is a modelling label, not a TER from the source.
- [ANALISIS] Presence or absence of the optional `sfHolder` is the mode switch for the whole transactor: absent
  selects the holder path, present selects the issuer path (sections A3 and A4). Nothing in the format ties
  `sfHolder` presence to the flag value.
- [FAKTA] `featureMPTokensV1` is declared `Supported::yes` with `VoteBehavior::DefaultNo`
  (`include/xrpl/protocol/detail/features.macro:64`).
- [FAKTA] Generic preflight looks up the transaction's feature and returns `temDISABLED` when that feature is not
  enabled (`src/xrpld/app/tx/detail/Transactor.h:416-420`).
- [FAKTA] That gate runs before the generic flag and account checks in `preflight1` and before the transactor's own
  preflight (`src/xrpld/app/tx/detail/Transactor.h:422-429`), so a disabled feature masks both an invalid flag and a
  self-holder malformation.
- [FAKTA] The transactor defines no `checkExtraFeatures` override, so the base implementation returning `true`
  applies (`src/xrpld/app/tx/detail/Transactor.h:375-379`); there is no second feature gate specific to this type at
  preflight. Two later branches do read other features: `featureSingleAssetVault` in preclaim
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:92-94`) and `featureLendingProtocol` in apply
  (`src/libxrpl/ledger/View.cpp:1603-1604`).
- [FAKTA] `getFlagsMask` returns `tfMPTokenAuthorizeMask`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:29-33`).
- [FAKTA] That mask is `~(tfUniversal | tfMPTUnauthorize)` with `tfMPTUnauthorize = 0x00000001`
  (`include/xrpl/protocol/TxFlags.h:171-173`), and `tfUniversal` is `tfFullyCanonicalSig | tfInnerBatchTxn`
  (`include/xrpl/protocol/TxFlags.h:60-62`).
- [ANALISIS] Exactly one transaction-specific flag bit is permitted: `tfMPTUnauthorize`. Every other non-universal
  bit fails the mask.
- [ESTIMASI] The mask evaluates to `0x3FFFFFFE`; flags `0x00000001`, `0x80000000`, and `0xC0000001` do not intersect
  it, while `0x00000002` and `0xFFFFFFFF` do.
- [FAKTA] Generic `preflight0` returns `temINVALID_FLAG` when `ctx.tx.getFlags() & flagMask` is nonzero
  (`src/xrpld/app/tx/detail/Transactor.cpp:87-93`).
- [FAKTA] Separately, `preflight1` returns `temINVALID_FLAG` when `tfInnerBatchTxn` is set but `featureBatch` is not
  enabled (`src/xrpld/app/tx/detail/Transactor.cpp:234-235`); the universal bit passing the mask is not by itself
  sufficient.
- [FAKTA] The class uses the `Normal` consequences factory (`src/xrpld/app/tx/detail/MPTokenAuthorize.h:39`) and
  declares `getFlagsMask`, `preflight`, `preclaim`, `createMPToken`, and `doApply`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.h:45-62`).
- [FAKTA] The holder ledger entry is `ltMPTOKEN`, code `0x007f`, with required `sfAccount`, `sfMPTokenIssuanceID`,
  and `sfOwnerNode`, default `sfMPTAmount`, and optional `sfLockedAmount`
  (`include/xrpl/protocol/detail/ledger_entries.macro:426-434`).
- [FAKTA] The issuance ledger entry is `ltMPTOKEN_ISSUANCE`, code `0x007e`, with required `sfIssuer` and
  `sfOutstandingAmount` among its fields (`include/xrpl/protocol/detail/ledger_entries.macro:407-421`).
- [FAKTA] Ledger flag values read by this transactor: `lsfMPTLocked = 0x00000001` and `lsfMPTRequireAuth =
  0x00000004` on the issuance/holder entries (`include/xrpl/protocol/LedgerFormats.h:182-185`), and
  `lsfMPTAuthorized = 0x00000002` on the holder entry (`include/xrpl/protocol/LedgerFormats.h:200-201`).

## A2. Preflight

- [FAKTA] The transactor's own `preflight` is a single comparison: if `ctx.tx[sfAccount] == ctx.tx[~sfHolder]` it
  returns `temMALFORMED`, otherwise `tesSUCCESS` (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:35-42`).
- [ANALISIS] When `sfHolder` is absent the right side is an empty optional, which no account ID equals, so the holder
  path always passes this check; the malformation can only fire on the issuer path with holder equal to submitter.
- [FAKTA] It reads no ledger entry and no rule; in particular it never inspects `sfMPTokenIssuanceID` or the flags.
- [ANALISIS] A zero or otherwise meaningless issuance ID therefore passes this stage; existence is decided later, in
  preclaim. Issuer mismatch, missing holder account, and nonzero amounts likewise cannot fail here.
- [FAKTA] Ordering around it is fixed by generic dispatch: feature gate, extra-features check, `preflight1` (which
  includes the flag-mask check), then the transactor's `preflight`, then `preflight2`
  (`src/xrpld/app/tx/detail/Transactor.h:419-434`).

## A3. Preclaim: holder path (`sfHolder` absent)

- [FAKTA] Before the transactor's preclaim runs, generic dispatch performs sequence, prior-transaction/last-ledger,
  signature, fee, and permission checks, returning early on any failure
  (`src/xrpld/app/tx/detail/applySteps.cpp:196-221`).
- [ANALISIS] A generic failure therefore precedes and masks every holder/issuer-specific outcome below; the harness
  models it as a passthrough.
- [FAKTA] Preclaim reads `accountID` from `sfAccount` and `holderID` from the optional `sfHolder`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:47-48`), and branches on `!holderID`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:56`).
- [FAKTA] On the holder path it first reads the holder entry
  `keylet::mptoken(ctx.tx[sfMPTokenIssuanceID], accountID)`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:58-59`), before any issuance lookup. The source comment states the
  reason: after an issuance is legally destroyed, zero-balance holder entries may still be deleted, so unauthorize is
  checked before fetching the issuance (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:61-65`).

Holder unauthorize/delete (`tfMPTUnauthorize` set,
`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:68`):

- [FAKTA] Step 1: a missing holder entry returns `tecOBJECT_NOT_FOUND`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:70-71`), even if the issuance is also absent.
- [FAKTA] Step 2: a nonzero `sfMPTAmount` reads the issuance; a missing issuance returns `tefINTERNAL` (marked
  `LCOV_EXCL_LINE`), otherwise `tecHAS_OBLIGATIONS`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:73-81`).
- [FAKTA] Step 3: the optional `sfLockedAmount` is read with `value_or(0)`; nonzero repeats the same issuance read,
  returning `tefINTERNAL` if absent and `tecHAS_OBLIGATIONS` if present
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:83-91`).
- [FAKTA] Step 4: if `featureSingleAssetVault` is enabled and the holder entry has `lsfMPTLocked` set, the result is
  `tecNO_PERMISSION` (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:92-94`).
- [FAKTA] Otherwise it returns `tesSUCCESS` (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:96`), without requiring the
  issuance to exist.
- [ANALISIS] The order is observable: missing entry masks amount checks, the amount check precedes the locked check
  even though both can return `tecHAS_OBLIGATIONS`, and the vault-lock check is reached only with both amounts zero.
  The same nonzero amount yields two different codes depending on issuance existence (`tefINTERNAL` versus
  `tecHAS_OBLIGATIONS`).
- [ESTIMASI] Boundary values: amount `1` and `2^64-1` both fail step 2; amount `0` with locked absent, `0`, and `1`
  passes, passes, and fails step 3 respectively.

Holder create/authorize (`tfMPTUnauthorize` clear):

- [FAKTA] Step 1: the issuance entry is read and a missing entry returns `tecOBJECT_NOT_FOUND`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:100-104`).
- [FAKTA] Step 2: if the submitter equals the issuance `sfIssuer`, the result is `tecNO_PERMISSION`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:106-107`); the issuer cannot create its own holder entry this way.
- [FAKTA] Step 3: if the holder entry already exists, the result is `tecDUPLICATE`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:110-111`).
- [FAKTA] Otherwise it returns `tesSUCCESS` (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:113`).
- [ANALISIS] Issuance absence masks both later checks, and issuer-self masks the duplicate check. No reserve or balance
  check happens in preclaim; that is deferred to apply (section A5).

## A4. Preclaim: issuer path (`sfHolder` present)

- [FAKTA] Step 1: the holder account entry is read by `keylet::account(*holderID)`; a missing account returns
  `tecNO_DST` (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:116-118`), before the issuance is read.
- [FAKTA] Step 2: the issuance entry is read; a missing entry returns `tecOBJECT_NOT_FOUND`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:120-123`). Its `sfFlags` are captured next
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:125`).
- [FAKTA] Step 3: if the submitter differs from the issuance `sfIssuer`, the result is `tecNO_PERMISSION`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:134-135`).
- [FAKTA] Step 4: if `lsfMPTRequireAuth` is not set on the issuance, the result is `tecNO_AUTH`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:137-140`).
- [FAKTA] Step 5: if the holder entry does not exist, the result is `tecOBJECT_NOT_FOUND`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:142-145`); the holder must create the entry before the issuer can
  authorize it.
- [FAKTA] Step 6: if the holder is a pseudo-account (vault or loan-broker ID present), the result is
  `tecNO_PERMISSION` (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:147-151`).
- [FAKTA] Otherwise it returns `tesSUCCESS` (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:153`).
- [ANALISIS] The flag value is never read on this path in preclaim: authorize and unauthorize pass or fail identically
  here, and diverge only in apply. Pseudo-account rejection also applies to both directions in preclaim, although the
  source comment frames it as unauthorize (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:147-149`).
- [ANALISIS] Ordering: missing holder account masks missing issuance; non-issuer masks the require-auth check;
  require-auth masks the holder-entry check; missing holder entry masks the pseudo-account check. One code,
  `tecOBJECT_NOT_FOUND`, covers two distinct absences on this path (issuance, holder entry), and `tecNO_PERMISSION`
  covers two distinct causes (non-issuer, pseudo-account holder).

## A5. Apply: `doApply` and `authorizeMPToken`

- [FAKTA] `doApply` does no work itself: it forwards the issuance ID, `account_`, journal, transaction flags, and the
  optional holder to `authorizeMPToken` (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:182-194`).
- [FAKTA] `authorizeMPToken` first peeks the submitter account entry; a missing entry returns `tecINTERNAL`
  (`src/libxrpl/ledger/View.cpp:1547-1549`, marked `LCOV_EXCL_LINE`).
- [ANALISIS] Most apply-time guard failures below return `tecINTERNAL`, not the preclaim code for the same condition;
  they are defensive re-checks of conditions preclaim already enforced, reachable only if state changed between the
  stages or a caller bypassed preclaim.

Holder delete (no holder, `tfMPTUnauthorize` set,
`src/libxrpl/ledger/View.cpp:1554-1559`):

- [FAKTA] A missing holder entry or a nonzero `sfMPTAmount` returns `tecINTERNAL`
  (`src/libxrpl/ledger/View.cpp:1561-1564`). The locked amount and vault-lock flag are not re-checked here.
- [FAKTA] The entry is removed from the owner's directory with `dirRemove(keylet::ownerDir(account),
  (*sleMpt)[sfOwnerNode], sleMpt->key(), false)`; a `false` return yields `tecINTERNAL`
  (`src/libxrpl/ledger/View.cpp:1566-1571`).
- [FAKTA] On success the owner count is adjusted by exactly `-1`, then the entry is erased, then `tesSUCCESS` is
  returned (`src/libxrpl/ledger/View.cpp:1573-1576`).
- [ANALISIS] Effect order on success is fixed: directory removal, owner-count decrement, entry erase. On the
  `dirRemove` failure path neither the decrement nor the erase has run.

Holder create (no holder, flag clear):

- [FAKTA] The reserve required is zero when the owner count is below 2, otherwise
  `view.fees().accountReserve(uOwnerCount + 1)` (`src/libxrpl/ledger/View.cpp:1588-1591`); a prior balance below that
  reserve returns `tecINSUFFICIENT_RESERVE` (`src/libxrpl/ledger/View.cpp:1593-1594`).
- [ESTIMASI] Boundary: owner count 0 or 1 with prior balance 0 passes the reserve check; owner count 2 with prior
  balance equal to the reserve passes (strict less-than), and one unit below fails.
- [FAKTA] A defensive check then re-reads the issuance: if it is missing or its issuer equals the account, the path is
  marked `UNREACHABLE` and returns `tecINTERNAL` only when `featureLendingProtocol` is enabled
  (`src/libxrpl/ledger/View.cpp:1596-1606`).
- [ANALISIS] With `featureLendingProtocol` disabled that defensive branch produces no TER in the source text and falls
  through; the harness labels it `unreachable_fallthrough` and makes no claim about executed behaviour there. This is
  unproven / not executed.
- [FAKTA] The new entry is linked into the owner directory with `dirLink`, whose failure result is returned unchanged
  (`src/libxrpl/ledger/View.cpp:1608-1611`).
- [FAKTA] The created entry sets `sfAccount`, `sfMPTokenIssuanceID`, and `sfFlags = 0`, is inserted, the owner count
  is adjusted by exactly `+1`, and `tesSUCCESS` is returned (`src/libxrpl/ledger/View.cpp:1613-1621`).
- [ANALISIS] A newly created holder entry is therefore never born authorized: `lsfMPTAuthorized` starts clear even when
  the issuance requires auth, and only an issuer-path transaction sets it.

Issuer path (holder present):

- [FAKTA] A missing issuance, a submitter that is not the issuer, or a missing holder entry each return `tecINTERNAL`
  (`src/libxrpl/ledger/View.cpp:1624-1636`).
- [FAKTA] With `tfMPTUnauthorize` set, `lsfMPTAuthorized` is cleared from the holder entry flags; otherwise it is set
  (`src/libxrpl/ledger/View.cpp:1638-1648`). Other flag bits are preserved by the mask operations.
- [FAKTA] The flag field is written only when it changes, but `view.update(sleMpt)` runs unconditionally, and
  `tesSUCCESS` is returned (`src/libxrpl/ledger/View.cpp:1650-1654`).
- [ANALISIS] Authorizing an already-authorized holder, or unauthorizing an already-unauthorized one, is therefore a
  successful no-flag-change update, not an error. No entry is created or deleted on this path, and no owner count
  changes.

## A6. `createMPToken` helper

- [FAKTA] The class also exposes a static `createMPToken` helper that inserts the holder key into the owner's
  directory, returning `tecDIR_FULL` when no owner node is obtained
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:163-169`).
- [FAKTA] It then creates the entry with caller-supplied `sfFlags`, sets `sfAccount`, `sfMPTokenIssuanceID`, and
  `sfOwnerNode`, inserts it, and returns `tesSUCCESS`
  (`src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:171-179`).
- [ANALISIS] `doApply` does not call this helper (section A5); it is a separate entry point for other callers, and
  unlike the apply create path it can create an entry with nonzero flags and performs no reserve, issuer, or duplicate
  check of its own. Those caller-side conditions are out of scope here.

## A7. Result codes and negative cases

- [FAKTA] `tesSUCCESS` is code 0 and `temMALFORMED` is -299 (`include/xrpl/protocol/TER.h:244`,
  `include/xrpl/protocol/TER.h:87`).
- [FAKTA] `tecDIR_FULL` is 121, `tecNO_DST` is 124, `tecNO_AUTH` is 134, `tecNO_PERMISSION` is 139,
  `tecINSUFFICIENT_RESERVE` is 141, `tecINTERNAL` is 144, `tecDUPLICATE` is 149, `tecHAS_OBLIGATIONS` is 151, and
  `tecOBJECT_NOT_FOUND` is 160 (`include/xrpl/protocol/TER.h:287`, `include/xrpl/protocol/TER.h:290`,
  `include/xrpl/protocol/TER.h:300`, `include/xrpl/protocol/TER.h:305`, `include/xrpl/protocol/TER.h:307`,
  `include/xrpl/protocol/TER.h:310`, `include/xrpl/protocol/TER.h:315`, `include/xrpl/protocol/TER.h:317`,
  `include/xrpl/protocol/TER.h:326`).
- [FAKTA] `temINVALID_FLAG` and `temDISABLED` are adjacent tem codes (`include/xrpl/protocol/TER.h:111-114`), and
  `tefINTERNAL` sits in the tef range (`include/xrpl/protocol/TER.h:173`).
- [ANALISIS] Complete negative-case map, in the order the checks can first fire: missing required field (construction
  rejection, no TER); feature off (`temDISABLED`); any flag bit outside universal plus `tfMPTUnauthorize`, or
  inner-batch bit without `featureBatch` (`temINVALID_FLAG`); holder equal to submitter (`temMALFORMED`); generic
  preclaim failure (passthrough); then per path — holder delete: entry absent (`tecOBJECT_NOT_FOUND`), nonzero amount
  or locked (`tecHAS_OBLIGATIONS`, or `tefINTERNAL` if the issuance is absent), vault-locked (`tecNO_PERMISSION`);
  holder create: issuance absent (`tecOBJECT_NOT_FOUND`), issuer-self (`tecNO_PERMISSION`), duplicate
  (`tecDUPLICATE`); issuer: holder account absent (`tecNO_DST`), issuance absent (`tecOBJECT_NOT_FOUND`), non-issuer
  (`tecNO_PERMISSION`), require-auth unset (`tecNO_AUTH`), holder entry absent (`tecOBJECT_NOT_FOUND`), pseudo-account
  holder (`tecNO_PERMISSION`); apply: missing submitter account, stale-state guard failures, and directory removal
  failure (`tecINTERNAL`), insufficient reserve (`tecINSUFFICIENT_RESERVE`), directory link failure (passthrough),
  helper directory full (`tecDIR_FULL`).
- [FAKTA] The `mustAuthorizeMPT` privilege is `0x0100`, "The transaction MUST create or delete an MPT object (except
  by issuer)" (`src/xrpld/app/tx/detail/InvariantCheck.cpp:84-85`), and the invariant check requires zero issuances
  created or deleted, zero holder entries created or deleted when `sfHolder` is present, and exactly one holder entry
  created or deleted when it is absent (`src/xrpld/app/tx/detail/InvariantCheck.cpp:1575-1619`).
- [ANALISIS] Negative space: this transactor never creates or deletes an issuance entry, never moves an amount between
  accounts, and never edits issuance fields. Its complete success effects are: holder delete (directory removal,
  owner count -1, entry erase), holder create (directory link, entry create with flags 0, owner count +1), or issuer
  flag set/clear plus entry update.

## A8. Limitations

- [ANALISIS] This report covers one transactor, the generic dispatch immediately around it, and the
  `authorizeMPToken` apply helper it forwards to. Fee claiming, sequence handling, signature validation, delegate
  permission contents, reserve fee schedules, and invariant enforcement beyond the cited privilege check are modelled
  only as ordering passthroughs, not analysed.
- [ANALISIS] The harness is a synthetic branch model: it does not execute postfiatd, does not serialize transactions,
  and observes no ledger, so it cannot evidence consensus, fee, or reserve behaviour. The reserve amount is an input
  to the model, not a computed fee schedule value.
- [ANALISIS] Paths the source marks `LCOV_EXCL_LINE` (the two `tefINTERNAL` branches, the apply-time `tecINTERNAL`
  guards, the helper `tecDIR_FULL`) are modelled from the code text; no claim is made that upstream tests reach them.
- [ANALISIS] The missing-required-field path and the defensive invalid-issuance path without `featureLendingProtocol`
  produce no TER in the source; both harness labels for them are modelling labels, flagged wherever they appear.
- [FAKTA] All citations are to the single pinned commit named at the top; behaviour at any other commit is out of
  scope.
