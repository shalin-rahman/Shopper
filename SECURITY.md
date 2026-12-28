# Security policy

## Supported versions

Shopper has no tagged release yet. Only the latest commit on the default branch gets security fixes.

## Reporting a vulnerability

Report privately through GitHub: open the **Security** tab and choose **Report a vulnerability**. Do not open a public issue.

Include the affected component, steps to reproduce, and the impact you expect. You should get a first reply within 7 days.

## Scope

In scope: tenant isolation (Row Level Security, tenant resolution from the host), authentication and token handling, payment callbacks, and data exposure between shops.

Out of scope: findings that need `ALLOW_TENANT_OVERRIDE=true` (a development-only setting), and issues in a deployment configured with a weak `JWT_SECRET_KEY`.
