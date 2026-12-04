# Testing

```bash
bench --site test.site set-config allow_tests true
bench --site test.site run-tests --app skilltech_integrations
```

Tests for a partner app skip themselves when that app is not installed, so the same suite runs on
every combination. On a site where ERPNext's setup wizard has not been run, the ERPNext test prepares a
KES test company the way ERPNext's own tests do — **use a test site, never a live one**.

## Tested combinations (4 December 2026)

| Frappe | Partner apps on the site | Result |
|---|---|---|
| 15.129 | ERPNext 15.128 + Education 15.5 | 7 run, all pass |
| 15.129 | LMS 2.69 + payments (no ERPNext) | 4 run, 5 skipped, all pass |
| 15.129 | LMS uninstalled again | LMS fields removed from forms |
| 16.62 | none | 2 run, 7 skipped, all pass |
| 16.62 | ERPNext 16.62 + Education 16.0 + LMS 2.69 + payments, all installed **after** SkillTech | 9 run, all pass |
| 15.129 | ERPNext 15.128 + HRMS 15 + enest_stock, installed after SkillTech | 9 run, 3 skipped, all pass |
| 16.62 | ERPNext + Education + LMS + payments + HRMS 16 + enest_stock (every partner) | 12 run, all pass |

The suite has 12 tests since HRMS and enest_stock were added; rows above that line were run with the 9-test suite.

SkillTech (6 tests) and SkillTech Connect (1 test) were run on the same sites and pass.

CI (`.github/workflows/ci.yml`) runs the full partner set on v15 and v16 for every push.
