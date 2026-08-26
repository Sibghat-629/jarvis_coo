# Architecture Decisions

## PostgreSQL
PostgreSQL was selected because the evaluation explicitly prefers it for relational data, transactions, and multi-tenant integrity. It is appropriate for audit tables, version history, and transactional activation.

## organization_id as the canonical ownership key
All organization-scoped resources are keyed by `organization_id`, and every query is filtered by that value. This prevents cross-tenant reads and writes and ensures the security model remains explicit.

## Immutable versions
Active versions are never edited in place. Instead, new versions are created and old versions remain unchanged. This preserves an auditable record of the exact activated content.

## Authentication
The prototype uses a lightweight local authentication model based on the `X-User-ID` header. This is enough to demonstrate secure tenant resolution without building a complete auth provider.

## Transactions
Activation is handled in a transactional way: validate ownership, mark the current active version inactive, activate the requested version, and append the audit event. This avoids inconsistent state on failure.

## Tool validation
Requested tools are treated as metadata only and validated against a strict allowlist. This prevents destructive or unsafe tool names from being stored or treated as permissions.

## Tenant isolation
Every organization-owned endpoint checks the authenticated user and restricts the query to the user's organization. This is the central security control of the platform.
