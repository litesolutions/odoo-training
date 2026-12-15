from odoo import api, fields, models, _
from odoo.exceptions import UserError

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

    validity = fields.Integer(
        default=7,
        string="Validity (days)",
    )

    date_deadline = fields.Date(
        compute="_compute_date_deadline",
        inverse="_inverse_date_deadline",
        string="Deadline",
    )

    @api.depends("create_date", "validity")
    def _compute_date_deadline(self):
        for record in self:
            # creation_date = (
            #     fields.Date.to_date(record.create_date)
            #     or fields.Date.today()
            # )

            # record.date_deadline = fields.Date.add(
            #     creation_date,
            #     days=record.validity,
            # )

            record.date_deadline = fields.Date.add(
                record.create_date or fields.Date.today(),
                days=record.validity,
            )

    def _inverse_date_deadline(self):
        for record in self:
            creation_date = (
                fields.Date.to_date(record.create_date)
                or fields.Date.today()
            )

            if record.date_deadline: # Campo de fecha tiene el valor por defecto False
                record.validity = (
                    record.date_deadline - creation_date
                ).days

    def action_accept(self):
        for offer in self:
            property_record = offer.property_id

            if property_record.state in ("sold", "canceled"):
                raise UserError(
                    _("This property is already closed.")
                )

            other_accepted = (
                property_record.offer_ids - offer
            ).filtered(
                lambda other: other.status == "accepted"
            )

            if other_accepted:
                raise UserError(
                    _("Only one offer can be accepted per property.")
                )

            offer.status = "accepted"

            property_record.write({
                "buyer_id": offer.partner_id.id,
                "selling_price": offer.price,
                "state": "offer_accepted",
            })

        return True

    def action_refuse(self):
        for offer in self:

            if offer.property_id.state in ("sold", "canceled"):
                raise UserError(
                    _("This property is already closed.")
                )

            if offer.status == "accepted":
                raise UserError(
                    _("An accepted offer cannot be refused.")
                )

            offer.status = "refused"

        return True

    _check_price = models.Constraint(
        "CHECK(price > 0)",
        "The offer price must be strictly positive.",
    )