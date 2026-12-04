// SkillTech Integrations: panels on SkillTech forms for ERPNext, LMS and Education.
// Every block checks frappe.boot.skilltech_integrations, so nothing shows when a partner is missing.
(() => {
	const on = (k) => !!(frappe.boot.skilltech_integrations || {})[k];
	const esc = (s) => frappe.utils.escape_html(s == null ? "" : String(s));

	function panel(frm, key, title, html) {
		frm.dashboard.add_section(`<div class="stk-int-${key}"><h6 style="margin:0 0 6px">${esc(title)}</h6>${html}</div>`, "");
	}

	frappe.ui.form.on("Trainee", {
		refresh(frm) {
			if (frm.is_new()) return;
			if (on("lms")) {
				frappe.call("skilltech_integrations.lms_link.learning_summary", { trainee: frm.doc.name }).then((r) => {
					const d = r.message || {};
					if (!d.active) return;
					if (!d.user) return panel(frm, "lms", __("Online learning"), `<div class="text-muted">${__("No login yet: add an email address and enrol the trainee.")}</div>`);
					const courses = (d.courses || []).map((c) =>
						`<div>${esc(c.title || c.course)} — <b>${Math.round(c.progress || 0)}%</b></div>`).join("") || `<div class="text-muted">${__("Not enrolled in any online course")}</div>`;
					const quizzes = (d.quizzes || []).slice(0, 5).map((q) =>
						`<div>${esc(q.quiz_title)}: ${q.score}/${q.score_out_of} (${q.percentage}%) ${q.percentage >= q.passing_percentage ? "✅" : "⚠️"}</div>`).join("");
					panel(frm, "lms", __("Online learning"), courses + (quizzes ? `<div style="margin-top:6px" class="text-muted">${__("Latest quizzes")}</div>${quizzes}` : ""));
				});
			}
			if (on("education")) {
				if (frm.doc.education_student) {
					frappe.call("skilltech_integrations.education_link.school_history", { trainee: frm.doc.name }).then((r) => {
						const d = r.message || {};
						if (!d.student) return;
						const progs = (d.programs || []).map((p) => `<div>${esc(p.program)} ${esc(p.academic_year || "")}</div>`).join("");
						panel(frm, "edu", __("School history (Education)"),
							`<div><a href="${frappe.utils.get_form_link("Student", d.student.name)}">${esc(d.student.student_name)}</a></div>${progs}`);
					});
				} else {
					frm.add_custom_button(__("Find in Education"), () => {
						frappe.call("skilltech_integrations.education_link.education_matches", { trainee: frm.doc.name }).then((r) => {
							const rows = r.message || [];
							if (!rows.length) return frappe.msgprint(__("No matching Education Student found."));
							const d = new frappe.ui.Dialog({
								title: __("Link Education Student"),
								fields: [{ fieldname: "student", fieldtype: "Select", label: __("Student"), reqd: 1,
									options: rows.map((s) => ({ value: s.name, label: `${s.student_name} (${s.name}) — ${s.reason}` })) }],
								primary_action_label: __("Link"),
								primary_action(v) {
									frappe.call({ method: "skilltech_integrations.education_link.link_education_student",
										args: { trainee: frm.doc.name, student: v.student } }).then(() => { d.hide(); frm.reload_doc(); });
								},
							});
							d.show();
						});
					}, __("Links"));
				}
			}
		},
	});

	frappe.ui.form.on("Cohort", {
		refresh(frm) {
			if (frm.is_new() || !on("lms_scores_as_cats") || !frm.doc.lms_batch) return;
			frm.add_custom_button(__("Import LMS scores as CAT"), () =>
				frappe.prompt([{ fieldname: "term", fieldtype: "Data", label: __("Term"), default: "Term 1", reqd: 1 }], (v) =>
					frappe.call({ method: "skilltech_integrations.lms_link.import_quiz_scores_as_cat", args: { cohort: frm.doc.name, term: v.term } })
						.then((r) => frappe.set_route("Form", "CAT Assessment", r.message))
				), __("Links"));
		},
	});

	["Fee Invoice", "Fee Payment"].forEach((dt) =>
		frappe.ui.form.on(dt, {
			refresh(frm) {
				if (!on("erpnext") || frm.doc.docstatus !== 1) return;
				const f = dt === "Fee Invoice" ? "erpnext_sales_invoice" : "erpnext_payment_entry";
				if (!frm.doc[f] && !(dt === "Fee Payment" && frm.doc.channel === "Waiver"))
					frm.dashboard.set_headline_alert(__("Not posted to ERPNext yet. Use 'Post missing to ERPNext' in SkillTech Integration Settings."), "orange");
			},
		})
	);
})();
