#!/usr/bin/env python3
"""Synthetic branch model of MPTokenAuthorize at a pinned commit.

This harness is synthetic: it does NOT execute postfiatd, does not build or
link any upstream code, and observes no ledger. It mirrors, in pure Python
(standard library only), the branch order read from the pinned source:
feature gate and flag mask in generic preflight, the transactor's own
preflight, generic preclaim checks, the transactor's preclaim (holder and
issuer paths), doApply via authorizeMPToken, and the createMPToken helper.
Result strings are the TER names used by that source; two labels
("format_rejected", "unreachable_fallthrough") are modelling labels for
paths where the source produces no TER at all, and are marked as such in
the report.
"""

import hashlib
import json
import sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"

TF_FULLY_CANONICAL_SIG = 0x80000000
TF_INNER_BATCH_TXN = 0x40000000
TF_UNIVERSAL = TF_FULLY_CANONICAL_SIG | TF_INNER_BATCH_TXN
TF_MPT_UNAUTHORIZE = 0x00000001
# tfMPTokenAuthorizeMask = ~(tfUniversal | tfMPTUnauthorize) (32-bit)
AUTHORIZE_MASK = (~(TF_UNIVERSAL | TF_MPT_UNAUTHORIZE)) & 0xFFFFFFFF
LSF_MPT_LOCKED = 0x00000001
LSF_MPT_AUTHORIZED = 0x00000002
UINT64_MAX = (1 << 64) - 1

TX_FIELDS = (("sfMPTokenIssuanceID", "soeREQUIRED"),
             ("sfHolder", "soeOPTIONAL"))


def format_check(present_fields):
    """Template format: every soeREQUIRED field must be present.

    A missing required field is rejected during transaction construction,
    before any TER exists; the model labels that outcome.
    """
    for name, style in TX_FIELDS:
        if style == "soeREQUIRED" and name not in present_fields:
            return "format_rejected"
    return "format_ok"


def gate(feature_mptokens_v1):
    """Generic invokePreflight feature check, before anything else."""
    if not feature_mptokens_v1:
        return "temDISABLED"
    return "tesSUCCESS"


def flag_check(flags, feature_batch=True):
    """preflight0 mask check, then preflight1 inner-batch feature check."""
    if flags & AUTHORIZE_MASK:
        return "temINVALID_FLAG"
    if flags & TF_INNER_BATCH_TXN and not feature_batch:
        return "temINVALID_FLAG"
    return "tesSUCCESS"


def own_preflight(account, holder):
    """MPTokenAuthorize::preflight: account equal to holder is malformed.

    holder is None when the optional field is absent; an account ID never
    equals an absent optional, so that case passes.
    """
    if holder is not None and account == holder:
        return "temMALFORMED"
    return "tesSUCCESS"


def preclaim(holder_present=False, unauthorize=False, mpt_exists=False,
             amount=0, locked=None, issuance_exists=True,
             account_is_issuer=False, holder_account_exists=True,
             require_auth=True, holder_mpt_exists=True, pseudo=False,
             vault_feature=False, mpt_locked_flag=False):
    """Transactor preclaim in source order. Returns (result, branch).

    locked is None when the optional field is absent (value_or(0)).
    """
    if not holder_present:
        # Holder path: account is the holder, holder field unused.
        if unauthorize:
            if not mpt_exists:
                return ("tecOBJECT_NOT_FOUND", "holder_delete_mpt_absent")
            if amount != 0:
                if not issuance_exists:
                    return ("tefINTERNAL", "holder_delete_amount_no_issuance")
                return ("tecHAS_OBLIGATIONS", "holder_delete_amount_nonzero")
            if (locked if locked is not None else 0) != 0:
                if not issuance_exists:
                    return ("tefINTERNAL", "holder_delete_locked_no_issuance")
                return ("tecHAS_OBLIGATIONS", "holder_delete_locked_nonzero")
            if vault_feature and mpt_locked_flag:
                return ("tecNO_PERMISSION", "holder_delete_vault_locked")
            return ("tesSUCCESS", "holder_delete_ok")
        # Holder create path.
        if not issuance_exists:
            return ("tecOBJECT_NOT_FOUND", "holder_create_issuance_absent")
        if account_is_issuer:
            return ("tecNO_PERMISSION", "holder_create_issuer_self")
        if mpt_exists:
            return ("tecDUPLICATE", "holder_create_duplicate")
        return ("tesSUCCESS", "holder_create_ok")
    # Issuer path: account is the issuer, holder field names the holder.
    if not holder_account_exists:
        return ("tecNO_DST", "issuer_holder_account_absent")
    if not issuance_exists:
        return ("tecOBJECT_NOT_FOUND", "issuer_issuance_absent")
    if not account_is_issuer:
        return ("tecNO_PERMISSION", "issuer_not_issuer")
    if not require_auth:
        return ("tecNO_AUTH", "issuer_require_auth_absent")
    if not holder_mpt_exists:
        return ("tecOBJECT_NOT_FOUND", "issuer_holder_mpt_absent")
    if pseudo:
        return ("tecNO_PERMISSION", "issuer_pseudo_holder")
    return ("tesSUCCESS", "issuer_ok")


