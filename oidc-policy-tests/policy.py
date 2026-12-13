"""Evaluate the scalar string conditions used by the local policy fixtures."""

import re


def condition_matches(conditions: dict, claims: dict) -> bool:
    """AND operators and keys. OR the policy values for each key."""
    if not conditions:
        return False

    for operator, entries in conditions.items():
        if (
            operator not in {"StringEquals", "StringLike"}
            or not isinstance(entries, dict)
            or not entries
        ):
            return False
        for key, expected in entries.items():
            value = claims.get(key)
            alternatives = expected if isinstance(expected, list) else [expected]
            if not isinstance(value, str) or not alternatives or not all(
                isinstance(pattern, str) for pattern in alternatives
            ):
                return False
            if operator == "StringEquals":
                matches = value in alternatives
            else:
                matches = any(
                    re.fullmatch(
                        re.escape(pattern).replace(r"\*", ".*").replace(r"\?", "."),
                        value,
                        flags=re.DOTALL,
                    )
                    for pattern in alternatives
                )
            if not matches:
                return False
    return True


def has_pinned_subject(conditions: dict, subject_key: str) -> bool:
    """Require a single literal subject constraint for the role fixtures."""
    subjects = [
        entries[subject_key]
        for operator, entries in conditions.items()
        if operator in {"StringEquals", "StringLike"}
        and isinstance(entries, dict)
        and subject_key in entries
    ]
    return (
        len(subjects) == 1
        and isinstance(subjects[0], str)
        and bool(subjects[0])
        and not any(wildcard in subjects[0] for wildcard in "*?")
    )


def assume_role_allowed(policy: dict, provider_arn: str, claims: dict) -> bool:
    """Model one Allow statement and apply the local pinned-subject rule."""
    statements = policy.get("Statement", [])
    if (
        policy.get("Version") != "2012-10-17"
        or not isinstance(statements, list)
        or len(statements) != 1
    ):
        return False
    statement = statements[0]
    if (
        not isinstance(statement, dict)
        or statement.get("Effect") != "Allow"
        or statement.get("Action") != "sts:AssumeRoleWithWebIdentity"
        or statement.get("Principal") != {"Federated": provider_arn}
    ):
        return False

    provider = provider_arn.split(":oidc-provider/", 1)[-1]
    conditions = statement.get("Condition", {})
    if not isinstance(conditions, dict) or not has_pinned_subject(
        conditions, f"{provider}:sub"
    ):
        return False
    context = {f"{provider}:{key}": value for key, value in claims.items()}
    return condition_matches(conditions, context)
