app_name = "skilltech_integrations"
app_title = "SkillTech Integrations"
app_publisher = "SkillTech"
app_description = "Optional links between SkillTech and ERPNext, Frappe LMS and the Education app"
app_email = "dev@skilltech.example"
app_license = "mit"

# Only SkillTech is required. ERPNext, LMS and Education are optional: each link
# switches on when its app is installed on the site and off when it is removed.
required_apps = ["itgeektz/skilltech"]

before_install = "skilltech_integrations.install.before_install"
after_install = "skilltech_integrations.install.sync_partner_fields"
after_migrate = "skilltech_integrations.install.sync_partner_fields"
# another app installed / removed on this site later
after_app_install = "skilltech_integrations.install.after_app_install"
before_app_uninstall = "skilltech_integrations.install.before_app_uninstall"

doc_events = {
	"Fee Invoice": {
		"on_submit": "skilltech_integrations.erpnext_link.on_fee_invoice_submit",
		"on_cancel": "skilltech_integrations.erpnext_link.on_fee_invoice_cancel",
	},
	"Fee Payment": {
		"on_submit": "skilltech_integrations.erpnext_link.on_fee_payment_submit",
		"on_cancel": "skilltech_integrations.erpnext_link.on_fee_payment_cancel",
	},
	"Trainee": {
		"after_insert": [
			"skilltech_integrations.erpnext_link.on_trainee_insert",
			"skilltech_integrations.education_link.on_trainee_insert",
		],
	},
	"Enrolment": {
		"after_insert": "skilltech_integrations.lms_link.on_enrolment_change",
		"on_update": "skilltech_integrations.lms_link.on_enrolment_change",
	},
	"Cohort": {
		"on_update": "skilltech_integrations.lms_link.on_cohort_update",
	},
	"Staff Member": {
		"after_insert": "skilltech_integrations.hrms_link.on_staff_insert",
	},
	# Employee exists only with ERPNext; the handler checks that the HRMS link is active
	"Employee": {
		"on_update": "skilltech_integrations.hrms_link.on_employee_update",
	},
}

app_include_js = "/assets/skilltech_integrations/js/integrations_desk.js"

export_python_type_annotations = False
boot_session = "skilltech_integrations.partners.boot_session"
