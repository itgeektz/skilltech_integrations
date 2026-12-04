# Copyright (c) 2026, SkillTech and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from skilltech_integrations.partners import PARTNERS, installed


class SkillTechIntegrationSettings(Document):
	def onload(self):
		self.set_onload("partners", {app: installed(app) for app in PARTNERS})
