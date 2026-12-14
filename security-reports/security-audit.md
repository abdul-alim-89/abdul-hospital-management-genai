# Dependency Security Audit Report

**Date:** 2026-11-04
**Tool:** pip-audit
**Scope:** Python project dependencies (`requirements.txt`)

---

## 1. Summary

| Package | Installed Version | Findings | Highest Severity | Fixed In |
|---|---|---|---|---|
| dnspython | 2.8.0 | 1 | **High** | 2.9.0 |
| filelock | 4.1.0 | 17 | **High** | 4.2.1 |
| tornado | 6.5.10 | 1 | Medium | 6.6 |

**Total findings: 19**

| Severity | Count |
|---|---|
| High | 2 |
| Medium | 13 |
| Low | 4 |

---

## 2. High-Severity Findings

| Package | Version | CVE ID | Severity | Affected Versions | Patched Version | Status |
|---|---|---|---|---|---|---|
| dnspython | 2.8.0 | CVE-2026-114605 | High | - | 2.9.0 | Upgrade to fix |
| filelock | 4.1.0 | CVE-2026-112940 | High | >= 3.20.4, <= 4.2.0 | 4.2.1 | Upgrade to fix |

---

## 3. Full Findings Table

| # | Package | Version | CVE ID | Severity | Affected Versions | Patched Version |
|---|---|---|---|---|---|---|
| 1 | dnspython | 2.8.0 | CVE-2026-114605 | High | - | 2.9.0 |
| 2 | filelock | 4.1.0 | CVE-2026-112940 | High | >= 3.20.4, <= 4.2.0 | 4.2.1 |
| 3 | filelock | 4.1.0 | CVE-2026-112906 | Medium | >= 4.1.0, <= 4.2.0 | 4.2.1 |
| 4 | filelock | 4.1.0 | CVE-2026-112914 | Medium | >= 4.1.0, <= 4.2.0 | 4.2.1 |
| 5 | filelock | 4.1.0 | CVE-2026-112937 | Medium | >= 4.1.0, <= 4.2.0 | 4.2.1 |
| 6 | filelock | 4.1.0 | CVE-2026-112938 | Medium | >= 3.30.0, <= 4.2.0 | 4.2.1 |
| 7 | filelock | 4.1.0 | CVE-2026-112910 | Medium | >= 3.10.0, <= 4.2.0 | 4.2.1 |
| 8 | filelock | 4.1.0 | CVE-2026-112934 | Medium | >= 4.0.0, <= 4.2.0 | 4.2.1 |
| 9 | filelock | 4.1.0 | CVE-2026-112909 | Medium | <= 4.2.0 | 4.2.1 |
| 10 | filelock | 4.1.0 | CVE-2026-112911 | Medium | >= 3.30.0, <= 4.2.0 | 4.2.1 |
| 11 | filelock | 4.1.0 | CVE-2026-112939 | Medium | >= 3.22.0, <= 4.2.0 | 4.2.1 |
| 12 | filelock | 4.1.0 | CVE-2026-112915 | Medium | >= 3.20.4, <= 4.2.0 | 4.2.1 |
| 13 | filelock | 4.1.0 | CVE-2026-112935 | Medium | >= 3.22.0, <= 4.2.0 | 4.2.1 |
| 14 | filelock | 4.1.0 | CVE-2026-112908 | Medium | >= 3.30.0, <= 4.2.0 | 4.2.1 |
| 15 | filelock | 4.1.0 | CVE-2026-112913 | Low | >= 3.20.4, <= 4.2.0 | 4.2.1 |
| 16 | filelock | 4.1.0 | CVE-2026-112907 | Low | >= 3.22.0, <= 4.2.0 | 4.2.1 |
| 17 | filelock | 4.1.0 | CVE-2026-112912 | Low | >= 3.32.6, <= 4.2.0 | 4.2.1 |
| 18 | filelock | 4.1.0 | CVE-2026-112941 | Low | >= 4.1.0, <= 4.2.0 | 4.2.1 |
| 19 | tornado | 6.5.10 | CVE-2026-116577 | Medium | < 6.6 | 6.6 |

---