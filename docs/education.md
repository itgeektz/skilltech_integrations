# Education app (normal schools)

Some NGOs run normal schools (Education app) and trade schools (SkillTech) side by side. A pupil may
finish school and later join a trade. The two apps keep their own admissions, fees and grades; the
link connects the person's records.

SkillTech's own DocTypes are named **Trainee**, **Training Centre** and **Fee Package** so that they
never clash with Education's *Student*, *Campus* and *Fee Structure*.

## Linking

- **Automatic**: when a Trainee is created, the Education Student with the same email, or the same
  first name + last name + date of birth, is linked if there is exactly one such match
  (switch: *Suggest / link automatically*). A phone match alone is only suggested, never linked.
- **Manual**: on the Trainee form, **Links → Find in Education** lists candidates with the reason for
  each match; choose one and click *Link*. One Education Student can be linked to only one Trainee.

Once linked, the Trainee form shows a **School history (Education)** panel with the student record and
their program enrolments.

## Combined reporting

The link field *Education Student* on Trainee can be used in report builder and in custom reports to
follow pupils from school into trades and, with SkillTech Connect, into work.
