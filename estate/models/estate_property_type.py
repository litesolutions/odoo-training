from odoo import fields, models

class EstatePropertyType(models.Model):
  _name = 'estate.property.type'
  _description = "Type of property"
  _check_property_type = models.UniqueIndex(
    "(LOWER(name))",
    "The name must be unique (case-insensitive)!",
  )

  name = fields.Char(required=True)