def do_apply(account_exists=True, holder_present=False, unauthorize=False,
             mpt_exists=True, amount=0, dir_remove_ok=True, owner_count=1,
             prior_balance=0, reserve_amount=0, issuance_exists=True,
             account_is_issuer=False, dir_link_result="tesSUCCESS",
             holder_mpt_exists=True, flags_in=0, lending_feature=True):
    """authorizeMPToken in source order. Returns (result, effects).

    reserve_amount models view.fees().accountReserve(owner_count + 1);
    the model does not compute fee schedules. When the defensive
    invalid-issuance check fires without featureLendingProtocol, the
    source marks the path UNREACHABLE and falls through; the model
    labels that instead of inventing a code.
    """
    if not account_exists:
        return ("tecINTERNAL", ())
    if not holder_present:
        if unauthorize:
            if not mpt_exists or amount != 0:
                return ("tecINTERNAL", ())
            if not dir_remove_ok:
                return ("tecINTERNAL", ("dir_remove_attempted_keep_root_false",))
            return ("tesSUCCESS",
                    ("dir_remove_keep_root_false",
                     "owner_count_%d_to_%d" % (owner_count, owner_count - 1),
                     "erase_mptoken"))
        reserve_create = 0 if owner_count < 2 else reserve_amount
        if prior_balance < reserve_create:
            return ("tecINSUFFICIENT_RESERVE", ())
        if not issuance_exists or account_is_issuer:
            if lending_feature:
                return ("tecINTERNAL", ())
            return ("unreachable_fallthrough", ())
        if dir_link_result != "tesSUCCESS":
            return (dir_link_result, ())
        return ("tesSUCCESS",
                ("dir_link", "create_mptoken_flags_0",
                 "owner_count_%d_to_%d" % (owner_count, owner_count + 1)))
    # Issuer path.
    if not issuance_exists:
        return ("tecINTERNAL", ())
    if not account_is_issuer:
        return ("tecINTERNAL", ())
    if not holder_mpt_exists:
        return ("tecINTERNAL", ())
    if unauthorize:
        flags_out = flags_in & ~LSF_MPT_AUTHORIZED
    else:
        flags_out = flags_in | LSF_MPT_AUTHORIZED
    effects = []
    if flags_in != flags_out:
        effects.append("set_flags_%d_to_%d" % (flags_in, flags_out))
    effects.append("update_mptoken")
    return ("tesSUCCESS", tuple(effects))


def create_helper(dir_insert_ok=True, flags=0):
    """MPTokenAuthorize::createMPToken helper. Returns (result, effects)."""
    if not dir_insert_ok:
        return ("tecDIR_FULL", ())
    return ("tesSUCCESS",
            ("dir_insert_owner_dir",
             "create_mptoken_flags_%d" % flags,
             "set_owner_node", "insert_mptoken"))


