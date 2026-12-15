from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.float_utils import float_compare, float_is_zero

class EstateProperty(models.Model):
    _name = "estate.property"
    _description = "Estate Property model"

    name = fields.Char(required=True)
    description = fields.Text()
    postcode = fields.Char()
    date_availability = fields.Date(
        copy=False,
        # def get_default()
        default=lambda self: fields.Date.add(
            fields.Date.today(),
            months=3,
        ),
    )
    expected_price = fields.Float(required=True)
    selling_price = fields.Float(
        readonly=True,
        copy=False
    )
    bedrooms = fields.Integer(default=2)
    living_area = fields.Integer()
    facades = fields.Integer()
    garage = fields.Boolean()
    garden = fields.Boolean()
    garden_area = fields.Integer(
        string='Garden Area'
    )
    garden_orientation = fields.Selection(
        string='Orientation',
        selection=[('north', 'North'), ('south', 'South'), ('east', 'East'), ('west', 'West')],
    )
    active = fields.Boolean(default=True)
    state = fields.Selection(
        selection=[
            ("new", "New"),
            ("offer_received", "Offer Received"),
            ("offer_accepted", "Offer Accepted"),
            ("sold", "Sold"),
            ("canceled", "Cancelled"),
        ],
        required=True,
        copy=False,
        default="new",
    )

    property_type_id = fields.Many2one(
        "estate.property.type",
        string="Property Type",
    )

    buyer_id = fields.Many2one(
        "res.partner",
        string="Buyer",
        copy=False,
    )

    salesperson_id = fields.Many2one(
        "res.users",
        string="Salesperson",
        # default indica qué valor usar si no se proporciona un vendedor.
        # lambda self crea una función corta que Odoo llama al calcular ese valor.
        # self.env.user devuelve el registro del usuario actual en esa operación.
        default=lambda self: self.env.user,
        # Alternativa 1. Usar el ID del usuario actual.
        # default=lambda self: self.env.uid,
        # Alternativa 2. Usar un método definido antes del campo.
        # default=_default_salesperson,
    )

    # Para la alternativa 2, descomenta este método y muévelo encima del campo.
    # def _default_salesperson(self):
    #     return self.env.user

    tag_ids = fields.Many2many(
        "estate.property.tag",
        string="Tags",
    )

    offer_ids = fields.One2many(
        "estate.property.offer",
        "property_id",
        string="Offers",
    )

    total_area = fields.Integer(
        compute="_compute_total_area",
    )

    @api.depends("living_area", "garden_area")
    def _compute_total_area(self):
        for record in self:
            record.total_area = (
                record.living_area + record.garden_area
            )

    # Alternativa: sumar el área del jardín solo si garden está marcado.
    # @api.depends("living_area", "garden", "garden_area")
    # def _compute_total_area(self):
    #     for record in self:
    #         garden_area = record.garden_area if record.garden else 0 # int(record.garden_area)
    #         record.total_area = record.living_area + garden_area

    best_price = fields.Float(
        compute="_compute_best_price",
        string="Best Offer",
    )

    @api.depends("offer_ids.price")
    def _compute_best_price(self):
        for record in self:
            record.best_price = max(
                record.offer_ids.mapped("price"),
                default=0.0,
            )

    @api.onchange("garden")
    def _onchange_garden(self):
        if self.garden:
            self.garden_area = 10
            self.garden_orientation = "north"
        else:
            self.garden_area = 0
            self.garden_orientation = False

    def action_cancel(self):
        for record in self:
            if record.state == "sold":
                raise UserError(
                    _("A sold property cannot be canceled.")
                )

            record.state = "canceled"

        return True

    # def action_cancel(self):
    #     if "sold" in self.mapped("state"):
    #         raise UserError(
    #             _("A sold property cannot be canceled.")
    #         )
    #     self.state="canceled"
    #     return True

    def action_sold(self):
        for record in self:
            if record.state == "canceled":
                raise UserError(
                    _("A canceled property cannot be sold.")
                )

            record.state = "sold"

        return True

    _check_expected_price = models.Constraint(
        "CHECK(expected_price > 0)",
        "The expected price must be strictly positive.",
    )

    _check_selling_price = models.Constraint(
        "CHECK(selling_price >= 0)",
        "The selling price must be positive.",
    )

    # @api.constrains("expected_price", "selling_price") Si añades el campo de "expected_price", también lo va a usar como check, y en nuestro caso no tiene sentido ya que el único campo que se debe tener en cuenta a la hora de hacer el constrain es el "selling_price"
    @api.constrains("selling_price")
    def _check_selling_price_ratio(self):
        for record in self:
            if float_is_zero(record.selling_price, precision_digits=2):
                continue
            minimum_price = record.expected_price * 0.9

            if float_compare(record.selling_price, minimum_price,precision_digits=2) < 0:

                raise ValidationError(
                # #     _("The selling price cannot be lower than 90% of the expected price.")
                    self.env._(r"The selling price cannot be lower than 90% of the expected price.")
                )
                # raise ValidationError(
                #     _("The selling price cannot be lower "
                #     "than 90% of the expected price.")
                # )