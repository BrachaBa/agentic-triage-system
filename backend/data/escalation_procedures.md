---
title: Escalation Procedures
category: operations
version: 2.3
---

# Escalation Procedures

This document describes how support agents should escalate issues that cannot be resolved at the first-line support level.

## When to Escalate

Escalate a ticket when:
1. The issue is a known bug that requires an engineering fix (reference the Known Bugs document).
2. The customer is requesting a refund exception outside normal policy.
3. The issue has persisted for more than 48 hours without resolution.
4. A security concern or data breach is suspected.
5. The customer is a VIP or Enterprise tier and is experiencing a service outage.
6. A legal or compliance question arises.

## Escalation Tiers

### Tier 1 — Support Agent (First Contact)
Handles password resets, billing inquiries, basic how-to questions, workaround delivery for known bugs.

### Tier 2 — Senior Support / Team Lead
Handles refund exceptions, account suspensions, complex billing disputes, and VIP customer issues. Escalate by assigning the ticket to the "T2-Queue" in the helpdesk system and tagging the ticket with `escalated-t2`.

### Tier 3 — Engineering Team
Handles bug reproductions, API issues, data integrity concerns. To escalate to engineering:
1. Open a Jira ticket in the **SUPPORT** project with the label `customer-escalation`.
2. Include: customer ID, affected product version, steps to reproduce, and the support ticket ID.
3. Link the Jira ticket to the support ticket.
4. Notify the on-call engineer via Slack in **#oncall-engineering** with the Jira ticket link.

### Tier 4 — Management / Legal
Handles potential legal disputes, regulatory complaints, and data breach notifications. Contact your team lead immediately; do not attempt to handle these independently.

## SLA for Escalations

| Tier | Initial Response | Resolution Target |
|------|-----------------|-------------------|
| T2   | 2 hours         | 24 hours          |
| T3   | 4 hours         | 48–72 hours       |
| T4   | Immediate       | Case-by-case      |

## Escalating Billing Issues

For billing disputes over $500, always loop in the Finance team by emailing billing-disputes@company.com with the ticket ID, customer name, amount in dispute, and a brief summary.

## Communication to Customers

When escalating, always inform the customer:
- That the issue has been escalated to a specialist team
- The expected response time based on SLA
- Their ticket reference number for follow-up

Do not promise specific resolution dates unless confirmed by the receiving team.
