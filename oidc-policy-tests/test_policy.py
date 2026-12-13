import json
from pathlib import Path

import pytest

from policy import assume_role_allowed, condition_matches, has_pinned_subject

ROOT = Path(__file__).parent
REPO = "teodorio95-portofolio/example-repo"
GITHUB_PROVIDER = "arn:aws:iam::000000000000:oidc-provider/token.actions.githubusercontent.com"
GITLAB_PROVIDER = "arn:aws:iam::000000000000:oidc-provider/gitlab.com"
GITHUB_CLAIMS = {"aud": "sts.amazonaws.com", "sub": f"repo:{REPO}:environment:release"}
GITLAB_CLAIMS = {
    "aud": "sts.amazonaws.com",
    "sub": f"project_path:{REPO}:ref_type:branch:ref:main",
    "project_path": REPO,
    "ref_protected": "true",
    "environment": "release",
    "environment_protected": "true",
}


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def test_github_release_allowed():
    assert assume_role_allowed(load("github-trust.json"), GITHUB_PROVIDER, GITHUB_CLAIMS)


@pytest.mark.parametrize(
    ("claim", "value"),
    [
        pytest.param("aud", "https://example.test", id="wrong-audience"),
        pytest.param(
            "sub", "repo:teodorio95-portofolio/other:environment:release", id="wrong-repo"
        ),
        pytest.param("sub", f"repo:{REPO}:environment:staging", id="wrong-environment"),
        pytest.param("sub", "repo:fork-owner/example-repo:environment:release", id="fork"),
        pytest.param("sub", f"repo:{REPO}:ref:refs/heads/feature", id="branch-subject"),
    ],
)
def test_github_wrong_claim_rejected(claim, value):
    claims = GITHUB_CLAIMS | {claim: value}
    assert not assume_role_allowed(load("github-trust.json"), GITHUB_PROVIDER, claims)


def test_wrong_provider_rejected():
    assert not assume_role_allowed(load("github-trust.json"), GITLAB_PROVIDER, GITHUB_CLAIMS)


@pytest.mark.parametrize("wildcard", ["*", "?"])
def test_github_wildcard_subject_is_unsafe(wildcard):
    policy = load("github-trust.json")
    conditions = policy["Statement"][0]["Condition"]
    key = "token.actions.githubusercontent.com:sub"
    conditions["StringEquals"].pop(key)
    conditions["StringLike"] = {key: GITHUB_CLAIMS["sub"][:-1] + wildcard}
    context = {
        f"token.actions.githubusercontent.com:{claim}": value
        for claim, value in GITHUB_CLAIMS.items()
    }

    assert condition_matches(conditions, context)
    assert not has_pinned_subject(conditions, key)
    assert not assume_role_allowed(policy, GITHUB_PROVIDER, GITHUB_CLAIMS)


def test_gitlab_release_allowed_by_both_layers():
    assert assume_role_allowed(load("gitlab-trust.json"), GITLAB_PROVIDER, GITLAB_CLAIMS)
    assert condition_matches(load("gitlab-release-claims.json"), GITLAB_CLAIMS)


@pytest.mark.parametrize(
    ("claim", "value"),
    [
        pytest.param("aud", "https://example.test", id="wrong-audience"),
        pytest.param("sub", f"project_path:{REPO}:ref_type:branch:ref:feature", id="wrong-branch"),
        pytest.param(
            "sub", "project_path:fork-owner/example-repo:ref_type:branch:ref:main", id="fork"
        ),
    ],
)
def test_gitlab_wrong_iam_claim_rejected(claim, value):
    claims = GITLAB_CLAIMS | {claim: value}
    assert not assume_role_allowed(load("gitlab-trust.json"), GITLAB_PROVIDER, claims)


@pytest.mark.parametrize(
    ("claim", "value"),
    [
        pytest.param("aud", "https://example.test", id="wrong-audience"),
        pytest.param("project_path", "fork-owner/example-repo", id="wrong-project"),
        pytest.param("ref_protected", "false", id="unprotected-ref"),
        pytest.param("environment", "staging", id="wrong-environment"),
        pytest.param("environment_protected", "false", id="unprotected-environment"),
    ],
)
def test_gitlab_wrong_release_claim_rejected(claim, value):
    claims = GITLAB_CLAIMS | {claim: value}
    assert not condition_matches(load("gitlab-release-claims.json"), claims)


def test_gitlab_missing_environment_rejected():
    claims = {key: value for key, value in GITLAB_CLAIMS.items() if key != "environment"}
    assert not condition_matches(load("gitlab-release-claims.json"), claims)


def test_condition_alternatives_and_iam_wildcard_characters():
    conditions = {"StringLike": {"sub": ["literal[ab]", "release-?"]}}
    assert condition_matches(conditions, {"sub": "literal[ab]"})
    assert condition_matches(conditions, {"sub": "release-1"})
    assert not condition_matches(conditions, {"sub": "literala"})
    assert not condition_matches(conditions, {"sub": "release-12"})


def test_unsupported_operator_rejected():
    assert not condition_matches({"StringEqualsIfExists": {"sub": "example"}}, {})
