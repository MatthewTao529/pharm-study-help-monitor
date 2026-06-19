import json
import re
from pathlib import Path
from dataclasses import dataclass


PHARM_PATTERNS = [
    r'\bpharm(?:acology)?\b',
    r'\bdrug(?:s)?\b',
    r'\bmedication(?:s)?\b',
    r'\bantibiotic(?:s)?\b',
    r'\bantiarrhythmic(?:s)?\b',
    r'\bantihypertensive(?:s)?\b',
    r'\banticoagulant(?:s)?\b',
    r'\bautonomic(?:s)?\b',
    r'\bpsych med(?:s)?\b',
    r'\bmechanism of action\b',
    r'\bmoa\b',
    r'\bside effect(?:s)?\b',
]

STUDY_PATTERNS = [
    r'\bstep\s*1\b',
    r'\busmle\b',
    r'\bnbme\b',
    r'\buworld\b',
    r'\bfirst aid\b',
    r'\bsketchy\b',
    r'\bpixorize\b',
    r'\bboards?\s*(?:and|&)\s*beyond\b',
    r'\banki\b',
    r'\bmed school\b',
    r'\bmedical school\b',
    r'\bboard(?:s)?\b',
    r'\bexam\b',
    r'\bblock\b',
]

HELP_INTENT_PATTERNS = [
    r'\bmnemonic(?:s)?\b',
    r'\bmemory hook(?:s)?\b',
    r'\bhigh[- ]?yield\b',
    r'\bresource(?:s)?\b',
    r'\bstudy(?:ing)?\b',
    r'\bmemor(?:ize|ise|izing|ising|ization|isation)\b',
    r'\bremember\b',
    r'\bkeep forgetting\b',
    r"\bcan'?t remember\b",
    r'\bconfused between\b',
    r"\bcan'?t keep (?:them )?straight\b",
    r"\bwhat'?s the difference between\b",
    r'\bhow do i (?:remember|memorize|study|learn)\b',
    r'\bhow to (?:remember|memorize|study|learn)\b',
    r'\bbest way to (?:remember|memorize|study|learn)\b',
    r'\bany (?:good )?(?:tips|resources|mnemonics|recommendations)\b',
    r'\bpharm is killing me\b',
    r'\bpharm mnemonic\b',
    r'\banki pharm\b',
]

HIGH_INTENT_PHRASES = [
    r'\bmnemonic for\b',
    r'\bpharm(?:acology)? mnemonic\b',
    r'\bstudy pharm\b',
    r'\bhigh[- ]?yield (?:pharm|drug|drugs|pharmacology)\b',
    r'\bstep\s*1 (?:pharm|pharmacology|drug|drugs)\b',
    r'\b(?:pharm|pharmacology|drug|drugs).{0,80}\b(?:step\s*1|usmle|nbme|uworld|first aid|anki)\b',
    r'\b(?:step\s*1|usmle|nbme|uworld|first aid|anki).{0,80}\b(?:pharm|pharmacology|drug|drugs)\b',
]

SUBJECT_TAGS = [r'\[pharm\]', r'\[pharmacology\]', r'\[step 1\]']

NEGATIVE_INTENT_PATTERNS = [
    r'\bdoctor\b',
    r'\bphysician\b',
    r'\bprescribed\b',
    r'\bprescription\b',
    r'\bdose\b',
    r'\bdosage\b',
    r'\binteraction(?:s)?\b',
    r'\bwithdrawal\b',
    r'\boverdose\b',
    r'\btoxicity\b',
    r'\ballergic\b',
    r'\bpregnant\b',
    r'\bbreastfeeding\b',
    r'\bside effects? from\b',
    r'\bcan i take\b',
    r'\bshould i take\b',
    r'\bis it safe to take\b',
    r'\bwhat should i do\b',
    r'\bemergency\b',
    r'\ber\b',
    r'\burgent care\b',
    r'\bsuicid(?:al|e)\b',
    r'\bself[- ]?harm\b',
]

LOW_VALUE_PATTERNS = [
    r'\bpromo code\b',
    r'\bdiscount\b',
    r'\bgiveaway\b',
    r'\bsale\b',
    r'\bfree trial\b',
    r'\baffiliate\b',
]


@dataclass
class Stage1Result:
    matched: bool
    reasons: list[str]
    positive_score: float = 0.0
    negative_score: float = 0.0
    safety_flags: list[str] | None = None


@dataclass
class ReplyDraft:
    text: str
    safety_flags: list[str]


def _matching_patterns(patterns: list[str], haystack: str) -> list[str]:
    return [pattern for pattern in patterns if re.search(pattern, haystack)]


def load_drug_list(path: Path | None = None) -> list[str]:
    target = path or Path(__file__).parent / 'data' / 'drugs_seed.txt'
    if not target.exists():
        return []
    return [line.strip().lower() for line in target.read_text().splitlines() if line.strip()]


def load_subreddit_rules(path: Path | None = None) -> dict[str, str]:
    target = path or Path(__file__).parent / 'data' / 'subreddit_rules.json'
    if not target.exists():
        return {}
    return json.loads(target.read_text())


