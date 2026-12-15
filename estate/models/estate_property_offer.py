from odoo import api, fields, models
from odoo.exceptions import UserError


class EstatePropertyOffer(models.Model):
    _name = 'estate.property.offer'
    _description = "Real Estate Property Offer"

    price = fields.Float()
    status = fields.Selection(
        [
            ('accepted', "Accepted"),
            ('refused', "Refused"),
        ],
        copy=False,
    )
    partner_id = fields.Many2one('res.partner', string="Partner", required=True)
    property_id = fields.Many2one('estate.property', required=True)
    validity = fields.Integer(string="Validity (days)", default=7)
    date_deadline = fields.Date(
        string="Deadline",
        compute='_compute_date_deadline',
        inverse='_inverse_date_deadline',
    )

    _check_price = models.Constraint(
        'CHECK(price > 0)',
        "The offer price must be strictly positive.",
    )

    # create_date is only set once the record is saved: fall back to now before that
    @api.depends('create_date', 'validity')
    def _compute_date_deadline(self):
        for offer in self:
            # create_date is a datetime: .date() makes it a date, as datetime/date mixes raise TypeError
            start = (offer.create_date or fields.Datetime.now()).date()
            # date + relativedelta(days=...) stays a date
            offer.date_deadline = fields.Date.add(start, days=offer.validity)
            # Equivalent code:
            # offer.date_deadline = start + relativedelta(days=offer.validity)

    def _inverse_date_deadline(self):
        for offer in self.filtered('date_deadline'):
            start = (offer.create_date or fields.Datetime.now()).date()
            # date - date gives a timedelta, whose .days is the whole number of days
            offer.validity = (offer.date_deadline - start).days
            # Not relativedelta(offer.date_deadline, start).days: it splits the gap
            # into months and days, e.g. 40 days from January 1 give months=1, days=9.

    # Onchanges never call inverses: without this, validity would only update on save
    @api.onchange('date_deadline')
    def _onchange_date_deadline(self):
        self._inverse_date_deadline()

    def action_accept(self):
        for offer in self:
            if 'accepted' in offer.property_id.offer_ids.mapped('status'):
                raise UserError(self.env._("An offer has already been accepted for this property."))
            offer.status = 'accepted'
            offer.property_id.buyer_id = offer.partner_id
            offer.property_id.selling_price = offer.price
        return True

    def action_refuse(self):
        # Assigning on a recordset writes all its records: no loop needed
        self.status = 'refused'
        return True
