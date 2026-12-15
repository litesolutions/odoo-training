from odoo import api, fields, models, exceptions, tools
from dateutil.relativedelta import relativedelta

class EstateProperty(models.Model):
  _name = 'estate.property'
  _description = "Property entities across the Real Estate management"
  _check_expected_price = models.Constraint(
    'CHECK(expected_price > 0)',
    'The expected price should greater than 0.'
  )
  _check_selling_price = models.Constraint(
    'CHECK(selling_price >= 0)',
    'The selling price should be positive, or 0.'
  )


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
  total_area = fields.Integer(compute="_compute_total_area")
  best_price = fields.Float(compute="_compute_best_price")

  @api.depends("living_area", "garden_area")
  def _compute_total_area(self):
    for record in self:
      record.total_area = record.living_area + record.garden_area

  @api.depends("offer_ids.price")
  def _compute_best_price(self):
    for record in self:
      record.best_price = max(record.offer_ids.mapped("price"), default=0)

  @api.onchange("garden")
  def _onchange_garden(self):
    if self.garden:
      self.garden_area = 10
      self.garden_orientation = "north"
    else:
      self.garden_area = 0
      self.garden_orientation = False

  def sell_property(self):
    if 'cancelled' in self.mapped("state"):
      raise exceptions.UserError("A cancelled property cannot be sold.")
    self.state = 'sold'
    return True

  def cancel_property(self):
    if 'sold' in self.mapped("state"):
      raise exceptions.UserError("A sold property cannot be cancelled.")
    self.state = 'cancelled'
    return True

  @api.constrains('selling_price')
  def _check_selling_price(self):
    for record in self:
      if tools.float_is_zero(record.selling_price, precision_digits=2):
        return True
      pc90 = (record.expected_price * 0.90)
      if tools.float_compare(record.selling_price, pc90, precision_digits=2) == -1:
        raise exceptions.ValidationError(self.env._(r"The selling price must be at least 90% of the expected price."))