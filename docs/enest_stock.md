# enest_stock (movable property custody)

SkillTech's **Resource Issue** records which trainee or staff member has a tool. enest_stock's
**Movable Property Custody Request** moves the same item between warehouses through enest's own approval
workflow (Draft → … → *Received*). The link creates **draft** requests from SkillTech; it never submits
them, so enest's approvals and warehouse permissions stay in charge.

## Setup

| Where | Field |
|---|---|
| Training Resource | **ERPNext Item** and **Store warehouse** (where the item is kept when nobody has it) |
| Training Centre | **Custody warehouse** (tracks items held by trainees and staff of that centre) |
| School Company | **ERPNext Company** (ERPNext accounting section) |

*SkillTech Integration Settings*: **Enable enest_stock** is on by default.

## What happens

1. Issue a tool in SkillTech (Resource Issue), then **Links → Create custody request**. A draft request
   moves the item from the store warehouse to the centre's custody warehouse, with the trainee's or staff
   member's login as *Received by*. A single item carries the resource's serial / asset number as its unit tag.
2. The custodian approves and receives it in enest_stock as usual.
3. When the tool comes back, tick *Returned* with its condition on the Resource Issue, then
   **Links → Create custody return**. The draft return goes back to the store with the condition
   (Good, Damaged, or Lost → *Missing*).

The Resource Issue shows a **Custody (enest_stock)** panel with both requests and their workflow state.
SkillTech's Resource Issue keeps counting available quantity on its own; enest's custody ledger is the
warehouse-level record.

## Coexistence notes

- enest_stock customises Purchase Order only (naming and a required project); it does not touch the
  Sales Invoice, Payment Entry, Customer or Item records that SkillTech posts.
- No DocType, module or role names are shared (checked by SkillTech's name-clash test).
