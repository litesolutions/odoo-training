===========
Real Estate
===========

Training notes for the Odoo server framework tutorial.

Default values
==============

Ways to prefill a field on new records, from weakest to strongest: each one
overrides the previous ones. A ``default_get()`` override has the last word,
since it runs after all the others.

Defaults can depend on the context, but not on other fields of the record.
For field values that depend on each other, use computed fields.

Field attribute
---------------

.. code-block:: python

    bedrooms = fields.Integer(default=2)
    postcode = fields.Char(default=lambda self: self.env.company.zip)
    date_availability = fields.Date(default=lambda self: fields.Date.today())

Applied when a record is created: when the form opens, or on ``create()``.
A callable can read anything outside the record: the user, the company, the
context or other records.

- ⚠️ **Evaluated once at startup:** ``default=fields.Date.today()`` (with
  parentheses) runs when the server starts, so every record gets that day.
  Pass a callable: ``default=lambda self: fields.Date.today()``.
- 💡 **Today in the user's timezone:** ``fields.Date.context_today(self)``,
  as used for ``date_availability`` in `models/estate_property.py <models/estate_property.py>`__.
- ⚠️ **Not a database default:** the PostgreSQL column has no ``DEFAULT``, so
  an ``INSERT`` from psql doesn't get it.

User-defined defaults
---------------------

.. code-block:: xml

    <function model="ir.default" name="set" eval="('estate.property', 'garden_orientation', 'south')"/>

Stored as ``ir.default`` records, which is what "Set Default" in developer
mode creates. They can be limited to a user or a company, and are listed in
Settings > Technical > Actions > User-defined Defaults.
`data/ir_default_data.xml <data/ir_default_data.xml>`__ sets one at install.

- 💡 **Set them once:** put them in a ``noupdate="1"`` block so a module
  update doesn't overwrite what users changed since.

Context
-------

.. code-block:: xml

    <field name="context">{'search_default_available': 1, 'default_bedrooms': 3}</field>

``default_<field>`` keys in an action's or button's context override field and
user-defined defaults. The "Properties" action in
`views/estate_property_views.xml <views/estate_property_views.xml>`__ sets
``bedrooms`` to 3 this way, overriding the field default (2).
``search_default_<filter name>`` keys work alike for search filters: the same
action enables the "Available" filter when it opens.

- ⚠️ **Context keys spread:** a ``default_<field>`` key applies to every record
  created while the context is active, in any model with a field of that
  name. Keep these keys on actions and buttons; don't pass them along in
  Python code.

``default_get()`` override
--------------------------

.. code-block:: python

    @api.model
    def default_get(self, fields):
        # self.env.context is the caller's context: user keys (lang, tz, uid...) and the action's or button's keys.
        # Before super(), add ours first to keep the caller's default_* key, or last to override it.
        context = {'default_garden': True, **self.env.context}
        res = super(EstateProperty, self.with_context(context)).default_get(fields)
        if 'facades' in fields and not res.get('facades'):
            res['facades'] = 2  # fallback: only if no other default was found
        if 'state' in fields:
            res['state'] = 'new'  # forced: wins over every other default
        return res

``EstateProperty.default_get`` in `models/estate_property.py <models/estate_property.py>`__ uses the fallback case for
``facades``.

- 💡 **Only fill requested fields:** ``default_get`` is called with different
  lists: all the form's fields, only the fields missing from the values given
  to ``create()``, or a single field. Check ``if 'facades' in fields``.
- ⚠️ **No dependency between fields:** a default can't depend on another field
  of the same record, since values given to ``create()`` aren't in
  ``fields``. Use a computed field instead.

One2many fields
===============

``offer_ids`` on ``estate.property`` is the reverse side of the Many2one
``property_id`` on ``estate.property.offer``.

- Stored, but no column: like any non-computed field it is ``store=True``,
  so the ORM reads and writes it through the database and it can be searched.
  The data itself lives in the child table's ``property_id``, which must exist
  for the One2many to work.
- Offers created from the property's inline ``offer_ids`` list are linked
  automatically: on save, the ORM writes the property's id into
  ``property_id``, without any context key. See the ``offer_ids`` field in
  `views/estate_property_views.xml <views/estate_property_views.xml>`__.
- A child has exactly one parent. If records must be shared, use a Many2many.
- Lines added or changed in the form are saved together with the parent.

Tips & Warnings
---------------

- ⚠️ **Slow searches:** ``[('offer_ids.price', '>', 100000)]`` becomes a
  subquery, ``id IN (SELECT property_id FROM estate_property_offer WHERE
  price > 100000)``. You also can't sort or group by a One2many.
- 💡 **Tags as a read-only summary:** ``widget="many2many_tags"`` also works on
  a One2many. Use it with ``readonly="1"``.
- ⚠️ **Removing a tag detaches the child:** it detaches the offer from its
  property. Since ``property_id`` is required, saving fails with a NOT NULL
  error.
- ⚠️ **Adding a tag moves a child:** it links an existing offer, which moves it
  from its current property to this one.
