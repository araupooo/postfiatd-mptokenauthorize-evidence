# Claim index — MPTokenAuthorize

Pinned upstream commit `0085a1ff885d6a446369cf73a4430f75af22be55`. One row per harness case in `harness/model.py`, in harness order. The harness is synthetic and does not execute postfiatd.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| C1 | `include/xrpl/protocol/detail/transactions.macro:756-759`; `format_required_present_holder_absent` | format ok | verified |
| C2 | `include/xrpl/protocol/detail/transactions.macro:757; src/libxrpl/protocol/STTx.cpp:90-94`; `format_required_absent_rejected` | format_rejected (modelling label, no TER) | verified |
| C3 | `include/xrpl/protocol/detail/transactions.macro:756-759`; `format_holder_optional` | two fields, one soeREQUIRED one soeOPTIONAL | verified |
| C4 | `include/xrpl/protocol/detail/transactions.macro:754; src/xrpld/app/tx/detail/Transactor.h:416-420`; `gate_mptokensv1_off_tem_disabled` | temDISABLED | verified |
| C5 | `include/xrpl/protocol/detail/transactions.macro:754; include/xrpl/protocol/detail/features.macro:64`; `gate_mptokensv1_on_passes` | gate passes | verified |
| C6 | `src/xrpld/app/tx/detail/Transactor.h:419-429`; `gate_off_precedes_invalid_flag_and_self_holder` | temDISABLED, flag and preflight not reached | verified |
| C7 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:29-33; src/xrpld/app/tx/detail/Transactor.cpp:87-93`; `flags_zero_pass` | tesSUCCESS | verified |
| C8 | `include/xrpl/protocol/TxFlags.h:171-173`; `flags_unauthorize_pass` | tesSUCCESS | verified |
| C9 | `include/xrpl/protocol/TxFlags.h:60-62,171-173`; `flags_universal_pass` | tesSUCCESS | verified |
| C10 | `src/xrpld/app/tx/detail/Transactor.cpp:234-235`; `flags_inner_batch_without_batch_feature_invalid` | temINVALID_FLAG | verified |
| C11 | `include/xrpl/protocol/TxFlags.h:171-173; src/xrpld/app/tx/detail/Transactor.cpp:87-93`; `flags_bit1_invalid` | temINVALID_FLAG | verified |
| C12 | `src/xrpld/app/tx/detail/Transactor.cpp:87-93`; `flags_all_bits_invalid` | temINVALID_FLAG | verified |
| C13 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:35-42`; `preflight_self_holder_tem_malformed` | temMALFORMED | verified |
| C14 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:38-41`; `preflight_holder_absent_success` | tesSUCCESS | verified |
| C15 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:38-41`; `preflight_holder_different_success` | tesSUCCESS | verified |
| C16 | `src/xrpld/app/tx/detail/applySteps.cpp:196-221`; `generic_preclaim_failure_precedes_own` | generic result passthrough | verified |
| C17 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:58-71`; `holder_unauth_mpt_absent_not_found_issuance_absent_too` | tecOBJECT_NOT_FOUND | verified |
| C18 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:73-81`; `holder_unauth_amount_nonzero_has_obligations` | tecHAS_OBLIGATIONS | verified |
| C19 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:73-78`; `holder_unauth_amount_nonzero_issuance_absent_tef_internal` | tefINTERNAL | verified |
| C20 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:83-91`; `holder_unauth_locked_nonzero_has_obligations` | tecHAS_OBLIGATIONS | verified |
| C21 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:83-88`; `holder_unauth_locked_nonzero_issuance_absent_tef_internal` | tefINTERNAL | verified |
| C22 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:73-91`; `holder_unauth_amount_checked_before_locked` | tecHAS_OBLIGATIONS (amount branch) | verified |
| C23 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:83-96`; `holder_unauth_zero_amounts_locked_absent_success` | tesSUCCESS without issuance | verified |
| C24 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:92-94`; `holder_unauth_vault_locked_no_permission` | tecNO_PERMISSION | verified |
| C25 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:92-96`; `holder_unauth_locked_flag_vault_feature_off_success` | tesSUCCESS | verified |
| C26 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:100-104`; `holder_create_issuance_absent_not_found` | tecOBJECT_NOT_FOUND | verified |
| C27 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:106-111`; `holder_create_issuer_self_no_permission_precedes_duplicate` | tecNO_PERMISSION (issuer-self branch) | verified |
| C28 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:110-111`; `holder_create_duplicate` | tecDUPLICATE | verified |
| C29 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:100-113`; `holder_create_success` | tesSUCCESS | verified |
| C30 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:116-123`; `issuer_holder_account_absent_no_dst_precedes_issuance` | tecNO_DST | verified |
| C31 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:120-123`; `issuer_issuance_absent_not_found` | tecOBJECT_NOT_FOUND | verified |
| C32 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:134-140`; `issuer_non_issuer_no_permission_precedes_require_auth` | tecNO_PERMISSION (non-issuer branch) | verified |
| C33 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:137-145`; `issuer_require_auth_absent_no_auth` | tecNO_AUTH | verified |
| C34 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:142-151`; `issuer_holder_mpt_absent_not_found_precedes_pseudo` | tecOBJECT_NOT_FOUND (holder-entry branch) | verified |
| C35 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:147-151`; `issuer_pseudo_holder_no_permission` | tecNO_PERMISSION (pseudo branch) | verified |
| C36 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:116-153`; `issuer_preclaim_success_both_flag_values` | tesSUCCESS both flag values | verified |
| C37 | `src/libxrpl/ledger/View.cpp:1547-1549`; `apply_account_missing_tec_internal` | tecINTERNAL, no effects | verified |
| C38 | `src/libxrpl/ledger/View.cpp:1566-1576`; `apply_holder_delete_success_effect_order` | dirRemove, owner count -1, erase in order | verified |
| C39 | `src/libxrpl/ledger/View.cpp:1561-1564`; `apply_holder_delete_missing_or_nonzero_tec_internal` | tecINTERNAL | verified |
| C40 | `src/libxrpl/ledger/View.cpp:1566-1571`; `apply_holder_delete_dir_remove_fail_tec_internal` | tecINTERNAL, no decrement or erase | verified |
| C41 | `src/libxrpl/ledger/View.cpp:1608-1621`; `apply_holder_create_success_effects` | dirLink, create flags 0, owner count +1 | verified |
| C42 | `src/libxrpl/ledger/View.cpp:1588-1594`; `apply_holder_create_reserve_waived_owner_lt2` | tesSUCCESS at prior balance 0 | verified |
| C43 | `src/libxrpl/ledger/View.cpp:1593-1594`; `apply_holder_create_insufficient_reserve` | tecINSUFFICIENT_RESERVE | verified |
| C44 | `src/libxrpl/ledger/View.cpp:1593-1594`; `apply_holder_create_reserve_boundary_equal_success` | tesSUCCESS at equality | verified |
| C45 | `src/libxrpl/ledger/View.cpp:1596-1606`; `apply_holder_create_invalid_issuance_lending_tec_internal` | tecINTERNAL | verified |
| C46 | `src/libxrpl/ledger/View.cpp:1608-1611`; `apply_holder_create_dir_link_failure_passthrough` | dirLink result unchanged | verified |
| C47 | `src/libxrpl/ledger/View.cpp:1624-1626`; `apply_issuer_issuance_absent_tec_internal` | tecINTERNAL | verified |
| C48 | `src/libxrpl/ledger/View.cpp:1631-1632`; `apply_issuer_non_issuer_tec_internal` | tecINTERNAL | verified |
| C49 | `src/libxrpl/ledger/View.cpp:1634-1636`; `apply_issuer_holder_mpt_absent_tec_internal` | tecINTERNAL | verified |
| C50 | `src/libxrpl/ledger/View.cpp:1638-1654; include/xrpl/protocol/LedgerFormats.h:200-201`; `apply_issuer_authorize_sets_bit_preserving_others` | set lsfMPTAuthorized, update | verified |
| C51 | `src/libxrpl/ledger/View.cpp:1650-1654`; `apply_issuer_authorize_already_set_update_only` | tesSUCCESS, update only | verified |
| C52 | `src/libxrpl/ledger/View.cpp:1641-1654`; `apply_issuer_unauthorize_clears_bit` | clear lsfMPTAuthorized, update | verified |
| C53 | `src/libxrpl/ledger/View.cpp:1650-1654`; `apply_issuer_unauthorize_already_clear_update_only` | tesSUCCESS, update only | verified |
| C54 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:163-169`; `create_helper_dir_insert_fail_tec_dir_full` | tecDIR_FULL | verified |
| C55 | `src/xrpld/app/tx/detail/MPTokenAuthorize.cpp:165-179`; `create_helper_success_fields` | dirInsert, create with flags, owner node, insert | verified |
| C56 | `src/xrpld/app/tx/detail/InvariantCheck.cpp:1575-1619`; `invariant_holder_one_issuer_zero_no_issuance_change` | holder one created/deleted, issuer none, no issuance change | verified |
