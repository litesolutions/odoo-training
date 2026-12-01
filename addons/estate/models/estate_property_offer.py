from odoo import fields, models

# from odoo import api
# from odoo.tools import formatLang


class EstatePropertyOffer(models.Model):
    _name = "estate.property.offer"
    _description = "Real Estate Property Offer"

    price = fields.Float()

    status = fields.Selection(
        selection=[
            ("accepted", "Accepted"),
            ("refused", "Refused"),
        ],
        copy=False,
    )

    partner_id = fields.Many2one(
        "res.partner",
        required=True,
    )

    property_id = fields.Many2one(
        "estate.property",
        required=True,
    )

    # @api.depends("partner_id.display_name", "price")
    # @api.depends_context("lang")
    # def _compute_display_name(self):
    #     for offer in self:
    #         partner_name = offer.partner_id.display_name
    #         price = formatLang(self.env, offer.price)
    #         offer.display_name = f"{partner_name} · {price}" if partner_name else price
