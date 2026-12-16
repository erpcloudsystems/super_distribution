import frappe
from erpnext.accounts.doctype.pricing_rule.utils import get_applied_pricing_rules


def rebuild_pricing_rule_table(doc):
	"""Fill the document's Pricing Rules table from the rules kept on its item rows.

	Since ERPNext v16 a Delivery Note / Sales Invoice made from a Sales Order (or Delivery
	Note) keeps the source rate and each row's `pricing_rules`, but its Pricing Rules table
	stays empty. The shipping / cash / default discount split of this app reads that table,
	so rebuild it from the rows - one line per item code and rule, so an item on two rows is
	not discounted twice (ISS-2026-13641).
	"""
	if doc.get("ignore_pricing_rule"):
		return

	doc.set("pricing_rules", [])
	seen = set()
	rule_types = {}
	for row in doc.get("items") or []:
		if not row.get("item_code") or row.get("is_free_item"):
			continue

		for rule in get_applied_pricing_rules(row.get("pricing_rules")):
			key = (row.item_code, rule)
			if key in seen:
				continue
			seen.add(key)

			if rule not in rule_types:
				rule_types[rule] = frappe.db.get_value("Pricing Rule", rule, "custom_pricing_rule_type")

			doc.append(
				"pricing_rules",
				{
					"pricing_rule": rule,
					"item_code": row.item_code,
					"child_docname": row.name,
					"rule_applied": 1,
					"custom_pricing_rule_type": rule_types[rule],
				},
			)
