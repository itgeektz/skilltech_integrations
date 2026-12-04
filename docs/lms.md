# Frappe LMS (online learning)

LMS and SkillTech stay separate apps. SkillTech remains the record of admissions, attendance, CATs,
exams and certificates; LMS delivers online lessons and quizzes. The link only connects the two.

## Setup

1. Create the course in LMS (lessons, quizzes).
2. In SkillTech open the **Trade Level** (e.g. *Electrical-L1*) and set **LMS Course** in the
   *Online learning (LMS)* section.
3. *SkillTech Integration Settings*: **Enable LMS** and **Enrol trainees automatically** are on by default.

## What happens

| In SkillTech | In LMS |
|---|---|
| A Cohort of that level is saved | An **LMS Batch** with the level's course (unpublished, so it is not sold on the LMS site). The batch is shown on the Cohort |
| An Enrolment is created with status *Enrolled* | The trainee gets a login (their email, role *LMS Student*), joins the batch and is enrolled in the course |
| Trainee has no email | Skipped with a notice; the enrolment itself is not blocked. Add the email and re-save the enrolment |
| Trainee form | **Online learning** panel: course progress and the latest quiz results |

Past pupils can be enrolled in refresher courses the normal LMS way with the same login.

## LMS scores as CATs (off by default)

LMS quiz scores do **not** count towards SkillTech results unless the school decides so.
When *LMS scores as CATs* is switched on, the Cohort form gets **Import LMS scores as CAT**: it creates
a **draft** CAT Assessment with each trainee's average quiz percentage for the level's course
(trainees without quiz attempts are marked absent). The instructor reviews and submits it like any CAT.

## Versions

LMS `main` supports Frappe v15 (15.121 or newer) and v16. LMS needs the `payments` app
(`version-15` / `version-16` branch).
