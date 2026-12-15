from odoo import fields, models

class EstatePropertyTag(models.Model):
  _name = 'estate.property.tag'
  _description = "Property tags"
  _check_property_tag = models.UniqueIndex(
    "(LOWER(name))",
    "The name must be unique (case-insensitive)!",
  )

  name = fields.Char(required=True)
