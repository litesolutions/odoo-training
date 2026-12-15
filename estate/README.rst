===========
Real Estate
===========

Training notes for the Odoo server framework tutorial.

Access rights
=============

In 20.0, ``ir.access`` replaces both ``ir.model.access`` and ``ir.rule``.
Each row of `security/ir.access.csv <security/ir.access.csv>`__ gives a model,
operations (``crud`` letters), an optional group and an optional ``domain``.

- A row with a group is a permission: users get what any of their groups'
  rows allow (OR).
- A row without a group is a restriction for everyone, admin included (AND):
  e.g. operation ``r`` with domain ``[('create_uid', '=', user.id)]``
  limits every user to the properties they created.
- Only the superuser and ``sudo()`` skip them.

Tips & Warnings
---------------

- ⚠️ **The shell is superuser:** ``odoo-bin shell`` runs as the superuser
  (uid 1, not admin), so access rights don't apply there. Test as a user with
  ``.with_user(env.ref('base.user_demo'))``.
- ⚠️ **readonly is only in the UI:** ``readonly=True`` doesn't protect a field
  from code or RPC: any user allowed to write properties can write
  ``selling_price``.

Module updates and XML ids
==========================

- Python changes need a server restart. Changes to the schema (a new or
  changed field) or to data files (XML, CSV) also need a module update,
  ``-u estate``. Adding a field with only a restart breaks the model: every
  read fails with "column ... does not exist".
- A record defined in a data file is tied to its XML id, e.g.
  ``estate.estate_property_action``, by a row in ``ir.model.data``.
  ``env.ref('estate.estate_property_action')`` finds it.

What ``-u`` does to records from data files:

================================== ==========================
Record                             On ``-u``
================================== ==========================
Edited in the UI                   Reverted to the file
Removed from the file              Deleted
``noupdate``, edited in the UI     Kept
``noupdate``, removed from file    Kept
``noupdate``, deleted in the UI    Created again
================================== ==========================

Tips & Warnings
---------------

- ⚠️ **Removing a field drops its column:** on ``-u``, the column of a field
  removed from the code is dropped, with its data.
- ⚠️ **Type changes convert the column:** changing a Char field to an Integer
  converts the values in place; a single value that can't be converted makes
  the whole update fail.
- ⚠️ **required isn't forced on existing NULLs:** if some rows already have no
  value, ``-u`` only logs a warning and the column stays nullable.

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
    date_availability = fields.Date(default=fields.Date.today)

Applied when a record is created: when the form opens, or on ``create()``.
A callable can read anything outside the record: the user, the company, the
context or other records.

- ⚠️ **Evaluated once at startup:** ``default=fields.Date.today()`` (with
  parentheses) runs when the server starts, so every record gets that day.
  Pass a callable: ``default=fields.Date.today`` (no parentheses), or a
  lambda for anything more: ``default=lambda self: ...``.
- 💡 **Today in the user's timezone:** ``fields.Date.context_today(self)``,
  as used for ``date_availability`` in `models/estate_property.py
  <models/estate_property.py>`__.
- ⚠️ **Not a database default:** the PostgreSQL column has no ``DEFAULT``, so
  an ``INSERT`` from psql doesn't get it.

User-defined defaults
---------------------

.. code-block:: xml

    <function model="ir.default" name="set" eval="('estate.property', 'garage', True)"/>

Stored as ``ir.default`` records, which is what "Set Default Values" in
developer mode creates. They can be limited to a user or a company, and are
listed in Settings > Technical > Actions > User-defined Defaults.
`data/ir_default_data.xml <data/ir_default_data.xml>`__ sets one at install.

- 💡 **Set them once:** put them in a ``noupdate="1"`` block so a module
  update doesn't overwrite what users changed since.
- ⚠️ **Only at install:** a ``<function>`` in a ``noupdate="1"`` block runs
  when the module is installed, not on update: a database that already had
  the module doesn't get the default.

Context
-------

.. code-block:: xml

    <field name="context">{'search_default_available': 1, 'default_living_area': 100}</field>

