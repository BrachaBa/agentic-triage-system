---
title: SLA Terms and Response Times
category: policy
version: 1.2
---

# Service Level Agreement (SLA) Terms

This document defines the response and resolution commitments for different support tiers and issue priorities.

## Priority Levels

### P1 — Critical
**Definition**: Complete service outage affecting all users, data loss, or security breach.  
**Initial Response**: Within **4 hours** (24/7)  
**Resolution Target**: Within **8 hours**  
**Escalation**: Immediately to on-call engineering and management.

### P2 — High
**Definition**: Major feature unavailable for a significant subset of users, or severe performance degradation.  
**Initial Response**: Within **8 hours** (business hours)  
**Resolution Target**: Within **24 hours**  
**Escalation**: Engineering team notified within 4 hours of ticket creation.

### P3 — Medium
**Definition**: Non-critical feature impacted; a workaround exists.  
**Initial Response**: Within **1 business day**  
**Resolution Target**: Within **3 business days**  
**Escalation**: Standard T2/T3 escalation path.

### P4 — Low
**Definition**: Cosmetic issue, documentation request, or general inquiry.  
**Initial Response**: Within **2 business days**  
**Resolution Target**: Within **7 business days**  
**Escalation**: Only if customer becomes dissatisfied or deadline is approaching.

## Business Hours

Standard business hours: **Monday–Friday, 9:00 AM – 6:00 PM (UTC)**. P1 issues are handled 24/7 by the on-call rotation.

## Enterprise SLA

Enterprise customers have enhanced SLA terms:

| Priority | Response | Resolution |
|----------|----------|------------|
| P1       | 1 hour   | 4 hours    |
| P2       | 2 hours  | 8 hours    |
| P3       | 4 hours  | 1 business day |
| P4       | 1 business day | 3 business days |

Enterprise customers are also assigned a dedicated Customer Success Manager (CSM) who should be CC'd on all P1 and P2 tickets.

## SLA Breach Policy

If an SLA is breached:
1. The team lead must be notified immediately.
2. A root-cause analysis (RCA) must be completed within 5 business days.
3. Enterprise customers are eligible for service credits per their contract terms (typically 10% credit per breached SLA event, up to 30% monthly).

## Measurement

SLA timers start when a ticket is created and pause when waiting for a customer response (status: "Awaiting Customer"). The timer resumes when the customer replies.
