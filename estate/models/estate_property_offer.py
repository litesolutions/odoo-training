from dateutil.relativedelta import relativedelta

from odoo import api, fields, models

class EstatePropertyOffer(models.Model):
  _name = 'estate.property.offer'
  _description = "Offers on property"
  _check_offer_price = models.Constraint(
    'CHECK(price > 0)',
    'The offer price should greater than 0.'
  )

  price = fields.Float()
  status = fields.Selection(
    string='State',
        selection=[('accepted', 'Offer Accepted'),('refused', 'Offer Refused')],
        copy=False)
  partner_id = fields.Many2one("res.partner", required=True)
  property_id = fields.Many2one("estate.property", required=True)
  validity = fields.Integer(default=7)
  date_deadline = fields.Date(
    compute="_compute_date_deadline",
    inverse="_inverse_date_deadline",
  )

  @api.depends("create_date", "validity")
  def _compute_date_deadline(self):
    for record in self:
      base_date = (
        fields.Date.to_date(record.create_date)
        if record.create_date
        else fields.Date.context_today(record)
      )
      record.date_deadline = base_date + relativedelta(days=record.validity or 0)

  def _inverse_date_deadline(self):
    for record in self:
      if not record.date_deadline:
        record.validity = 0
        continue

      base_date = (
        fields.Date.to_date(record.create_date)
        if record.create_date
        else fields.Date.context_today(record)
      )
      record.validity = (record.date_deadline - base_date).days

  def accept_offer(self):
    for record in self:
      record.status = 'accepted'
      property_rec = record.property_id
      property_rec.partner_id = record.partner_id.id
      property_rec.selling_price = record.price
      for offer in property_rec.offer_ids:
        if offer != record:
          offer.status = 'refused'
    return True

  def refuse_offer(self):
    for record in self:
      record.status = 'refused'
      property_rec = record.property_id
      accepted_offer = False
      for offer in property_rec.offer_ids:
        if offer.status == 'accepted':
          accepted_offer = True
      if accepted_offer == False:
        property_rec.selling_price = 0
        property_rec.partner_id = None
    return True