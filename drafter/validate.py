"""
validate.py -- the deterministic half of the draft-queue drafter.

Everything in here used to be done by a model reading its own markdown back out
of ~/Claude/memory/projects/fireflies-pending-review/*.md. That round trip is
what produced four malformed payloads in a single run on 2026-08-18 (three
different wrong shapes), and roughly 900 words of increasingly emphatic prose in
SKILL.md A6a trying to prevent it.

The model no longer writes payload JSON into a document for a later pass to
re-parse. It emits a payload object, this file validates it, and an invalid
payload never becomes a sendable card.

Pure functions, no network. See state.py for the GitHub API side.
"""

from __future__ import annotations

import difflib
import json
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any

# client_aliases.py lives at repo root; this file runs as `python
# drafter/validate.py`, whose sys.path[0] is drafter/, not the root -- add it
# explicitly rather than assuming cwd. Still "no network": config.json is a
# committed repo file, same as generate.py/build_timeline.js reading it
# directly, and client_aliases.py itself has zero dependencies (no requests,
# no dotenv) so this stays safe to import from a module that's otherwise pure.
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)
from client_aliases import resolve_client as _resolve_client  # noqa: E402

with open(os.path.join(_REPO_ROOT, "config.json")) as _f:
    _CLIENTS_CONFIG = json.load(_f).get("clients", {})


def canonical_client_name(name: str | None) -> str | None:
    """§19b's group-match axis needs this: Monday's own group titles for one
    client aren't even consistent with each other across boards (CRM/Web+SEO
    show "Quality HVAC by FIbid", Ads/Video show "Quality HVAC" for the same
    client) -- comparing raw `group` strings misses that they're the same
    client. Resolves through the same config.json alias table generate.py
    already uses. Falls back to the original string when nothing resolves
    (a genuinely new/unmapped name is a real value, not an error)."""
    if not name:
        return name
    resolved = _resolve_client(name, _CLIENTS_CONFIG)
    return resolved if resolved != "Unmapped" else name


# ---------------------------------------------------------------------------
# payload validation  (replaces SKILL.md A6a)
# ---------------------------------------------------------------------------

# Fields each mode requires. updateBody is required by all three.
REQUIRED_BY_MODE: dict[str, tuple[str, ...]] = {
    "create_item":    ("boardId", "groupId", "itemName", "updateBody"),
    "create_subitem": ("boardId", "parentItemId", "itemName", "updateBody"),
    "update_only":    ("existingItemId", "itemName", "updateBody"),
}

# Fields that must never appear. columnValues is server-computed at send time by
# lib/monday.js -- a hand-authored one silently overrode assignment and shipped
# updates that notified nobody (11 cards, 2026-08-14). "board" and "group" are
# human-readable display labels, not payload fields; they leaked in once when a
# model copied the wrong fenced block.
FORBIDDEN = ("columnValues", "board", "group")

VALID_STATUSES = ("ready", "confirm", "blocked", "exists", "sent", "done", "ignored")
VALID_NULL_REASONS = ("multi-item", "content-conflict", "unmapped-client", "parse-error")

# Cards still eligible to be matched against by the §19b pending-queue audit.
# Excludes sent/done (already real, or already decided) and ignored (already
# consumed separately as negative signal via ignoreReason -- see §29 and A5's
# ignored-card check; double-counting it here would be re-litigating a
# decision Naz already made).
NON_TERMINAL_STATUSES = ("ready", "confirm", "blocked", "exists")


# ---------------------------------------------------------------------------
# body length cap  (drafting-rules.md §7)
# ---------------------------------------------------------------------------
#
# The §7 rules have always had a floor (lib/monday.js's
# checkUpdateBodySubstance, MIN_CONTENT_LINES/MIN_TOTAL_WORDS) and no ceiling,
# and the queue drifted straight up into the gap: 29 live ready cards on
# 2026-09-09 ran 276-847 content words, median 461, for work that is often a
# single test. maadilaw-agreement-cancellation spent 400 words to say "check
# whether Mark as declined actually blocks signing." The ceiling is set below
# that card deliberately -- it is the example Naz named, so it has to fail.
#
# MAX_BODY_WORDS is the hard gate. SOFT_BODY_WORDS is the target a
# single-deliverable card should land under -- not enforced here (a genuinely
# multi-deliverable item is allowed to be longer), reported by the run summary
# so the drift stays visible instead of silent.
MAX_BODY_WORDS = 350
SOFT_BODY_WORDS = 250

