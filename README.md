# SkillTech Integrations

Optional links between **SkillTech** (trade school) and three Frappe apps:

| Partner app | What the link does | Switch in *SkillTech Integration Settings* |
|---|---|---|
| **ERPNext** (accounting) | Fee Invoice → Sales Invoice, Fee Payment → Payment Entry, sponsor billed separately, cancel follows | Enable ERPNext accounting (on) |
| **Frappe LMS** (online learning) | Cohort → LMS Batch, enrolled trainees join with their own login, progress on the Trainee form | Enable LMS (on); *LMS scores as CATs* (**off**) |
| **Education** (normal schools) | Trainee ↔ Education Student link, school history on the Trainee form | Enable Education (on) |

Every link is used **only when its partner app is installed on the site**. Without any of them
SkillTech and SkillTech Connect work exactly as before, so a site can run:

- SkillTech alone
- SkillTech + ERPNext (fees in the accounts)
- SkillTech + LMS (online courses)
- SkillTech + Education (an NGO that also runs normal schools)
- any mix of these, including all three

Partner apps can be installed before or after this app; their fields appear when they are installed
and are removed when they are uninstalled.

## Install

```bash
# SkillTech first (private repo, see skilltech/docs/installation.md)
bench get-app https://github.com/itgeektz/skilltech_integrations
bench --site your.site install-app skilltech_integrations
# any partner, now or later
bench get-app --branch version-15 https://github.com/frappe/erpnext   # version-16 on Frappe v16
bench --site your.site install-app erpnext
```

On **Frappe Cloud**: add the app from GitHub to the bench group together with SkillTech and the
partner apps you want, then install it on the site.

Supported: Frappe v15 and v16 (v17 develop is tracked), same `main` branch for all.
Tested combinations are listed in [docs/testing.md](docs/testing.md).

## Documentation

- [ERPNext accounting](docs/erpnext.md) — setup, what is posted, cancellations, catching up
- [Frappe LMS](docs/lms.md) — courses per level, batches per cohort, the CAT option
- [Education](docs/education.md) — linking trainees to school pupils
- [Testing](docs/testing.md) — test commands and the tested version matrix

## License

MIT
