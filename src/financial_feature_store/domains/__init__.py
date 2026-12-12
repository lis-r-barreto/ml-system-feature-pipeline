"""Domain-oriented configuration for Financial Feature Store pipelines."""

from __future__ import annotations

from financial_feature_store.domains.registry import (
    DOMAIN_REGISTRY,
    VALID_DOMAINS,
    VALID_STORE_TYPES,
    DomainSpec,
    FeatureDomain,
    FeatureStoreType,
    list_domain_specs,
    resolve_domain_spec,
)

__all__ = [
    "DOMAIN_REGISTRY",
    "VALID_DOMAINS",
    "VALID_STORE_TYPES",
    "DomainSpec",
    "FeatureDomain",
    "FeatureStoreType",
    "list_domain_specs",
    "resolve_domain_spec",
]
