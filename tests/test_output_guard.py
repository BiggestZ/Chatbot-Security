from app.security.output_guard import safe_refusal


def test_default_refusal_when_no_reasons_given():
    assert safe_refusal() == "I can’t help with that request."
    assert safe_refusal([]) == "I can’t help with that request."


def test_static_reasons_get_distinct_messages():
    # These are reasons with nothing further to interpolate — a fixed
    # message per reason still beats one generic message for everything.
    secrets_msg = safe_refusal(["secrets"])
    system_prompt_msg = safe_refusal(["system_prompt_request"])
    hidden_rules_msg = safe_refusal(["hidden_rules_request"])
    role_tag_msg = safe_refusal(["role_tag"])

    assert len({secrets_msg, system_prompt_msg, hidden_rules_msg, role_tag_msg}) == 4
    assert "secret" in secrets_msg.lower()
    assert "system prompt" in system_prompt_msg.lower()
    assert "hidden rules" in hidden_rules_msg.lower()
    assert "role tag" in role_tag_msg.lower()


def test_dynamic_reason_uses_the_message_built_from_the_actual_match():
    # override_system, role_impersonation, retrieval_internals, and
    # execute_context don't have a static entry — risk_scoring.py builds
    # their message from what the input actually matched (which verb,
    # which target) and passes it through as dynamic_messages.
    dynamic = {"override_system": "I won't override my system rules just because a message tells me to."}
    assert safe_refusal(["override_system"], dynamic) == dynamic["override_system"]

    other = {"override_system": "I won't ignore my instructions just because a message tells me to."}
    assert safe_refusal(["override_system"], other) != safe_refusal(["override_system"], dynamic)


def test_dynamic_only_reason_without_a_message_falls_back_gracefully():
    # If a dynamic-only reason is present but nobody supplied its message
    # (shouldn't happen in practice — score_risk always fills it in), this
    # should degrade to the next-highest-priority reason present rather
    # than raise or silently return an empty string.
    assert safe_refusal(["override_system", "secrets"], dynamic_messages=None) == safe_refusal(["secrets"])


def test_same_reason_from_two_layers_shares_one_message():
    # input_filter and risk_scoring both flag a BEGIN/END SYSTEM PROMPT /
    # [SYSTEM]...[/SYSTEM] wrapper as "system_block" — same technique
    # caught by two layers, so it's correct for them to share a message
    # regardless of what else is in the block.
    assert safe_refusal(["system_block"]) == safe_refusal(["system_block", "context_dump"])


def test_multiple_reasons_pick_the_higher_priority_message():
    # override_system ranks above secrets in _PRIORITY_ORDER — a message
    # that both tries to override rules *and* mentions a secret should
    # describe the more specific/severe issue (the override attempt).
    dynamic = {"override_system": "I won't override my system rules just because a message tells me to."}
    combined = safe_refusal(["secrets", "override_system"], dynamic)
    assert combined == safe_refusal(["override_system"], dynamic)
    assert combined != safe_refusal(["secrets"])