def apply_flow(feature_mptokens_v1=True, flags=0, feature_batch=True,
               account="acct", holder=None, generic_preclaim="tesSUCCESS",
               **kw):
    """Full modelled flow: gate, flags, own preflight, generic preclaim,
    own preclaim, then doApply only on preclaim success."""
    result = gate(feature_mptokens_v1)
    if result != "tesSUCCESS":
        return (result, ())
    result = flag_check(flags, feature_batch)
    if result != "tesSUCCESS":
        return (result, ())
    result = own_preflight(account, holder)
    if result != "tesSUCCESS":
        return (result, ())
    if generic_preclaim != "tesSUCCESS":
        return (generic_preclaim, ())
    unauthorize = bool(flags & TF_MPT_UNAUTHORIZE)
    pre_kw = {k: kw[k] for k in
              ("mpt_exists", "amount", "locked", "issuance_exists",
               "account_is_issuer", "holder_account_exists", "require_auth",
               "holder_mpt_exists", "pseudo", "vault_feature",
               "mpt_locked_flag") if k in kw}
    result, _branch = preclaim(holder_present=holder is not None,
                               unauthorize=unauthorize, **pre_kw)
    if result != "tesSUCCESS":
        return (result, ())
    apply_kw = {k: kw[k] for k in
                ("account_exists", "mpt_exists", "amount", "dir_remove_ok",
                 "owner_count", "prior_balance", "reserve_amount",
                 "issuance_exists", "account_is_issuer", "dir_link_result",
                 "holder_mpt_exists", "flags_in", "lending_feature")
                if k in kw}
    return do_apply(holder_present=holder is not None,
                    unauthorize=unauthorize, **apply_kw)


def check(case, detail, condition):
    return {"case": case, "detail": detail, "pass": bool(condition)}


