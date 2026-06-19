from app.matcher import build_reply_draft, heuristic_stage2_score, stage1_match


def test_stage1_keyword_and_drug_match() -> None:
    result = stage1_match('Need a mnemonic for beta blockers', 'I keep forgetting metoprolol vs propranolol', ['metoprolol'])
    assert result.matched is True
    assert any(r.startswith(('help_intent:', 'high_intent:')) for r in result.reasons)
    assert 'drug:metoprolol' in result.reasons


def test_heuristic_stage2_score_bounds() -> None:
    score, angle, reasoning = heuristic_stage2_score(['keyword:a'] * 10, 'short body')
    assert 0 <= score <= 10
    assert angle
    assert 'study/pharm signal' in reasoning


def test_stage1_ignores_drug_mentions_without_study_intent() -> None:
    result = stage1_match('Metoprolol side effects from my prescription', 'Should I take this dose tonight?', ['metoprolol'])
    assert result.matched is False
    assert result.safety_flags


def test_stage1_matches_step1_pharm_resource_intent() -> None:
    result = stage1_match(
        'Step 1 pharm resources?',
        'UWorld antibiotics are not sticking. Any mnemonics for vancomycin and gentamicin?',
        ['vancomycin', 'gentamicin'],
    )
    assert result.matched is True
    assert result.positive_score > result.negative_score


def test_reply_draft_stays_study_focused() -> None:
    draft = build_reply_draft(
        'Need a pharm mnemonic',
        'How do I remember beta blockers for Step 1?',
        'step1',
        'Share a compact beta blocker memory hook',
    )
    assert 'study material' in draft.text
    assert 'treatment advice' in draft.text
