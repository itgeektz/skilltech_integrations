"""Which partner apps are on this site, and are their links switched on?"""

import frappe

PARTNERS = ("erpnext", "lms", "education", "hrms", "enest_stock")
SETTING = {
	"erpnext": "enable_erpnext_accounting",
	"lms": "enable_lms",
	"education": "enable_education",
	"hrms": "enable_hrms",
	"enest_stock": "enable_enest_stock",
}


def installed(app):
	return app in frappe.get_installed_apps()


def settings():
	return frappe.get_cached_doc("SkillTech Integration Settings")


def active(app):
	"""Partner app installed AND its link enabled in SkillTech Integration Settings."""
	if not installed(app):
		return False
	try:
		return bool(settings().get(SETTING[app]))
	except Exception:
		return False


def boot_session(bootinfo):
	"""Tell the desk which links are on, so buttons and panels appear only where they work."""
	try:
		bootinfo.skilltech_integrations = {app: active(app) for app in PARTNERS}
		bootinfo.skilltech_integrations["lms_scores_as_cats"] = bool(active("lms") and settings().lms_scores_as_cats)
	except Exception:
		bootinfo.skilltech_integrations = {}
