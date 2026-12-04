# HRMS (Frappe HR)

SkillTech's **Staff Member** stays the school's view of a person: trades taught, centre, timetable hours.
HRMS's **Employee** stays the HR record: contract, leave, attendance, payroll. The link connects the two;
neither app takes over the other's work.

## Setup

1. Install ERPNext and HRMS (`version-15` or `version-16` branches), then map each School Company to its
   ERPNext Company (School Company → *ERPNext accounting* section). Accounting can stay unused: see
   [erpnext.md](erpnext.md#erpnext-installed-for-hr-only).
2. *SkillTech Integration Settings*: **Enable HRMS** is on by default.

## What happens

| Where | What |
|---|---|
| New Staff Member | Linked to the Employee with the same user, or the same company / personal / preferred email, if one exists and is not linked yet |
| Staff Member without an Employee | **Links → Create HR Employee** asks for the date of birth and creates the Employee in the School Company's ERPNext company (name, gender, joining date, user, email, phone copied). HR completes the rest in HRMS |
| Staff Member form | **HR record (HRMS)** panel: Employee status, designation, department and approved leave days this year |
| HR sets an Employee to *Left* | The linked Staff Member becomes *Left* (switch: *When HR sets an Employee to Left…*) |

SkillTech never edits Employee records after creating one: HR owns them.
