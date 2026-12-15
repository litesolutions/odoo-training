from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.float_utils import float_compare, float_is_zero


class EstateProperty(models.Model):
    _name = 'estate.property'
    _description = "Real Estate Property"

    @api.model
    def default_get(self, fields):
        # Extending defaults: super() returns the original defaults (field
        # defaults, context, user-defined ones). Only set ours as a fallback,
        # checking the key rather than the value so that a default of 0 is kept.
        res = super().default_get(fields)
        if 'facades' in fields and 'facades' not in res:
            res['facades'] = 2
        return res

    name = fields.Char(string="Title", required=True)
    description = fields.Text()
    postcode = fields.Char(default=lambda self: self.env.company.zip)
    date_availability = fields.Date(
        string="Available From",
        copy=False,
        default=lambda self: fields.Date.add(fields.Date.context_today(self), months=3),
    )
    expected_price = fields.Float(required=True)
    selling_price = fields.Float(readonly=True, copy=False)
    bedrooms = fields.Integer(default=2)
    living_area = fields.Integer(string="Living Area (sqm)")
    facades = fields.Integer()
    garage = fields.Boolean()
    garden = fields.Boolean()
    garden_area = fields.Integer(string="Garden Area (sqm)")
    garden_orientation = fields.Selection([
        ('north', "North"),
        ('south', "South"),
        ('east', "East"),
        ('west', "West"),
    ])
    property_type_id = fields.Many2one('estate.property.type', string="Property Type")
    buyer_id = fields.Many2one('res.partner', string="Buyer", copy=False)
    salesperson_id = fields.Many2one('res.users', string="Salesperson", default=lambda self: self.env.user)
    tag_ids = fields.Many2many('estate.property.tag', string="Tags")
    offer_ids = fields.One2many('estate.property.offer', 'property_id', string="Offers")
    total_area = fields.Integer(string="Total Area (sqm)", compute='_compute_total_area')
    best_price = fields.Float(string="Best Offer", compute='_compute_best_price')
    active = fields.Boolean(default=True)
    state = fields.Selection(
        [
            ('new', "New"),
            ('offer_received', "Offer Received"),
            ('offer_accepted', "Offer Accepted"),
            ('sold', "Sold"),
            ('cancelled', "Cancelled"),
        ],
        required=True,
        copy=False,
        default='new',
    )

    _check_expected_price = models.Constraint(
        'CHECK(expected_price > 0)',
        "The expected price must be strictly positive.",
    )
    _check_selling_price = models.Constraint(
        'CHECK(selling_price >= 0)',
        "The selling price cannot be negative.",
    )

    @api.depends('living_area', 'garden_area')
    def _compute_total_area(self):
        for prop in self:
            prop.total_area = prop.living_area + prop.garden_area

    @api.depends('offer_ids.price')
    def _compute_best_price(self):
        for prop in self:
            prop.best_price = max(prop.offer_ids.mapped('price'), default=0.0)

    @api.constrains('selling_price', 'expected_price')
    def _check_selling_price_ratio(self):
        for prop in self:
            # The selling price stays 0 until an offer is accepted
            if float_is_zero(prop.selling_price, precision_digits=2):
                continue
            if float_compare(prop.selling_price, prop.expected_price * 0.9, precision_digits=2) < 0:
                raise ValidationError(self.env._("The selling price cannot be lower than 90% of the expected price."))

    @api.onchange('garden')
    def _onchange_garden(self):
        if self.garden:
            self.garden_area = 10
            self.garden_orientation = 'north'
        else:
            self.garden_area = 0
            self.garden_orientation = False

    def action_sold(self):
        if 'cancelled' in self.mapped('state'):
            raise UserError(self.env._("Cancelled properties cannot be sold."))
        self.state = 'sold'
        return True  # not None: XML-RPC can't send None back

    def action_cancel(self):
        if 'sold' in self.mapped('state'):
            raise UserError(self.env._("Sold properties cannot be cancelled."))
        self.state = 'cancelled'
        return True
