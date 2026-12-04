# ERPNext accounting

SkillTech stays the place where fees are planned, invoiced and collected (including M-Pesa).
With ERPNext installed, every submitted fee document is also posted to the ERPNext accounts in the
**same transaction**: if ERPNext rejects a posting, the SkillTech document is not submitted, so the
two systems never disagree.

## One-time setup

1. Run the ERPNext setup wizard (company, fiscal year, chart of accounts) if it has not been run.
2. For each **School Company** in SkillTech, open it and fill the *ERPNext accounting* section:

   | Field | Example | Notes |
   |---|---|---|
   | ERPNext Company | NGO Kenya Ltd | Must use the **same currency** as the School Company (KES with KES) |
   | Fee income account | Tuition Fees - NKL | Empty = the company's default income account |
   | Cost center | Kakuma - NKL | Empty = the company's default cost center |
   | M-Pesa / mobile money account | M-Pesa Paybill - NKL | A Bank-type account; used for M-Pesa, Airtel, MTN |
   | Cash account | Cash - NKL | |
   | Bank account | KCB School Account - NKL | Bank transfers and sponsor payments |

   A Training Centre in Uganda belongs to a School Company in UGX, mapped to an ERPNext company in UGX,
   so multi-country, multi-currency works the same way as in SkillTech itself.
3. *SkillTech Integration Settings*: check that **Enable ERPNext accounting** is on. Optionally change
   the Customer Group, Territory and Item Group used for new records.

## What is posted

| In SkillTech | In ERPNext |
|---|---|
| Fee Invoice submitted | **Sales Invoice** to the trainee (or applicant). One item per fee component (items `STK-TUITION`, `STK-EXAM-FEE-NITA`…, created automatically). Instalments become the **payment schedule**, so ERPNext ageing matches SkillTech arrears. The discount and the sponsored part are deducted. |
| Fee Invoice with a Sponsor | A second **Sales Invoice** to the Sponsor for the sponsored part (switch: *Bill the sponsored part…*) |
| Fee Payment submitted | **Payment Entry** against that Sales Invoice. Channel decides the account: M-Pesa / mobile money → M-Pesa account, Cash → cash account, Bank transfer and Sponsor → bank account |
| Fee Payment by *Sponsor* | Paid against the Sponsor's invoice |
| Fee Payment by *Waiver* | Not posted (create a Credit Note in ERPNext if your accountant wants one) |
| Cancel Fee Payment / Fee Invoice | The Payment Entry / Sales Invoice(s) are cancelled too |

Customers are created once per person and remembered (*ERPNext Customer* field on Trainee,
Applicant and Sponsor). An applicant's customer carries over to their Trainee record.

Links to the ERPNext documents are shown on the Fee Invoice and Fee Payment forms.

## ERPNext installed for HR only

HRMS needs ERPNext. A School Company with no *ERPNext Company* set is simply **not posted**: fees work as
before, and each invoice shows the orange banner. Map the company when the accountant is ready, then use
*Post missing to ERPNext*.

## Catching up

Documents submitted while the link was off (or before ERPNext was installed) show an orange
"Not posted to ERPNext yet" banner. In *SkillTech Integration Settings* click
**Post missing to ERPNext** (optionally from a date). Each document is posted on its own; problems are
listed and the rest still go through.

## Common messages

| Message | Fix |
|---|---|
| Set the ERPNext Company on School Company … | Fill the ERPNext accounting section of that School Company |
| ERPNext Company … uses USD but School Company … bills in KES | Map the School Company to an ERPNext company in the same currency |
| Set the M-Pesa / mobile money account … | Fill that account on the School Company |
| ERPNext total … differs from the fee invoice total | A rounding or tax template in ERPNext changes totals; remove the tax template from the default Sales Taxes for this company |

## Switching off

Untick *Enable ERPNext accounting*. SkillTech fees keep working; nothing is posted until you switch it
back on and use *Post missing to ERPNext*.