def stage1_match(title: str, body: str, drugs: list[str]) -> Stage1Result:
    haystack = f'{title}\n{body}'.lower()
    reasons: list[str] = []
    safety_flags: list[str] = []

    category_matches = {
        'high_intent': _matching_patterns(HIGH_INTENT_PHRASES, haystack),
        'pharm': _matching_patterns(PHARM_PATTERNS, haystack),
        'study': _matching_patterns(STUDY_PATTERNS, haystack),
        'help_intent': _matching_patterns(HELP_INTENT_PATTERNS + SUBJECT_TAGS, haystack),
    }
    negative_matches = _matching_patterns(NEGATIVE_INTENT_PATTERNS, haystack)
    low_value_matches = _matching_patterns(LOW_VALUE_PATTERNS, haystack)

    for category, matches in category_matches.items():
        reasons.extend(f'{category}:{pattern}' for pattern in matches)
    reasons.extend(f'negative:{pattern}' for pattern in negative_matches)
    reasons.extend(f'low_value:{pattern}' for pattern in low_value_matches)

    drug_hits: list[str] = []
    for drug in drugs:
        if re.search(rf'\b{re.escape(drug)}\b', haystack):
            drug_hits.append(drug)
    reasons.extend(f'drug:{drug}' for drug in drug_hits[:8])

    positive_score = (
        len(category_matches['high_intent']) * 3.0
        + len(category_matches['pharm']) * 1.2
        + len(category_matches['study']) * 1.4
        + len(category_matches['help_intent']) * 1.6
        + min(len(drug_hits), 4) * 1.0
    )
    negative_score = len(negative_matches) * 2.25 + len(low_value_matches) * 1.0

    has_study_context = bool(category_matches['study'] or category_matches['help_intent'] or category_matches['high_intent'])
    has_pharm_context = bool(category_matches['pharm'] or drug_hits or category_matches['high_intent'])
    matched = has_study_context and has_pharm_context and positive_score >= 3.0

    if negative_matches:
        safety_flags.append('possible personal medical advice; only reply if the thread can be answered as general studying')
    if low_value_matches:
        safety_flags.append('commercial/discount language detected; likely low-quality help target')
    if drug_hits and not has_study_context:
        safety_flags.append('drug mention without study intent')

    return Stage1Result(
        matched=matched,
        reasons=reasons,
        positive_score=positive_score,
        negative_score=negative_score,
        safety_flags=safety_flags,
    )


def heuristic_stage2_score(stage1_reasons: list[str], body: str) -> tuple[float, str, str]:
    positive_reasons = [reason for reason in stage1_reasons if not reason.startswith(('negative:', 'low_value:'))]
    negative_reasons = [reason for reason in stage1_reasons if reason.startswith(('negative:', 'low_value:'))]
    high_intent_count = sum(reason.startswith('high_intent:') for reason in positive_reasons)
    drug_count = sum(reason.startswith('drug:') for reason in positive_reasons)
    score = 4.0 + min(len(positive_reasons), 8) * 0.65 + high_intent_count * 1.1 + min(drug_count, 3) * 0.4
    if 160 <= len(body) <= 1200:
        score += 0.5
    score -= len(negative_reasons) * 1.2
    score = max(0.0, min(score, 10.0))
    if score >= 8:
        angle = 'Answer the exact study pain first, then include one compact pharmacology memory hook or Step 1 framing.'
    elif score >= 6:
        angle = 'Offer a short study tip and only reply if the thread is clearly asking for study help.'
    else:
        angle = 'Do not reply yet; save only for context or manual review.'
    reasoning = (
        f'Matched {len(positive_reasons)} study/pharm signal(s), '
        f'{len(negative_reasons)} caution signal(s), {high_intent_count} strong match(es).'
    )
    return score, angle, reasoning


def build_reply_draft(
    title: str,
    body: str,
    subreddit: str,
    suggested_angle: str = '',
    safety_flags: list[str] | None = None,
) -> ReplyDraft:
    text = f'{title}\n{body}'.lower()
    flags = list(safety_flags or [])
    if any(re.search(pattern, text) for pattern in NEGATIVE_INTENT_PATTERNS):
        flags.append('review carefully: possible personal medical advice')

    if flags:
        prefix = (
            'I would avoid turning this into personal medical advice, but for Step 1-style studying: '
        )
    elif re.search(r'\bmnemonic|remember|memor', text):
        prefix = 'One way I would keep this straight for Step 1: '
    elif re.search(r'\bresource|anki|sketchy|pixorize|first aid|uworld\b', text):
        prefix = 'For a pharm resource stack, I would make the reply very specific to what you are missing: '
    else:
        prefix = 'For the pharm studying angle here: '

    angle = suggested_angle.strip().rstrip('.')
    middle = angle if angle else 'give one quick memory hook, then connect it back to the exact drug class or question they asked'

    draft = (
        f'{prefix}{middle}. '
        'I would keep the reply specific to their confusion, avoid treatment advice, and frame any mechanisms, adverse effects, or drug-class comparisons as study material.'
    )

    if subreddit.lower() in {'premed', 'medschool'}:
        draft += ' I would keep it especially concise here and skip the thread if it is not clearly about studying.'

    return ReplyDraft(text=draft, safety_flags=flags)
