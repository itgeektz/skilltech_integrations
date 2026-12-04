// Copyright (c) 2026, SkillTech and contributors
// For license information, please see license.txt

frappe.ui.form.on("SkillTech Integration Settings", {
	refresh(frm) {
		const p = (frm.doc.__onload && frm.doc.__onload.partners) || {};
		const row = (app, label) =>
			`<div style="margin:4px 0">${p[app] ? "✅" : "⚪"} <b>${label}</b> ${p[app] ? __("installed on this site") : __("not installed: this link stays off")}</div>`;
		frm.get_field("partner_status").$wrapper.html(
			row("erpnext", "ERPNext") + row("lms", "Frappe LMS") + row("education", "Education") + row("hrms", "HRMS") + row("enest_stock", "enest_stock")
		);
		if (p.erpnext && frm.doc.enable_erpnext_accounting) {
			frm.add_custom_button(__("Post missing to ERPNext"), () =>
				frappe.prompt(
					[{ fieldname: "from_date", fieldtype: "Date", label: __("From date (optional)") }],
					(v) =>
						frappe.call({ method: "skilltech_integrations.erpnext_link.post_missing", args: v, freeze: true }).then((r) => {
							const m = r.message || {};
							frappe.msgprint(
								__("Posted {0} invoices and {1} payments.", [m.invoices || 0, m.payments || 0]) +
									((m.errors || []).length ? "<br><br>" + m.errors.map(frappe.utils.escape_html).join("<br>") : "")
							);
						}),
					__("Post fee invoices and payments that are not in ERPNext yet")
				)
			);
		}
	},
});