``default_<field>`` keys in an action's or button's context override field and
user-defined defaults. The "Properties" action in
`views/estate_property_views.xml <views/estate_property_views.xml>`__ prefills
``living_area`` with 100 this way.
``search_default_<filter name>`` keys work alike for search filters: the same
action enables the "Available" filter when it opens.

- ⚠️ **Context keys spread:** a ``default_<field>`` key applies to every
  record created while the context is active, in any model with a field of
  that name, e.g. records created by a button or by code running with that
  context. Keep these keys on actions and buttons; don't pass them along in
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
        if 'facades' in fields and 'facades' not in res:
            res['facades'] = 2  # fallback: only if no other default was found, 0 included
        if 'state' in fields:
            res['state'] = 'new'  # forced: wins over every other default
        return res

``EstateProperty.default_get`` in `models/estate_property.py
<models/estate_property.py>`__ uses the fallback case for ``facades``.

- 💡 **Only fill requested fields:** ``default_get`` is called with different
  lists: all the form's fields, only the fields missing from the values given
  to ``create()``, or a single field. Check ``if 'facades' in fields``.
- ⚠️ **fields is hidden:** inside ``default_get(self, fields)``, ``fields`` is
  the list of requested names, so ``fields.Date.today()`` fails there with
  "'list' object has no attribute 'Date'".
- ⚠️ **No dependency between fields:** ``default_get()`` receives field names
  only, never the values given to ``create()``, so a default can't read
  another field of the record. Use a computed field instead.

Search view domains
===================

Search view domains, such as the filters in
`views/estate_property_views.xml <views/estate_property_views.xml>`__, are
evaluated in the browser by the web client's Python-like interpreter (paths
under ``addons/web/static/src/``):

- ``search/search_model.js`` ``domainEvalContext``: the action's context
  merged with the user's context.
- ``core/domain.js`` ``Domain.toList(context)``: evaluates the domain with it.
- ``core/py_js/py_interpreter.js``: unknown names fall back to ``BUILTINS``,
  and only functions listed in ``allowedFns`` can be called.
- ``core/py_js/py_builtin.js`` ``BUILTINS``: the helpers below.

Names available there:

- ``uid``, ``lang``, ``tz``, ``allowed_company_ids``: the user's context.
- ``context_today()``: a date object, in the browser's timezone.
- ``today``: a string, the browser's local date; ``today()`` fails.
- ``now``: a string, the UTC datetime.
- ``datetime``, ``relativedelta``, ``time``: date arithmetic.
- ``self``: the typed text, in a search field's ``filter_domain`` only.
- ``active_id``: only when the action's context has it, e.g. an action opened
  from a record.
- ``parent``: not in search views; only in One2many lines of a form.

Relative date strings (``'today +1d'``, ``'=week_start +1w'``,
``'today =6H'``) are not evaluated by the browser: the server parses them in
the user's timezone, with the week start of the user's language (see the
docstring of ``parse_date`` in ``odoo/tools/date_utils.py`` for the syntax).
They are the simplest way to filter on dates.

Tips & Warnings
---------------

- ⚠️ **Datetimes are in UTC:** relative date strings handle the conversion;
  otherwise build local bounds and call ``.to_utc()``. ``now`` is already UTC.
- ⚠️ **Date-only strings on datetime fields:** on the server, ``'2026-12-15'``
  compared with a datetime field is read in the user's timezone (2026-12-14
  23:00 UTC in Brussels); a full datetime string is taken as UTC.
- 💡 **Browser vs server:** ``eval="..."`` in data files, such as
  `data/ir_default_data.xml <data/ir_default_data.xml>`__, is Python
  evaluated on the server (``DateTime``, ``relativedelta``...); search filters
  run in the browser.
- 💡 **OR and AND:** filters in the same block are OR'ed; blocks split by
  ``<separator/>`` are AND'ed.
- 💡 **Escaping:** write ``<`` as ``&lt;`` in XML attributes; ``>`` may stay.
- ⚠️ **No property paths in views:** ``create_date.hour_number`` works in
  Python domains, but view validation rejects it, so "any day's morning"
  can't be a plain view filter.
