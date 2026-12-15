from odoo import fields, models


class EstatePropertyTag(models.Model):
    _name = 'estate.property.tag'
    _description = "Real Estate Property Tag"

    name = fields.Char(required=True)

    # A unique index on an expression: "Cozy" and "cozy" count as the same name,
    # which a UNIQUE(name) constraint can't express.
    _name_lower_uniq = models.UniqueIndex(
        '(LOWER(name))',
        "A property tag with this name already exists.",
    )
