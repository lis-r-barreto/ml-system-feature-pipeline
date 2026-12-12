"""Tier 1 tests for domain-oriented Financial Feature Store registry."""

from __future__ import annotations

import pytest

from financial_feature_store.domains import (
    DOMAIN_REGISTRY,
    list_domain_specs,
    resolve_domain_spec,
)


def test_domain_registry_covers_batch_and_real_time_financial_cases() -> None:
    specs = list_domain_specs()
    keys = {(spec.store_type, spec.domain) for spec in specs}
    assert {
        ("batch", "credit"),
        ("batch", "fraud"),
        ("batch", "churn"),
        ("real_time", "fraud"),
        ("real_time", "aml"),
    }.issubset(keys)
    assert len(DOMAIN_REGISTRY) == len(specs)


def test_real_time_domains_enable_online_store_and_batch_domains_do_not() -> None:
    batch_credit = resolve_domain_spec("batch", "credit")
    assert batch_credit.online_enabled is False
    assert "credit_applications" in batch_credit.feature_groups

    rt_fraud = resolve_domain_spec("real_time", "fraud")
    assert rt_fraud.online_enabled is True
    assert rt_fraud.feature_groups == ("customer_profiles", "card_window_aggs")

    rt_aml = resolve_domain_spec("real_time", "aml")
    assert rt_aml.online_enabled is True


def test_resolve_domain_spec_rejects_invalid_store_type_or_domain() -> None:
    with pytest.raises(ValueError, match="Unsupported store_type"):
        resolve_domain_spec("streaming", "fraud")

    with pytest.raises(ValueError, match="Unsupported domain"):
        resolve_domain_spec("batch", "crypto")

    with pytest.raises(ValueError, match="Unsupported combination"):
        resolve_domain_spec("real_time", "credit")
