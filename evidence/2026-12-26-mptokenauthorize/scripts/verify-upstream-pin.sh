#!/usr/bin/env bash
# Anchors-only check: this script verifies that the pinned upstream commit
# exists and that the source anchors cited in REPORT.md are present at that
# commit. It does not build or execute upstream code and does not verify
# behaviour beyond the presence of those anchors.
set -euo pipefail

PIN="0085a1ff885d6a446369cf73a4430f75af22be55"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

git init -q "$WORK/repo"
git -C "$WORK/repo" remote add origin https://github.com/postfiatorg/postfiatd.git
git -C "$WORK/repo" fetch -q --depth 1 origin "$PIN"
git -C "$WORK/repo" checkout -q FETCH_HEAD

HEAD="$(git -C "$WORK/repo" rev-parse HEAD)"
if [ "$HEAD" != "$PIN" ]; then
  echo "PIN MISMATCH: HEAD=$HEAD expected=$PIN" >&2
  exit 1
fi
echo "PIN VERIFIED: $PIN"

cd "$WORK/repo"
grep -n "MPTokenAuthorize::getFlagsMask" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "MPTokenAuthorize::preflight" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "MPTokenAuthorize::preclaim" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "MPTokenAuthorize::createMPToken" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "MPTokenAuthorize::doApply" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "temMALFORMED" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "tecOBJECT_NOT_FOUND" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "tecHAS_OBLIGATIONS" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "tefINTERNAL" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "tecDUPLICATE" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "tecNO_DST" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "tecNO_AUTH" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "tecNO_PERMISSION" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "tecDIR_FULL" src/xrpld/app/tx/detail/MPTokenAuthorize.cpp
grep -n "ttMPTOKEN_AUTHORIZE, 57" include/xrpl/protocol/detail/transactions.macro
grep -n "tfMPTokenAuthorizeMask" include/xrpl/protocol/TxFlags.h
grep -n "tfMPTUnauthorize" include/xrpl/protocol/TxFlags.h
grep -n "featureMPTokensV1" include/xrpl/protocol/detail/transactions.macro
grep -n "ltMPTOKEN, 0x007f" include/xrpl/protocol/detail/ledger_entries.macro
grep -n "authorizeMPToken" src/libxrpl/ledger/View.cpp | head -n 1

echo "UPSTREAM PIN CHECK PASS"