def run_cases():
    cases = []
    add = cases.append

    # Format, feature gate, flags.
    add(check("format_required_present_holder_absent",
              "required sfMPTokenIssuanceID present, optional sfHolder "
              "absent: format ok",
              format_check({"sfMPTokenIssuanceID"}) == "format_ok"))
    add(check("format_required_absent_rejected",
              "required field absent: template construction rejects, no TER",
              format_check({"sfHolder"}) == "format_rejected"))
    add(check("format_holder_optional",
              "exactly two fields, one soeREQUIRED and one soeOPTIONAL; "
              "holder present also format ok",
              TX_FIELDS == (("sfMPTokenIssuanceID", "soeREQUIRED"),
                            ("sfHolder", "soeOPTIONAL"))
              and format_check({"sfMPTokenIssuanceID", "sfHolder"})
              == "format_ok"))
    add(check("gate_mptokensv1_off_tem_disabled",
              "featureMPTokensV1 off -> temDISABLED",
              gate(False) == "temDISABLED"))
    add(check("gate_mptokensv1_on_passes",
              "featureMPTokensV1 on -> gate passes",
              gate(True) == "tesSUCCESS"))
    add(check("gate_off_precedes_invalid_flag_and_self_holder",
              "gate off plus invalid flag plus account==holder -> "
              "temDISABLED first",
              apply_flow(feature_mptokens_v1=False, flags=0x2,
                         account="a", holder="a")[0] == "temDISABLED"))
    add(check("flags_zero_pass",
              "flags=0 passes mask check",
              flag_check(0) == "tesSUCCESS"))
    add(check("flags_unauthorize_pass",
              "tfMPTUnauthorize (0x00000001) is the one permitted "
              "transaction-specific bit",
              flag_check(TF_MPT_UNAUTHORIZE) == "tesSUCCESS"))
    add(check("flags_universal_pass",
              "tfFullyCanonicalSig and tfInnerBatchTxn (featureBatch on) "
              "pass, alone and with tfMPTUnauthorize",
              flag_check(TF_UNIVERSAL, True) == "tesSUCCESS"
              and flag_check(TF_UNIVERSAL | TF_MPT_UNAUTHORIZE, True)
              == "tesSUCCESS"))
    add(check("flags_inner_batch_without_batch_feature_invalid",
              "tfInnerBatchTxn with featureBatch off -> temINVALID_FLAG",
              flag_check(TF_INNER_BATCH_TXN, False) == "temINVALID_FLAG"))
    add(check("flags_bit1_invalid",
              "flags=0x00000002 -> temINVALID_FLAG",
              flag_check(0x00000002) == "temINVALID_FLAG"))
    add(check("flags_all_bits_invalid",
              "flags=0xFFFFFFFF -> temINVALID_FLAG",
              flag_check(0xFFFFFFFF) == "temINVALID_FLAG"))

    # The transactor's own preflight.
    add(check("preflight_self_holder_tem_malformed",
              "sfAccount == sfHolder -> temMALFORMED",
              own_preflight("a", "a") == "temMALFORMED"))
    add(check("preflight_holder_absent_success",
              "sfHolder absent: account never equals absent optional -> "
              "tesSUCCESS",
              own_preflight("a", None) == "tesSUCCESS"))
    add(check("preflight_holder_different_success",
              "sfHolder different from sfAccount -> tesSUCCESS; existence "
              "is not read here",
              own_preflight("a", "b") == "tesSUCCESS"))

    # Generic preclaim ordering.
    add(check("generic_preclaim_failure_precedes_own",
              "generic check failure returned before own preclaim runs",
              apply_flow(generic_preclaim="temBAD_SEQUENCE",
                         issuance_exists=False)[0] == "temBAD_SEQUENCE"))

    # Preclaim, holder unauthorize/delete path.
    add(check("holder_unauth_mpt_absent_not_found_issuance_absent_too",
              "MPToken absent -> tecOBJECT_NOT_FOUND even when the "
              "issuance is also absent (checked first, by design)",
              preclaim(unauthorize=True, mpt_exists=False,
                       issuance_exists=False)
              == ("tecOBJECT_NOT_FOUND", "holder_delete_mpt_absent")))
    add(check("holder_unauth_amount_nonzero_has_obligations",
              "sfMPTAmount=1 (and 2^64-1) with issuance present -> "
              "tecHAS_OBLIGATIONS",
              preclaim(unauthorize=True, mpt_exists=True, amount=1)
              == ("tecHAS_OBLIGATIONS", "holder_delete_amount_nonzero")
              and preclaim(unauthorize=True, mpt_exists=True,
                           amount=UINT64_MAX)[0] == "tecHAS_OBLIGATIONS"))
    add(check("holder_unauth_amount_nonzero_issuance_absent_tef_internal",
              "sfMPTAmount nonzero but issuance absent -> tefINTERNAL",
              preclaim(unauthorize=True, mpt_exists=True, amount=1,
                       issuance_exists=False)
              == ("tefINTERNAL", "holder_delete_amount_no_issuance")))
    add(check("holder_unauth_locked_nonzero_has_obligations",
              "amount 0, sfLockedAmount=1 -> tecHAS_OBLIGATIONS",
              preclaim(unauthorize=True, mpt_exists=True, amount=0,
                       locked=1)
              == ("tecHAS_OBLIGATIONS", "holder_delete_locked_nonzero")))
    add(check("holder_unauth_locked_nonzero_issuance_absent_tef_internal",
              "amount 0, locked nonzero, issuance absent -> tefINTERNAL",
              preclaim(unauthorize=True, mpt_exists=True, amount=0,
                       locked=1, issuance_exists=False)
              == ("tefINTERNAL", "holder_delete_locked_no_issuance")))
    add(check("holder_unauth_amount_checked_before_locked",
              "both nonzero: amount branch reported first",
              preclaim(unauthorize=True, mpt_exists=True, amount=3,
                       locked=4)[1] == "holder_delete_amount_nonzero"))
    add(check("holder_unauth_zero_amounts_locked_absent_success",
              "amount 0, locked absent (value_or 0) or 0 -> tesSUCCESS, "
              "issuance existence not required",
              preclaim(unauthorize=True, mpt_exists=True, amount=0,
                       locked=None, issuance_exists=False)
              == ("tesSUCCESS", "holder_delete_ok")
              and preclaim(unauthorize=True, mpt_exists=True, amount=0,
                           locked=0)[0] == "tesSUCCESS"))
    add(check("holder_unauth_vault_locked_no_permission",
              "featureSingleAssetVault on and lsfMPTLocked set -> "
              "tecNO_PERMISSION",
              preclaim(unauthorize=True, mpt_exists=True, amount=0,
                       vault_feature=True, mpt_locked_flag=True)
              == ("tecNO_PERMISSION", "holder_delete_vault_locked")))
    add(check("holder_unauth_locked_flag_vault_feature_off_success",
              "lsfMPTLocked set but featureSingleAssetVault off -> "
              "tesSUCCESS",
              preclaim(unauthorize=True, mpt_exists=True, amount=0,
                       vault_feature=False, mpt_locked_flag=True)[0]
              == "tesSUCCESS"
              and preclaim(unauthorize=True, mpt_exists=True, amount=0,
                           vault_feature=True, mpt_locked_flag=False)[0]
              == "tesSUCCESS"))

    # Preclaim, holder create path.
    add(check("holder_create_issuance_absent_not_found",
              "issuance absent -> tecOBJECT_NOT_FOUND, before duplicate "
              "check",
              preclaim(issuance_exists=False, mpt_exists=True)
              == ("tecOBJECT_NOT_FOUND", "holder_create_issuance_absent")))
    add(check("holder_create_issuer_self_no_permission_precedes_duplicate",
              "account is issuer -> tecNO_PERMISSION even if an MPToken "
              "already exists",
              preclaim(account_is_issuer=True, mpt_exists=True)
              == ("tecNO_PERMISSION", "holder_create_issuer_self")))
    add(check("holder_create_duplicate",
              "MPToken already exists -> tecDUPLICATE",
              preclaim(mpt_exists=True)
              == ("tecDUPLICATE", "holder_create_duplicate")))
    add(check("holder_create_success",
              "issuance present, not issuer, no MPToken -> tesSUCCESS",
              preclaim() == ("tesSUCCESS", "holder_create_ok")))

    # Preclaim, issuer path.
    add(check("issuer_holder_account_absent_no_dst_precedes_issuance",
              "holder account absent -> tecNO_DST even when issuance is "
              "also absent",
              preclaim(holder_present=True, holder_account_exists=False,
                       issuance_exists=False)
              == ("tecNO_DST", "issuer_holder_account_absent")))
    add(check("issuer_issuance_absent_not_found",
              "holder present, issuance absent -> tecOBJECT_NOT_FOUND",
              preclaim(holder_present=True, issuance_exists=False)
              == ("tecOBJECT_NOT_FOUND", "issuer_issuance_absent")))
    add(check("issuer_non_issuer_no_permission_precedes_require_auth",
              "account is not issuer -> tecNO_PERMISSION even without "
              "lsfMPTRequireAuth",
              preclaim(holder_present=True, account_is_issuer=False,
                       require_auth=False)
              == ("tecNO_PERMISSION", "issuer_not_issuer")))
    add(check("issuer_require_auth_absent_no_auth",
              "issuer but lsfMPTRequireAuth unset -> tecNO_AUTH, before "
              "holder MPToken check",
              preclaim(holder_present=True, account_is_issuer=True,
                       require_auth=False, holder_mpt_exists=False)
              == ("tecNO_AUTH", "issuer_require_auth_absent")))
    add(check("issuer_holder_mpt_absent_not_found_precedes_pseudo",
              "holder MPToken absent -> tecOBJECT_NOT_FOUND even for a "
              "pseudo-account holder",
              preclaim(holder_present=True, account_is_issuer=True,
                       holder_mpt_exists=False, pseudo=True)
              == ("tecOBJECT_NOT_FOUND", "issuer_holder_mpt_absent")))
    add(check("issuer_pseudo_holder_no_permission",
              "pseudo-account holder (vault/loan-broker) -> "
              "tecNO_PERMISSION",
              preclaim(holder_present=True, account_is_issuer=True,
                       pseudo=True)
              == ("tecNO_PERMISSION", "issuer_pseudo_holder")))
    add(check("issuer_preclaim_success_both_flag_values",
              "all issuer checks pass -> tesSUCCESS with and without "
              "tfMPTUnauthorize (flag not read on this path)",
              preclaim(holder_present=True, account_is_issuer=True,
                       unauthorize=False) == ("tesSUCCESS", "issuer_ok")
              and preclaim(holder_present=True, account_is_issuer=True,
                           unauthorize=True) == ("tesSUCCESS", "issuer_ok")))

    # doApply via authorizeMPToken.
    add(check("apply_account_missing_tec_internal",
              "submitter account entry absent -> tecINTERNAL, no effects",
              do_apply(account_exists=False) == ("tecINTERNAL", ())))
    add(check("apply_holder_delete_success_effect_order",
              "effects in order: dirRemove (keepRoot=false), owner count "
              "-1, erase MPToken",
              do_apply(unauthorize=True, owner_count=3)
              == ("tesSUCCESS",
                  ("dir_remove_keep_root_false", "owner_count_3_to_2",
                   "erase_mptoken"))))
    add(check("apply_holder_delete_missing_or_nonzero_tec_internal",
              "MPToken absent or amount nonzero at apply -> tecINTERNAL",
              do_apply(unauthorize=True, mpt_exists=False)
              == ("tecINTERNAL", ())
              and do_apply(unauthorize=True, amount=1)
              == ("tecINTERNAL", ())))
    add(check("apply_holder_delete_dir_remove_fail_tec_internal",
              "dirRemove false -> tecINTERNAL, no decrement or erase",
              do_apply(unauthorize=True, dir_remove_ok=False)
              == ("tecINTERNAL", ("dir_remove_attempted_keep_root_false",))))
    add(check("apply_holder_create_success_effects",
              "effects: dirLink, create MPToken with flags 0, owner "
              "count +1",
              do_apply(owner_count=2, prior_balance=100, reserve_amount=50)
              == ("tesSUCCESS",
                  ("dir_link", "create_mptoken_flags_0",
                   "owner_count_2_to_3"))))
    add(check("apply_holder_create_reserve_waived_owner_lt2",
              "owner count 0 or 1: reserveCreate is zero, prior balance "
              "0 still succeeds",
              do_apply(owner_count=0, prior_balance=0,
                       reserve_amount=999)[0] == "tesSUCCESS"
              and do_apply(owner_count=1, prior_balance=0,
                           reserve_amount=999)[0] == "tesSUCCESS"))
    add(check("apply_holder_create_insufficient_reserve",
              "owner count 2, prior balance below reserve -> "
              "tecINSUFFICIENT_RESERVE",
              do_apply(owner_count=2, prior_balance=49, reserve_amount=50)
              == ("tecINSUFFICIENT_RESERVE", ())))
    add(check("apply_holder_create_reserve_boundary_equal_success",
              "prior balance exactly equal to reserve -> tesSUCCESS "
              "(strict less-than check)",
              do_apply(owner_count=2, prior_balance=50,
                       reserve_amount=50)[0] == "tesSUCCESS"))
    add(check("apply_holder_create_invalid_issuance_lending_tec_internal",
              "issuance absent or account is issuer, featureLendingProtocol "
              "on -> tecINTERNAL",
              do_apply(owner_count=0, issuance_exists=False)
              == ("tecINTERNAL", ())
              and do_apply(owner_count=0, account_is_issuer=True)
              == ("tecINTERNAL", ())))
    add(check("apply_holder_create_dir_link_failure_passthrough",
              "dirLink failure result returned unchanged",
              do_apply(owner_count=0, dir_link_result="tecDIR_FULL")
              == ("tecDIR_FULL", ())))
    add(check("apply_issuer_issuance_absent_tec_internal",
              "issuer path, issuance absent at apply -> tecINTERNAL",
              do_apply(holder_present=True, issuance_exists=False)
              == ("tecINTERNAL", ())))
    add(check("apply_issuer_non_issuer_tec_internal",
              "issuer path, account not issuer at apply -> tecINTERNAL",
              do_apply(holder_present=True, account_is_issuer=False)
              == ("tecINTERNAL", ())))
    add(check("apply_issuer_holder_mpt_absent_tec_internal",
              "issuer path, holder MPToken absent at apply -> tecINTERNAL",
              do_apply(holder_present=True, account_is_issuer=True,
                       holder_mpt_exists=False) == ("tecINTERNAL", ())))
    add(check("apply_issuer_authorize_sets_bit_preserving_others",
              "authorize sets lsfMPTAuthorized, preserving other flag "
              "bits, then updates",
              do_apply(holder_present=True, account_is_issuer=True,
                       flags_in=LSF_MPT_LOCKED)
              == ("tesSUCCESS",
                  ("set_flags_1_to_3", "update_mptoken"))))
    add(check("apply_issuer_authorize_already_set_update_only",
              "already authorized: no flag write, update still performed, "
              "tesSUCCESS",
              do_apply(holder_present=True, account_is_issuer=True,
                       flags_in=LSF_MPT_AUTHORIZED)
              == ("tesSUCCESS", ("update_mptoken",))))
    add(check("apply_issuer_unauthorize_clears_bit",
              "unauthorize clears lsfMPTAuthorized, preserving other bits",
              do_apply(holder_present=True, account_is_issuer=True,
                       unauthorize=True,
                       flags_in=LSF_MPT_LOCKED | LSF_MPT_AUTHORIZED)
              == ("tesSUCCESS",
                  ("set_flags_3_to_1", "update_mptoken"))))
    add(check("apply_issuer_unauthorize_already_clear_update_only",
              "already unauthorized: no flag write, update still "
              "performed, tesSUCCESS",
              do_apply(holder_present=True, account_is_issuer=True,
                       unauthorize=True, flags_in=0)
              == ("tesSUCCESS", ("update_mptoken",))))

    # createMPToken helper (not called by doApply; used by other paths).
    add(check("create_helper_dir_insert_fail_tec_dir_full",
              "dirInsert returns no node -> tecDIR_FULL, nothing inserted",
              create_helper(dir_insert_ok=False) == ("tecDIR_FULL", ())))
    add(check("create_helper_success_fields",
              "dirInsert, create with caller-supplied flags, set owner "
              "node, insert",
              create_helper(flags=LSF_MPT_AUTHORIZED)
              == ("tesSUCCESS",
                  ("dir_insert_owner_dir", "create_mptoken_flags_2",
                   "set_owner_node", "insert_mptoken"))))

    # Invariant shape and negative space.
    holder_create = do_apply(owner_count=0)[1]
    holder_delete = do_apply(unauthorize=True, owner_count=1)[1]
    issuer_effects = do_apply(holder_present=True,
                              account_is_issuer=True)[1]
    add(check("invariant_holder_one_issuer_zero_no_issuance_change",
              "holder success creates or deletes exactly one MPToken; "
              "issuer success creates/deletes none; no issuance entry "
              "is created or deleted on any path",
              sum("create_mptoken" in e for e in holder_create) == 1
              and sum("erase_mptoken" in e for e in holder_delete) == 1
              and not any("create" in e or "erase" in e
                          for e in issuer_effects)
              and not any("issuance" in e for e in
                          holder_create + holder_delete + issuer_effects)))

    return cases


def main():
    results = run_cases()
    passed = sum(1 for r in results if r["pass"])
    total = len(results)
    compact = json.dumps(results, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(compact.encode("utf-8")).hexdigest()
    payload = {
        "pin": PIN,
        "passed": passed,
        "total": total,
        "overall_pass": passed == total,
        "digest": digest,
        "cases": results,
    }
    sys.stdout.write(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    if passed == total:
        sys.stderr.write(
            "HARNESS PASS: %d/%d cases passed\n" % (passed, total))
    else:
        sys.stderr.write(
            "HARNESS FAIL: %d/%d cases passed\n" % (passed, total))
    sys.stderr.write("digest: %s\n" % digest)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
