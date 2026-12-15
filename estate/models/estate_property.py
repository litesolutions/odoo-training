from odoo import fields, models
from dateutil.relativedelta import relativedelta

class EstateProperty(models.Model):
  _name = 'estate.property'
  _description = "Property entities across the Real Estate management"

  name = fields.Char(required=True)
  description = fields.Text()
  postcode = fields.Char()
  date_availability = fields.Date(copy=False, default=fields.Date.today() + relativedelta(days=90))
  expected_price = fields.Float(required=True)
  selling_price = fields.Float(readonly=True, copy=False)
  bedrooms = fields.Integer(default=2)
  living_area = fields.Integer()
  facades = fields.Integer()
  garage = fields.Boolean()
  garden = fields.Boolean()
  garden_area = fields.Integer()
  garden_orientation = fields.Selection(
    string='Orientation',
        selection=[('north', 'North'),('south', 'South'),('east', 'East'),('west', 'West')],
        help="Orientation of the garden")
  active = fields.Boolean(default=True)
  state = fields.Selection(
    string='State',
        selection=[('new', 'New'),('offer_received', 'Offer Received'),('offer_accepted', 'Offer Accepted'),('sold', 'Sold'), ('cancelled', 'Cancelled')],
        default="new",
        copy=False,
        required=True)
  property_type_id = fields.Many2one("estate.property.type", string="Property Type")
  user_id = fields.Many2one("res.users", string='Salesperson', default=lambda self: self.env.user)
  partner_id = fields.Many2one("res.partner", string="Buyer", copy=False)
  tag_ids = fields.Many2many("estate.property.tag")
  offer_ids = fields.One2many("estate.property.offer", "property_id", string="Offers")