from odoo import fields, models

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
