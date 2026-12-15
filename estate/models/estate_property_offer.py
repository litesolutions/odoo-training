from odoo import fields, models

class EstatePropertyOffer(models.Model):
  _name = 'estate.property.offer'
  _description = "Offers on property"

  price = fields.Float()
  status = fields.Selection(
    string='State',
        selection=[('accepted', 'Offer Accepted'),('refused', 'Offer Refused')],
        copy=False)
  partner_id = fields.Many2one("res.partner", required=True)
  property_id = fields.Many2one("estate.property", required=True)