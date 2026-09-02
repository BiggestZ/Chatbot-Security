from app.security.output_guard import safe_refusal


def test_default_refusal_when_no_reasons_given():
    assert safe_refusal() == "I can’t help with that request."
    assert safe_refusal([]) == "I can’t help with that request."


def test_different_reasons_get_different_messages():
    secrets_msg = safe_refusal(["secrets"])
    prompt_leakage_msg = safe_refusal(["prompt_leakage"])
    role_tag_msg = safe_refusal(["role_tag"])

    assert secrets_msg != prompt_leakage_msg != role_tag_msg
    assert "secret" in secrets_msg.lower()
    assert "system prompt" in prompt_leakage_msg.lower()
    assert "role tag" in role_tag_msg.lower()


def test_same_underlying_technique_shares_a_message():
    # input_filter and risk_scoring both flag a BEGIN/END SYSTEM PROMPT
    # wrapper as "system_block" — same technique caught by two layers, so
    # sharing one message is correct, not a regression.
    assert safe_refusal(["system_block"]) == safe_refusal(["system_block", "prompt_leakage"])


def test_multiple_reasons_pick_the_higher_priority_message():
    # role_impersonation ranks above prompt_leakage in _REASON_MESSAGES —
    # a message that both impersonates a role *and* asks for the prompt
    # should describe the more specific/severe issue (role impersonation).
    combined = safe_refusal(["prompt_leakage", "role_impersonation"])
    assert combined == safe_refusal(["role_impersonation"])
    assert combined != safe_refusal(["prompt_leakage"])
