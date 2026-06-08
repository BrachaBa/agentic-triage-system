---
title: Known Bugs and Workarounds
category: engineering
version: 3.0
last_updated: 2026-06-01
---

# Known Bugs and Workarounds

This document lists currently tracked bugs, their status, and workarounds for support agents to share with customers.

## Active Bugs

### BUG-1042: Mobile App Login Fails After Password Reset

**Severity**: High  
**Affected versions**: iOS and Android app versions prior to 3.2  
**Status**: Fixed in app version 3.2 (released 2026-05-28)

**Description**: Users who reset their password via email may be unable to log in on the mobile app even with the correct new password. The app caches a stale authentication token.

**Workaround**: Ask the customer to uninstall and reinstall the mobile app. Alternatively, clearing the app cache via device settings resolves the issue. Customers on the latest version (3.2+) are not affected.

---

### BUG-1089: CSV Import Fails for Files with UTF-8 BOM Encoding

**Severity**: Medium  
**Affected versions**: Web app, all versions  
**Status**: Under investigation (engineering team notified, no ETA)

**Description**: CSV files saved with UTF-8 BOM encoding (common in Excel on Windows) fail to import with an opaque "invalid format" error. Standard UTF-8 files are unaffected.

**Workaround**: Ask the customer to re-save the CSV as "UTF-8" (without BOM) in Excel: File → Save As → Tools → Web Options → Encoding → UTF-8.

---

### BUG-1101: Dashboard Chart Does Not Refresh Without Hard Reload

**Severity**: Low  
**Affected versions**: Web app, Chrome 124+  
**Status**: Fix in progress (estimated release 2026-06-15)

**Description**: After updating data, the main dashboard chart continues to show stale data until the user performs a hard reload (Ctrl+Shift+R / Cmd+Shift+R).

**Workaround**: Advise the customer to perform a hard reload. The automatic refresh interval has been temporarily increased to 60 seconds as a partial mitigation.

---

### BUG-1113: Email Notifications Delayed for Enterprise Accounts

**Severity**: Medium  
**Affected versions**: All (email delivery system)  
**Status**: Resolved — root cause was a misconfigured email relay; fix deployed 2026-05-31

**Description**: Enterprise accounts experienced 2–6 hour delays in notification emails. The issue affected accounts using custom email domains.

**Workaround**: N/A — resolved. Customers who missed notifications should check their event log under **Settings → Notifications → History**.

---

## Resolved Bugs (Recent)

| Bug ID   | Description                              | Fixed In     |
|----------|------------------------------------------|--------------|
| BUG-1008 | Two-factor auth code rejected on Safari  | Web 2.14.1   |
| BUG-1031 | API rate-limit headers missing           | API v3.1.0   |
| BUG-1055 | Export to PDF truncates long table rows  | Web 2.15.0   |