# Fourth port of lib/monday.js's updateBodyContentLines -- same reason the
# text-similarity matcher is ported three times (separate processes, no shared
# runtime). Must stay behaviorally identical to it: the floor and the ceiling
# have to count the same words, or a body can clear one parser and fail the
# other.
_LI_OPEN_RE = re.compile(r"<li[^>]*>", re.I)
_LINE_BREAK_RE = re.compile(r"</li>|<br\s*/?>|</p>", re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_ENTITIES = (("&nbsp;", " "), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"),
             ("&quot;", '"'), ("&#39;", "'"))


def body_content_lines(html: str) -> list[str]:
    """The §7 body's real content lines -- the Salam opener and the trailing
    mention-chip line are format, not content, and neither counts."""
    if not html:
        return []
    text = _LI_OPEN_RE.sub("", html)
    text = _LINE_BREAK_RE.sub("\n", text)
    text = _TAG_RE.sub("", text)
    for entity, char in _ENTITIES:
        text = re.sub(re.escape(entity), char, text, flags=re.I)
    lines = [ln.strip() for ln in text.split("\n")]
    return [
        ln for ln in lines
        if ln and not re.match(r"^salam,?$", ln, re.I) and not ln.startswith("@")
    ]


def body_word_count(html: str) -> int:
    return sum(len(ln.split()) for ln in body_content_lines(html))


# ---------------------------------------------------------------------------
# owner resolution  (drafting-rules.md "Assignment is automatic")
# ---------------------------------------------------------------------------
#
# Mirrors lib/monday.js's BOARD_ASSIGNEES/USER_NAMES/NAZ_USER_ID. monday.js
# stays the single enforcement point that actually writes Monday's People
# column at send time -- this copy exists so a card whose board can't resolve
# to an owner AT ALL fails loudly at draft time instead of being discovered
# after Naz fires it. Deliberately NOT used to write payload.columnValues:
# that field is still FORBIDDEN, monday.js recomputes it fresh on every create
# regardless, and a hand-authored one is what shipped eleven updates that
# notified nobody (2026-08-14).
#
# Keep in sync with lib/monday.js. If a board is added there, add it here.
NAZ_USER_ID = 70062990

BOARD_ASSIGNEES: dict[str, tuple[int, ...]] = {
    "18405754310": (102221064, 102221061),  # Ads: Khurram Jamil + Ads Team
    "18099807701": (69741994, 101662542),   # Web + SEO: Muhammad Hashir Faiz + Zayan Faiz
    "18418241405": (108080159, 108080161),  # CRM: Ahmed Memon + Ali Shaheer
    "18100257069": (69662034,),             # Video: Sohib Boundaoui (deliberate default)
}

USER_NAMES = {
    102221064: "Khurram Jamil",
    102221061: "Ads Team",
    69741994: "Muhammad Hashir Faiz",
    101662542: "Zayan Faiz",
    108080159: "Ahmed Memon",
    108080161: "Ali Shaheer",
    69662034: "Sohib Boundaoui",
    NAZ_USER_ID: "Nacer Amrouch",
}

_MENTION_ID_RE = re.compile(r'data-mention-id="(\d+)"')

# Creating modes put a real item on a real board, so they must resolve to a
# real owner. update_only creates nothing and carries no boardId by design --
# it posts onto an item that already has its own People column.
OWNER_REQUIRED_MODES = ("create_item", "create_subitem")


def resolve_assignees(board_id: str | None, needs_naz: bool = False) -> list[int]:
    """The board's default owners, Naz appended only on an explicit needsNaz.
    Raises PayloadError when the board resolves to nobody -- that is the
    'no owner resolved' case, and it is meant to be loud."""
    owners = BOARD_ASSIGNEES.get(str(board_id) if board_id is not None else "")
    if not owners:
        raise PayloadError(
            f"no owner resolved: boardId {board_id!r} has no default assignees "
            f"(known boards: {', '.join(sorted(BOARD_ASSIGNEES))})"
        )
    return [*owners, NAZ_USER_ID] if needs_naz else list(owners)


def mentioned_user_ids(html: str) -> set[int]:
    return {int(m) for m in _MENTION_ID_RE.findall(html or "")}


def _describe(ids) -> str:
    return ", ".join(f"{USER_NAMES.get(i, 'unknown')} ({i})" for i in sorted(ids)) or "nobody"


# ---------------------------------------------------------------------------
# board/group pair resolution  (drafting-rules.md's Client group IDs table)
# ---------------------------------------------------------------------------
#
# Mirrors lib/monday.js's BOARD_LABEL_IDS/CLIENT_GROUPS. CLIENT_GROUPS is the
# single authority for a client's groupId on a given board -- lib/monday.js
# writes Monday with it, and the dashboard's own board/group selector
# (site/addon.js's foPatchBoardGroup/foResolveBoardGroupIds) re-resolves BOTH
# ids through the exact same map every time either dropdown changes. Nothing
# re-resolved a payload the drafter wrote and Naz never touched by hand --
# that's how medstation-weston-lead-assignment shipped CRM's boardId
# (18418241405) with the ADS board's MedStation groupId (group_mm516qss,
# instead of CRM's group_mm512p9w) and failed at Monday with a raw
# "ResourceNotFoundException: Group not found" dump instead of anything
# readable. The map itself was never wrong -- this reads the wrong column out
# of a correct map, which is exactly the class of mistake a human typing a
# fresh payload from a transcript can make and a lookup can't.
#
# Keep both in sync with lib/monday.js. If a board or a client's group is
# added/changed there, add/change it here too.
BOARD_LABEL_IDS: dict[str, str] = {
    "Ads": "18405754310",
    "Web+SEO": "18099807701",
    "Dev+SEO": "18099807701",  # alias, same board -- older label
    "CRM": "18418241405",
    "Video": "18100257069",
}

# First-listed label wins on a shared id (Web+SEO before its Dev+SEO alias),
# same as lib/monday.js's boardLabelForId() -- Object.entries().find() there
# returns the first match too.
_BOARD_ID_TO_LABEL: dict[str, str] = {}
for _label, _id in BOARD_LABEL_IDS.items():
    _BOARD_ID_TO_LABEL.setdefault(_id, _label)
del _label, _id


def board_label_for_id(board_id: str | None) -> str | None:
    return _BOARD_ID_TO_LABEL.get(str(board_id) if board_id is not None else "")


# Client -> {board label: groupId}. Straight port of lib/monday.js's
# CLIENT_GROUPS -- see that file's own header comment for how each row was
# live-verified. A missing board key for a client is a real, confirmed
# absence (no group exists there yet), not an oversight -- expected_group_id
# below returns None for it rather than raising, same as a genuinely
# unmapped client.
CLIENT_GROUPS: dict[str, dict[str, str]] = {
    # Live-checked against all 4 boards on 2026-12-21. Keep in sync with lib/monday.js.
    "Maadi Law": {"Ads": "group_mm51vdbk", "Web+SEO": "group_mm51tkzh", "CRM": "group_mm5112vv", "Video": "group_mm5064vm"},
    "MedStation": {"CRM": "group_mma8r37w"},
    "Prestige Sleep": {"Ads": "group_mma2d6e6", "Web+SEO": "group_mma2qvsk", "CRM": "group_mma2mypx"},
    "STACO": {"Ads": "group_mma8gzcm", "Web+SEO": "group_mma825n9", "Video": "group_mma8yp53"},
    "Quality HVAC": {"Ads": "group_mm23tg6s", "Web+SEO": "group_mm231wbb", "CRM": "group_mm231wbb", "Video": "group_mm2660b4"},
    "Justice Consumer Law": {"Ads": "group_mkqxyga2", "Web+SEO": "group_mkqxyga2", "Video": "group_mkqxyga2"},
    "Liferun": {"Ads": "group_mkwj8zze", "Web+SEO": "group_mkwj9a1c", "CRM": "group_mkwj9a1c", "Video": "group_mkwj5qjb"},
    "Billy Doe Meats": {"Ads": "group_mm2dt8f", "Web+SEO": "group_mm2dqm7n", "Video": "group_mm2ddrwm"},
    "Steel Round Bars": {"Ads": "group_mm5gmpwf", "Web+SEO": "group_mkqxskcn", "CRM": "group_mkqxskcn", "Video": "group_mkqxskcn"},
    "Senior Insurance": {"Ads": "group_mm7qg7nm", "Web+SEO": "group_mm7q5nnx", "CRM": "group_mm7qby8z", "Video": "group_mm7hswp7"},
    "Al Manakeesh": {"Ads": "group_mm89h8pd", "Web+SEO": "group_mm89dyxr"},
    "Flow Company": {"Ads": "group_mkwjedjg", "Web+SEO": "group_mkwjem1v", "CRM": "group_mm5g4pdh", "Video": "group_mkwj30hd"},
    "Remedies": {"Video": "group_mkwj2zbm"},
}


def expected_group_id(client: str | None, board_id: str | None) -> str | None:
    """The one correct groupId for (client, boardId) per CLIENT_GROUPS --
    resolved from the map, never trusted from whatever a payload happens to
    carry. Returns None when the client or board isn't recognized, or the
    client genuinely has no group yet on that board (a documented gap, not an
    error) -- callers must treat None as "nothing to check against", not as
    a mismatch."""
    canon = canonical_client_name(client)
    label = board_label_for_id(board_id)
    if not canon or not label:
        return None
    return CLIENT_GROUPS.get(canon, {}).get(label)


class PayloadError(ValueError):
    """Raised with a message that lands verbatim in the card's note field."""


def validate_payload(payload: Any, *, group: str | None = None) -> dict:
    """Return the payload unchanged, or raise PayloadError describing the problem.

    The error text is written straight onto the card so Naz sees what failed
    without opening a log.

    `group` is the card's canonical client name -- passed in from build_card,
    which is the only place that has it, since `group` itself is a FORBIDDEN
    payload field. Only used for the board/group pair check below; every
    other check here is payload-only, same as before.
    """
    if not isinstance(payload, dict):
        raise PayloadError(
            f"payload is {type(payload).__name__}, expected an object"
        )

    mode = payload.get("mode")
    if mode not in REQUIRED_BY_MODE:
        raise PayloadError(
            f"unknown mode {mode!r} -- expected one of {', '.join(REQUIRED_BY_MODE)}"
        )

    missing = [f for f in REQUIRED_BY_MODE[mode] if not payload.get(f)]
    if missing:
        raise PayloadError(
            f"mode {mode} is missing required field(s): {', '.join(missing)}"
        )

    present_forbidden = [f for f in FORBIDDEN if f in payload]
    if present_forbidden:
        raise PayloadError(
            f"payload must not carry {', '.join(present_forbidden)} "
            "(columnValues is server-computed; board/group are display labels)"
        )

    # Monday ids are numeric but stored as strings everywhere in this codebase.
    # Accepting an int here would produce a card that looks fine and fails on send.
    for id_field in ("boardId", "groupId", "parentItemId", "existingItemId"):
        val = payload.get(id_field)
        if val is not None and not isinstance(val, str):
            raise PayloadError(
                f"{id_field} must be a string, got {type(val).__name__} ({val!r})"
            )

    body = payload.get("updateBody", "")
    if not isinstance(body, str) or "<" not in body:
        raise PayloadError("updateBody must be the full §7-format HTML string")
    if "Salam" not in body:
        raise PayloadError("updateBody does not open with the §7 Salam greeting")

    # Ceiling, §7. The floor lives in lib/monday.js and fires at send time;
    # this is the other end of the same gate and fires at draft time, because
    # a 700-word card is only discoverable after Naz has already read it.
    words = body_word_count(body)
    if words > MAX_BODY_WORDS:
        raise PayloadError(
            f"updateBody is {words} content words, over the {MAX_BODY_WORDS}-word §7 ceiling "
            f"(target for a single-deliverable card is under {SOFT_BODY_WORDS}). Cut the three "
            "padding patterns before anything else: context the item already carries, "
            "sentences explaining why a step matters, and a done clause that restates the "
            "deliverable verbatim."
        )

    # Owner resolution. A creating mode that can't name an owner is the
    # Billy Doe failure ("4 subitems, unassigned, no status") drafted rather
    # than sent -- fail here, loudly, instead of shipping an ownerless item.
    if mode in OWNER_REQUIRED_MODES:
        expected = resolve_assignees(payload["boardId"], bool(payload.get("needsNaz")))
        mentioned = mentioned_user_ids(body)
        if not mentioned:
            raise PayloadError(
                f"no owner resolved: {mode} on board {payload['boardId']} has no §7 "
                f"mention-chip line -- expected {_describe(expected)}"
            )
        if mentioned != set(expected):
            raise PayloadError(
                f"owner mismatch: {mode} on board {payload['boardId']} should tag "
                f"{_describe(expected)}, body tags {_describe(mentioned)} "
                f"(needsNaz={bool(payload.get('needsNaz'))})"
            )

    # A subitem's parent lives on one board -- board and parentItemId disagreeing
    # is the documented cause of create_subitem's misleading 403.
    if mode == "create_subitem" and payload.get("groupId"):
        raise PayloadError("create_subitem takes parentItemId, never groupId")

    # Board/group pair, CLIENT_GROUPS. This is the medstation-weston-lead-
    # assignment failure: CRM's boardId (18418241405) with the Ads board's
    # MedStation groupId (group_mm516qss instead of CRM's group_mm512p9w) --
    # a payload that looks internally fine (both ids real, both boardId and
    # groupId are strings) and still fails at Monday with a raw
    # "ResourceNotFoundException: Group not found" instead of anything a
    # human reading the queue could act on. CLIENT_GROUPS is the authority --
    # resolve from it rather than trusting whatever the model paired the
    # groupId with.
    #
    # `group` is None whenever a caller doesn't pass it (every existing call
    # site before this check was added, and this file's own self-check
    # fixtures) -- skip silently rather than raise, since there is nothing to
    # check a mismatch against. build_card always passes it.
    if mode == "create_item" and group:
        expected = expected_group_id(group, payload.get("boardId"))
        actual = payload.get("groupId")
        if expected is not None and actual != expected:
            board_label = board_label_for_id(payload.get("boardId")) or payload.get("boardId")
            raise PayloadError(
                f"groupId mismatch: {canonical_client_name(group)} on {board_label} is "
                f"{expected}, payload had {actual!r} -- CLIENT_GROUPS is the authority, "
                "not whatever got typed"
            )

    # create_subitem carries no groupId to cross-check directly (see the
    # rule two lines up), but a boardId this wrong for the client is the same
    # failure shape either way -- a subitem's real parent has to live in a
    # group on that board, and if the client has no recorded group there at
    # all, no such parent can exist. Only raised when the client IS known
    # (a genuinely unmapped client legitimately has no CLIENT_GROUPS entry at
    # all -- that's A5's routing/prospect problem, not this one).
    if mode == "create_subitem" and group:
        canon = canonical_client_name(group)
        if canon in CLIENT_GROUPS and expected_group_id(group, payload.get("boardId")) is None:
            board_label = board_label_for_id(payload.get("boardId")) or payload.get("boardId")
            raise PayloadError(
                f"no known {canon} group on {board_label} -- wrong boardId for this "
                "client's subitem, or CLIENT_GROUPS needs a real group id added there"
            )

    return payload


# ---------------------------------------------------------------------------
# completion evidence  (drafting-rules.md §19b, the close path)
# ---------------------------------------------------------------------------
#
# The drafter reads comms forward only. §19b merges later messages INTO a
# matching card, but merging only ever asked "what does this add?" -- never
# "does this still need doing?" So a message saying the work is finished got
# folded into the body and the card stayed `ready`. Live proof:
# maadilaw-agreement-prefill-resolved, whose own body says the issue "has
# since been resolved," sat ready at P4 for four days waiting for Naz to read
# it to find out it was dead.
#
# Closing a card is the drafter's own proposal being withdrawn -- it writes
# nothing to Monday. The HARD RULE is untouched. A9 then archives the card out
# on its normal weekly pass.
#
# Two guards, both deliberate:
#   1. An explicit completion STATEMENT in the evidence, quoted. Never
#      inference, never absence of follow-up, never a Monday status column --
#      the team under-updates Monday, so a Monday "Done" can be wrong and a
#      Monday "Start" can be finished work. Comms are the source of truth for
#      this decision and Monday stays out of it entirely.
#   2. Every close is logged with the card id and the quote that triggered it.
#      If this closes something wrong, that log is how it gets found.
COMPLETION_MIN_QUOTE_CHARS = 12


def validate_completion(completion: Any, *, body: str | None = None) -> dict:
    """Return a normalized completion record, or raise PayloadError.

    `body` is the evidence text the quote is supposed to come from. When it is
    given the quote must actually appear in it -- that is what makes this an
    explicit statement rather than a paraphrase of an inference.
    """
    if not isinstance(completion, dict):
        raise PayloadError(
            f"completion is {type(completion).__name__}, expected an object with "
            "quote/sourceLabel/statedAt"
        )

    missing = [f for f in ("quote", "sourceLabel", "statedAt") if not completion.get(f)]
    if missing:
        raise PayloadError(
            f"completion is missing {', '.join(missing)} -- a close needs the message "
            "that said so, its source, and its date"
        )

    quote = str(completion["quote"]).strip()
    if len(quote) < COMPLETION_MIN_QUOTE_CHARS:
        raise PayloadError(
            f"completion quote is {len(quote)} chars, too short to be an explicit "
            f"completion statement (need {COMPLETION_MIN_QUOTE_CHARS}+)"
        )
    if body is not None and quote not in body:
        raise PayloadError(
            "completion quote does not appear verbatim in the evidence -- only an "
            "explicit completion statement closes a card, never a paraphrase or an "
            "inference from silence"
        )

    return {
        "quote": quote,
        "sourceLabel": str(completion["sourceLabel"]).strip(),
        "statedAt": str(completion["statedAt"]).strip(),
        "closedAt": completion.get("closedAt") or datetime.now(timezone.utc).isoformat(),
    }


def completion_note_line(evidence: dict) -> str:
    """The audit sentence that goes on the card's note. Fixed shape so the run
    summary and the card say the same thing."""
    return (
        f"Auto-closed per §19b: {evidence['sourceLabel']} on {evidence['statedAt']} "
        f'stated this is complete -- "{evidence["quote"]}"'
    )


def completion_log_line(card: dict) -> str:
    """One run-summary line per auto-close. Card id first so it is greppable."""
    evidence = card.get("completionEvidence") or {}
    return (
        f"{card.get('id')} -> done | {evidence.get('statedAt', '?')} | "
        f"{evidence.get('sourceLabel', '?')} | \"{evidence.get('quote', '?')}\""
    )


# ---------------------------------------------------------------------------
# "still true as of" stamp
# ---------------------------------------------------------------------------
#
# createdAt answers "when was this drafted", which is not the question Naz has
# in front of him before firing a card. `verifiedAt` answers "when was this
# last checked against fresh evidence" -- so the dashboard age pill can read
# "unverified for N days" instead of "drafted N days ago". Stamped on every
# §19b pass that touches a card, INCLUDING a pass that finds no change: a card
# re-read against today's comms and found still true is genuinely fresher than
# one nobody has looked at since it was written.
#
# createdAt keeps its own meaning untouched -- merge_queue still stamps it once
# and never again, and the stuck-card checks (site/addon.js foIsStuck, SKILL.md
# JOB B) deliberately stay on it, because a card that can never be sent is
# stale by drafting age no matter how recently it was re-verified.


def touch_verified(card: dict, *, now: str | None = None) -> dict:
    """A §19b pass that found nothing to change still re-verified the card."""
    return {**card, "verifiedAt": now or datetime.now(timezone.utc).isoformat()}


def build_card(
    *,
    card_id: str,
    title: str,
    note: str,
    status: str,
    board: str | None,
    group: str | None,
    source: str,
    source_label: str,
    priority: int,
    payload: Any = None,
    null_reason: str | None = None,
    potential_client: str | None = None,
    completion: Any = None,
    evidence_text: str | None = None,
    verified_at: str | None = None,
) -> dict:
    """Assemble one queue card, validating the payload if there is one.

    A payload that fails validation does not sink the card -- it becomes a
    parse-error card with status 'confirm' so it surfaces prominently instead of
    vanishing. That was the point of the fail-loud rule and it stays.

    `completion` is §19b's close path: pass the quote/sourceLabel/statedAt of
    the message that said the work is finished and the card comes back `done`
    with that evidence recorded on it. `evidence_text` is the message text the
    quote must appear in verbatim. The payload is kept intact on a closed card
    so a wrong auto-close is recoverable -- Naz can reopen and fire it -- and
    so A9 archives the full record rather than a husk.
    """
    if status not in VALID_STATUSES:
        raise ValueError(f"invalid status {status!r}")

    completion_evidence: dict | None = None
    if completion is not None:
        try:
            completion_evidence = validate_completion(completion, body=evidence_text)
        except PayloadError as exc:
            # A close that can't prove itself is not a close. Fail into the
            # same loud confirm card a bad payload produces, rather than
            # quietly leaving the card ready and losing the signal.
            note = f"completion-evidence rejected: {exc}"
            status = "confirm"
            completion_evidence = None
        else:
            status = "done"
            note = f"{completion_note_line(completion_evidence)}\n\n{note}".strip()

    # §25: group is a real board group name or genuinely null. Never a placeholder.
    # Seven live cards carried the literal string "n/a" in 2026-07 and rendered as
    # a phantom client on Daily Ops.
    if group is not None and str(group).strip().lower() in ("n/a", "na", "none", "", "null"):
        group = None

    # Quality HVAC alias fix (2026-09): a board's own group title isn't always
    # the canonical roster name (CRM/Web+SEO show "Quality HVAC by FIbid",
    # Ads/Video show "Quality HVAC" for the SAME client) -- writing the raw
    # title verbatim split one client into two Daily Ops buckets (8 cards vs
    # 3). Resolve through config.json here, at write time, so a fresh card is
    # correct immediately instead of needing a read-time patch.
    if group is not None:
        group = canonical_client_name(group)

    if payload is not None:
        try:
            # group is already canonicalized above -- validate_payload's
            # board/group pair check needs exactly that, since CLIENT_GROUPS
            # is keyed by canonical name, not whatever raw title a board
            # audit happened to read (see the Quality HVAC fix just above).
            payload = validate_payload(payload, group=group)
            null_reason = None
        except PayloadError as exc:
            note = f"parse-error: {exc}"
            payload = None
            null_reason = "parse-error"
            status = "confirm"

    if payload is None and null_reason not in VALID_NULL_REASONS:
        raise ValueError(
            f"card {card_id} has no payload and no valid nullReason (got {null_reason!r})"
        )

    if payload is not None:
        # title must mirror what actually lands on Monday
        title = payload["itemName"]

    return {
        "id": card_id,
        "title": title,
        "note": note,
        "status": status,
        "board": board,
        "group": group,
        "potentialClient": potential_client,
        "source": source,
        "sourceLabel": source_label,
        "payload": payload,
        "nullReason": null_reason,
        "priority": int(priority),
        "verifiedAt": verified_at or datetime.now(timezone.utc).isoformat(),
        "completionEvidence": completion_evidence,
    }


# ---------------------------------------------------------------------------
# pending-queue audit  (drafting-rules.md §19b)
# ---------------------------------------------------------------------------
#
# A third port of the same text-similarity mechanism generate.py's
# _text_similarity and netlify/functions/lib/textSimilarity.js already carry
# (see the header comment in textSimilarity.js). Three copies is already the
# accepted shape for this specific piece of logic -- py-side generator,
# js-side fire-time re-audit, and now this py-side draft-time audit each run
# in a different process with no shared runtime, so a real import isn't an
# option. Keep the threshold and containment rule identical across all three
# if either ever changes.

SIMILARITY_DUP_THRESHOLD = 0.6


def _norm_similarity_text(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", (s or "").lower()).strip()


def _text_similarity(a: str, b: str) -> float:
    """0.0-1.0. Full containment (either direction) of a non-trivial-length
    string (8+ chars) counts as a perfect match; otherwise plain
    difflib.SequenceMatcher ratio(). See generate.py's _text_similarity for
    the full rationale -- this must stay behaviorally identical to it."""
    na, nb = _norm_similarity_text(a), _norm_similarity_text(b)
    if not na or not nb:
        return 0.0
    shorter, longer = (na, nb) if len(na) <= len(nb) else (nb, na)
    if len(shorter) >= 8 and shorter in longer:
        return 1.0
    return difflib.SequenceMatcher(None, na, nb).ratio()


def find_pending_queue_match(
    *,
    existing_item_id: str | None,
    parent_item_name: str | None,
    subject_text: str,
    group: str | None,
    compare_text: str,
    queue_items: list[dict],
) -> dict | None:
    """The §19b matcher. Checks a not-yet-drafted candidate against every
    NON_TERMINAL_STATUSES card already in the queue, strongest axis first.
    Returns {"card": <matching card>, "axis": 1|2|3, "score": float} for the
    single best match, or None.

    subject_text/compare_text are whatever text best represents the new
    candidate before a payload exists -- e.g. a short summary of what the
    transcript said, and the same text (or a draft title), respectively.
    axis 2 compares subject_text against each candidate's payload.updateBody
    (falling back to its title); axis 3 compares compare_text against title
    and updateBody.
    """
    candidates = [c for c in queue_items if c.get("status") in NON_TERMINAL_STATUSES]

    if existing_item_id:
        for card in candidates:
            if (card.get("payload") or {}).get("existingItemId") == existing_item_id:
                return {"card": card, "axis": 1, "score": 1.0}

    best: dict | None = None

    if parent_item_name:
        for card in candidates:
            payload = card.get("payload") or {}
            if payload.get("parentItemName") != parent_item_name:
                continue
            target = payload.get("updateBody") or card.get("title") or ""
            score = _text_similarity(subject_text, target)
            if score >= SIMILARITY_DUP_THRESHOLD and (not best or score > best["score"]):
                best = {"card": card, "axis": 2, "score": score}

    if best:
        return best

    if group:
        canon_group = canonical_client_name(group)
        for card in candidates:
            if canonical_client_name(card.get("group")) != canon_group:
                continue
            payload = card.get("payload") or {}
            for target in (card.get("title") or "", payload.get("updateBody") or ""):
                score = _text_similarity(compare_text, target)
                if score >= SIMILARITY_DUP_THRESHOLD and (not best or score > best["score"]):
                    best = {"card": card, "axis": 3, "score": score}

    return best


def merge_source_labels(existing_label: str, new_label: str) -> str:
    """Append, never replace -- the whole point of §19b's age badge fix is
    that the merged card's history stays visible, not overwritten."""
    existing_label = existing_label or ""
    if not new_label or new_label in existing_label:
        return existing_label
    if not existing_label:
        return new_label
    return f"{existing_label} + {new_label}"


def build_merged_card(
    *,
    existing: dict,
    note: str,
    status: str,
    new_source_label: str,
    payload: Any = None,
    null_reason: str | None = None,
    priority: int | None = None,
    completion: Any = None,
    evidence_text: str | None = None,
) -> dict:
    """§19b's merge action. Folds new material into `existing` instead of
    creating a second card: keeps `id` (so merge_queue's own createdAt-once
    rule keeps counting the age badge from the FIRST call, not this one),
    board/group/potentialClient, and appends onto sourceLabel rather than
    replacing it. `updatedAt` is stamped to now since this card is genuinely
    being touched again -- unlike build_card's fresh cards, which don't carry
    one yet.

    A merge asks the new evidence TWO questions, not one, and has three
    outcomes (§19b):
      - it adds detail          -> merge, status stays 'ready'
      - it says work is done    -> merge, pass `completion`, card comes back
                                   'done' with the quote recorded
      - it contradicts the card -> merge with status='confirm',
                                   null_reason='content-conflict'
    Only the first of those existed before 2026-09-09, which is why finished
    work kept getting folded into cards that stayed ready.

    Runs the same validate_payload()/parse-error path as build_card -- a bad
    merged payload still fails loud instead of shipping.
    """
    merged_label = merge_source_labels(existing.get("sourceLabel", ""), new_source_label)
    card = build_card(
        card_id=existing["id"],
        title=existing.get("title", ""),
        note=note,
        status=status,
        board=existing.get("board"),
        group=existing.get("group"),
        source=existing.get("source", "fireflies"),
        source_label=merged_label,
        priority=priority if priority is not None else existing.get("priority", 3),
        payload=payload,
        null_reason=null_reason,
        potential_client=existing.get("potentialClient"),
        completion=completion,
        evidence_text=evidence_text,
    )
    card["updatedAt"] = datetime.now(timezone.utc).isoformat()
    return card


# ---------------------------------------------------------------------------
# queue merge  (replaces SKILL.md A6f)
# ---------------------------------------------------------------------------

TERMINAL = ("done", "ignored", "sent")


def merge_queue(existing: list[dict], fresh: list[dict], *, now: str | None = None) -> list[dict]:
    """Merge this run's cards into the live queue.

    Rules, all of which exist because something was lost once:
      - a card already terminal remotely is never downgraded
      - an ignored card is kept whole (ignoreReason/ignoredAt are set by Naz on
        the dashboard; this side has no way to know them, so overwriting drops them)
      - createdAt is stamped once by whoever created the card and never touched again
      - a card awaiting finalize keeps its clarification fields
      - nothing is ever deleted here; deletion happens only in the weekly archive
    """
    now = now or datetime.now(timezone.utc).isoformat()
    by_id = {c["id"]: c for c in existing}
    out: dict[str, dict] = dict(by_id)

    for card in fresh:
        cid = card["id"]
        prior = by_id.get(cid)

        if prior is None:
            out[cid] = {**card, "createdAt": now}
            continue

        if prior.get("status") in TERMINAL:
            continue  # never downgrade, never reconstruct

        if prior.get("awaitingFinalize") is True:
            continue  # Naz's clarification is still pending; leave it alone

        out[cid] = {
            **card,
            "createdAt": prior.get("createdAt", now),
        }

    return list(out.values())


# ---------------------------------------------------------------------------
# weekly archive  (replaces SKILL.md A7)
# ---------------------------------------------------------------------------

def split_for_archive(items: list[dict]) -> tuple[list[dict], list[dict]]:
    """Return (archive_now, keep). Items move verbatim -- never re-authored."""
    archive_now = [i for i in items if i.get("status") in TERMINAL]
    keep = [i for i in items if i.get("status") not in TERMINAL]
    return archive_now, keep


def iso_week(dt: datetime | None = None) -> str:
    dt = dt or datetime.now(timezone.utc)
    year, week, _ = dt.isocalendar()
    return f"{year}-W{week:02d}"


def dedupe_by_id(items: list[dict]) -> list[dict]:
    """Keep the last occurrence of each id."""
    out: dict[str, dict] = {}
    for i in items:
        out[i["id"]] = i
    return list(out.values())


# ---------------------------------------------------------------------------
# self-check
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # The four shapes that actually failed on 2026-08-18, as regression cases.
    cases = [
        ("plain prose, no object", "not a dict at all"),
        ("key:value not JSON", {"mode": "create_item", "boardId": "18405754310"}),
        ("display labels leaked", {
            "mode": "create_item", "boardId": "18405754310", "groupId": "g",
            "itemName": "X", "updateBody": "<p>Salam,</p>", "board": "CRM",
        }),
        ("int id", {
            "mode": "update_only", "existingItemId": 12471734017,
            "itemName": "X", "updateBody": "<p>Salam,</p>",
        }),
        ("hand-authored columnValues", {
            "mode": "create_item", "boardId": "1", "groupId": "g", "itemName": "X",
            "updateBody": "<p>Salam,</p>", "columnValues": {"person": "..."},
        }),
    ]
    for label, bad in cases:
        try:
            validate_payload(bad)
            print(f"FAIL  {label}: accepted a payload it should have rejected")
        except PayloadError as e:
            print(f"ok    {label}: {e}")

    ADS_CHIPS = (
        '<p><a class="mention" data-mention-id="102221064" data-mention-type="User">'
        "@Khurram Jamil</a> "
        '<a class="mention" data-mention-id="102221061" data-mention-type="User">'
        "@Ads Team</a></p>"
    )

    good = {
        "mode": "create_item",
        "boardId": "18405754310",
        "groupId": "group_abc123",
        "itemName": "Campaign Setup",
        "updateBody": "<p>Salam,</p><p>Adding injury-type questions.</p>" + ADS_CHIPS,
        "blocked": False,
        "needsNaz": False,
    }
    validate_payload(good)
    print("ok    valid create_item accepted")

    # --- length ceiling (§7) -------------------------------------------------
    bloated = {**good, "updateBody": "<p>Salam,</p><ul><li>"
               + " ".join(["padding"] * (MAX_BODY_WORDS + 1))
               + "</li></ul>" + ADS_CHIPS}
    try:
        validate_payload(bloated)
        print("FAIL  length ceiling: accepted a body over the cap")
    except PayloadError as e:
        print(f"ok    length ceiling: {e}")
    assert body_word_count(good["updateBody"]) == 3, body_word_count(good["updateBody"])
    print("ok    body_word_count ignores the Salam opener and the mention-chip line")

    # --- owner resolution ----------------------------------------------------
    try:
        validate_payload({**good, "updateBody": "<p>Salam,</p><p>No chips here.</p>"})
        print("FAIL  owner resolution: accepted a create_item that tags nobody")
    except PayloadError as e:
        assert "no owner resolved" in str(e)
        print(f"ok    owner resolution: {e}")

    try:
        validate_payload({**good, "boardId": "99999999999"})
        print("FAIL  owner resolution: accepted an unknown board")
    except PayloadError as e:
        assert "no owner resolved" in str(e)
        print(f"ok    unknown board: {e}")

    try:
        validate_payload({**good, "needsNaz": True})
        print("FAIL  owner resolution: accepted needsNaz without Naz on the chip line")
    except PayloadError as e:
        assert "owner mismatch" in str(e)
        print(f"ok    needsNaz mismatch: {e}")

    # update_only creates nothing and carries no boardId -- it must stay exempt.
    validate_payload({
        "mode": "update_only",
        "existingItemId": "12471734017",
        "itemName": "Prefill Gaps",
        "updateBody": "<p>Salam,</p><p>One more field reassigned.</p>",
    })
    print("ok    update_only stays exempt from the owner check")

    # --- board/group pair (CLIENT_GROUPS) -- the live medstation-weston-
    # lead-assignment failure: CRM's boardId with the Ads board's MedStation
    # groupId, both individually-valid-looking strings, a mismatched pair.
    CRM_CHIPS = (
        '<p><a class="mention" data-mention-id="108080159" data-mention-type="User">'
        "@Ahmed Memon</a> "
        '<a class="mention" data-mention-id="108080161" data-mention-type="User">'
        "@Ali Shaheer</a></p>"
    )
    VIDEO_CHIPS = (
        '<p><a class="mention" data-mention-id="69662034" data-mention-type="User">'
        "@Sohib Boundaoui</a></p>"
    )

    medstation_crm = {
        "mode": "create_item",
        "boardId": "18418241405",       # CRM
        "groupId": "group_mm512p9w",    # CRM's real MedStation group
        "itemName": "Weston Lead Assignment",
        "updateBody": "<p>Salam,</p><p>Configure lead assignment for Weston.</p>" + CRM_CHIPS,
    }
    validate_payload(medstation_crm, group="MedStation")
    print("ok    correct MedStation/CRM board+group pair accepted")

    mismatched = {**medstation_crm, "groupId": "group_mm516qss"}  # Ads' MedStation group, wrong board
    try:
        validate_payload(mismatched, group="MedStation")
        print("FAIL  board/group pair: accepted CRM boardId with the Ads board's MedStation groupId")
    except PayloadError as e:
        assert "groupId mismatch" in str(e) and "group_mm512p9w" in str(e) and "group_mm516qss" in str(e)
        print(f"ok    board/group mismatch caught: {e}")

    # No caller before this feature existed ever passed `group` -- must stay
    # a silent skip, not a new failure mode for every payload written before
    # this check existed.
    validate_payload(mismatched)
    print("ok    board/group pair check is skipped when no group is passed")

    validate_payload(mismatched, group="Some Brand New Client")
    print("ok    an unmapped client's board/group pair has nothing to check against, not an error")

    # create_subitem has no groupId field to cross-check directly (the rule
    # just above forbids it outright) -- but a boardId with no recorded group
    # AT ALL for a known client is the same failure shape, just caught on the
    # board instead of the group.
    remedies_subitem_ok = {
        "mode": "create_subitem",
        "boardId": "18100257069",  # Video -- Remedies' only real group is here
        "parentItemId": "99999999999",
        "itemName": "Some Subitem",
        "updateBody": "<p>Salam,</p><p>Real detail about the subitem.</p>" + VIDEO_CHIPS,
    }
    validate_payload(remedies_subitem_ok, group="Remedies")
    print("ok    create_subitem accepted when the client has a real group on this board")

    remedies_wrong_board = {
        **remedies_subitem_ok,
        "boardId": "18405754310",  # Ads -- Remedies has no group there at all
        "updateBody": "<p>Salam,</p><p>Real detail about the subitem.</p>" + ADS_CHIPS,
    }
    try:
        validate_payload(remedies_wrong_board, group="Remedies")
        print("FAIL  create_subitem: accepted a boardId with no recorded group for a known client")
    except PayloadError as e:
        assert "no known Remedies group" in str(e)
        print(f"ok    create_subitem board sanity check caught: {e}")

    card = build_card(
        card_id="maadilaw-campaign-setup",
        title="ignored, overwritten by itemName",
        note="...",
        status="ready",
        board="Ads",
        group="n/a",              # placeholder -> must become None
        source="fireflies",
        source_label="Meeting with Maadi Law, 8/10",
        priority=2,
        payload=good,
    )
    assert card["group"] is None, "placeholder group survived"
    assert card["title"] == "Campaign Setup"
    print("ok    build_card normalizes placeholder group and syncs title")

    # §19b -- the medstation-reactivation live example: two cards, same
    # existingItemId, drafted eight days apart.
    queue = [
        {
            "id": "medstation-reactivation-whatsapp-gate",
            "status": "ready",
            "title": "Reactivation gate",
            "group": "MedStation",
            "sourceLabel": "Meeting: GHL Go Live Checkin, 8/24",
            "createdAt": "2026-08-24T12:00:00Z",
            "payload": {
                "mode": "update_only",
                "existingItemId": "12484780177",
                "itemName": "Reactivation gate",
                "updateBody": "<p>Salam,</p><ul><li>WhatsApp gate for reactivation.</li></ul>",
            },
        }
    ]
    match = find_pending_queue_match(
        existing_item_id="12484780177",
        parent_item_name=None,
        subject_text="reactivation cohort window",
        group="MedStation",
        compare_text="Reactivation cohort window",
        queue_items=queue,
    )
    assert match and match["axis"] == 1, "axis-1 existingItemId match not found"

    merged = build_merged_card(
        existing=match["card"],
        note="merged per §19b",
        status="ready",
        new_source_label="Meeting: Flow ops review, 8/26",
        payload={
            "mode": "update_only",
            "existingItemId": "12484780177",
            "itemName": "Reactivation gate",
            "updateBody": "<p>Salam,</p><ul><li>Combined WhatsApp gate and cohort window.</li></ul>",
        },
    )
    assert merged["id"] == "medstation-reactivation-whatsapp-gate", "merge must keep the original id"
    assert merged["sourceLabel"] == (
        "Meeting: GHL Go Live Checkin, 8/24 + Meeting: Flow ops review, 8/26"
    ), "sourceLabel must append, not replace"
    assert merged.get("updatedAt"), "merged card must carry a fresh updatedAt"
    print("ok    build_merged_card keeps id, appends sourceLabel, stamps updatedAt")

    conflict = build_merged_card(
        existing=match["card"],
        note="8/25: trigger is last-visit >45 days. 8/26: cohort described as "
             "3+ months inactive. These select different patient populations "
             "-- needs a decision on which trigger to use.",
        status="confirm",
        new_source_label="Meeting: Flow ops review, 8/26",
        payload=None,
        null_reason="content-conflict",
    )
    assert conflict["status"] == "confirm" and conflict["nullReason"] == "content-conflict"
    assert conflict["payload"] is None
    print("ok    build_merged_card supports the content-conflict case")

    assert merge_source_labels("Meeting A, 8/24", "Meeting A, 8/24") == "Meeting A, 8/24"
    print("ok    merge_source_labels is idempotent on a repeated label")

    # §19b close path -- the live proof card. maadilaw-agreement-prefill-resolved
    # sat `ready` at P4 with a body that says the issue "has since been resolved."
    EVIDENCE = (
        "Sohib, 9/4: removed Flow Company from that field and reassigned it to "
        "the firm. This is now fully resolved and the backfill is done."
    )
    closed = build_merged_card(
        existing=match["card"],
        note="Prefill gap closed; nothing left on this item.",
        status="ready",  # what the old merge would have kept it at
        new_source_label="WhatsApp: Maadi Law, 9/4",
        payload=match["card"]["payload"],
        completion={
            "quote": "This is now fully resolved and the backfill is done.",
            "sourceLabel": "WhatsApp: Maadi Law, 9/4",
            "statedAt": "2026-09-04",
        },
        evidence_text=EVIDENCE,
    )
    assert closed["status"] == "done", "explicit completion evidence must close the card"
    assert closed["payload"] is not None, "a closed card keeps its payload so a wrong close is recoverable"
    assert closed["completionEvidence"]["statedAt"] == "2026-09-04"
    assert "Auto-closed per §19b" in closed["note"]
    assert closed["id"] == match["card"]["id"], "closing must not fork a new card"
    print("ok    build_merged_card closes on explicit completion evidence")
    print(f"      log line: {completion_log_line(closed)}")

    # Guard: inference is not evidence. A quote that isn't in the message can't
    # close anything -- it lands as a loud confirm card instead.
    inferred = build_merged_card(
        existing=match["card"],
        note="Looks finished, nobody followed up.",
        status="ready",
        new_source_label="WhatsApp: Maadi Law, 9/4",
        payload=match["card"]["payload"],
        completion={
            "quote": "the team seems to have wrapped this up",
            "sourceLabel": "WhatsApp: Maadi Law, 9/4",
            "statedAt": "2026-09-04",
        },
        evidence_text=EVIDENCE,
    )
    assert inferred["status"] == "confirm", "an unquotable close must not become done"
    assert inferred["completionEvidence"] is None
    assert "completion-evidence rejected" in inferred["note"]
    print("ok    a close that can't quote the evidence fails into confirm, not done")

    # "still true as of" stamp
    fresh_card = build_card(
        card_id="x-y", title="X", note="...", status="ready", board="Ads",
        group=None, source="fireflies", source_label="Meeting, 9/9", priority=3,
        payload=good,
    )
    assert fresh_card["verifiedAt"], "every card carries a verifiedAt from birth"
    stale = {**fresh_card, "verifiedAt": "2026-08-01T00:00:00+00:00"}
    assert touch_verified(stale)["verifiedAt"] > stale["verifiedAt"], (
        "a §19b pass that finds no change still re-verifies the card"
    )
    assert touch_verified(stale)["createdAt" if "createdAt" in stale else "id"] == stale[
        "createdAt" if "createdAt" in stale else "id"
    ], "re-verifying must not disturb anything else on the card"
    print("ok    verifiedAt is stamped at birth and bumped by a no-change §19b pass")

    # Quality HVAC alias fix -- the live split was CRM/Web+SEO's raw group
    # title ("Quality HVAC by FIbid") vs Ads/Video's ("Quality HVAC").
    assert canonical_client_name("Quality HVAC by FIbid") == "Quality HVAC"
    assert canonical_client_name("Quality HVAC") == "Quality HVAC"
    hvac_card = build_card(
        card_id="qualityhvac-something",
        title="X", note="...", status="ready", board="CRM",
        group="Quality HVAC by FIbid", source="fireflies",
        source_label="Meeting, 9/1", priority=3,
        null_reason="multi-item",
    )
    assert hvac_card["group"] == "Quality HVAC", "build_card must write the canonical name, not the raw title"
    print("ok    build_card + canonical_client_name resolve Quality HVAC by FIbid -> Quality HVAC")

    hvac_queue = [{
        "id": "qualityhvac-ads-card", "status": "ready", "title": "Meta tuneup campaign",
        "group": "Quality HVAC",
        "payload": {"mode": "create_item", "boardId": "1", "groupId": "g", "itemName": "Meta tuneup campaign",
                    "updateBody": "<p>Salam,</p><ul><li>Tune-up membership trigger campaign in Meta.</li></ul>"},
    }]
    hvac_match = find_pending_queue_match(
        existing_item_id=None, parent_item_name=None,
        subject_text="Tune-up membership trigger campaign", group="Quality HVAC by FIbid",
        compare_text="Meta tuneup campaign", queue_items=hvac_queue,
    )
    assert hvac_match and hvac_match["axis"] == 3, "axis-3 must match across the FIbid/non-FIbid spelling split"
    print("ok    find_pending_queue_match axis 3 matches across the Quality HVAC / FIbid spelling split")
