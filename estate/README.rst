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
- ⚠️ **Public methods can be called remotely:** any method whose name doesn't
  start with ``_``, such as ``action_sold``, can be called over RPC by users
  with access to the model, whether a button shows it or not. Hiding a button
  isn't security; prefix internal methods with ``_``.

Module updates and XML ids
==========================

- Python changes need a server restart. Changes to the schema (a new or
  changed field) or to data files (XML, CSV) also need a module update,
  ``-u estate``. Adding a field with only a restart breaks the model: every
  read fails with "column ... does not exist".
- A record defined in a data file is tied to its XML id, e.g.
  ``estate.estate_property_action``, by a row in ``ir.model.data``.
  ``env.ref('estate.estate_property_action')`` finds it.

What ``-u`` does to records from data files (demo data files are always
``noupdate``):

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

Recordsets
==========

``self``, ``prop.offer_ids`` or ``env['estate.property'].search([])`` are
recordsets: ordered sets of 0, 1 or more records of one model, not lists of
rows.

- Reading a field needs exactly one record: ``props.name`` on several records
  fails with "Expected singleton". Assigning works on all of them at once:
  ``props.facades = 4`` is an ``UPDATE ... WHERE id IN (...)``. That's why
  ``action_refuse`` in `models/estate_property_offer.py
  <models/estate_property_offer.py>`__ needs no loop, while ``action_accept``
  reads values and loops.
- An empty recordset is falsy. An empty Many2one is an empty recordset, not
  ``None``: ``prop.buyer_id.country_id.name`` gives ``False`` instead of
  failing. Test it with ``if prop.buyer_id:``.
- ``mapped('bedrooms')`` gives a list of values; ``mapped('tag_ids')`` gives a
  recordset, without duplicates. ``filtered()`` and ``sorted()`` return
  recordsets too, and ``|``, ``&``, ``-`` and ``in`` work like set operations.
- ``browse(id)`` doesn't query the database: ``browse(999999)`` is truthy and
  only fails on the first field read ("Record does not exist or has been
  deleted"). ``exists()`` keeps the records that do exist.
- Recordsets don't change: ``with_context()`` and ``with_user()`` return a new
  recordset with the same records and another environment, so use their
  result. ``env.context`` itself is read-only.

Prefetching
-----------

Looping over a recordset doesn't cost one query per record. The first field
read on one record loads the model's stored fields for all the records of the
set, and following a Many2one does the same for the related records. Reading
the title and property type of every property takes 2 queries, whether there
are 3 properties or 300.

Tips & Warnings
---------------

- ⚠️ **NULL reads as False or 0:** empty Char, Text and Boolean fields read
  ``False``, Integer ``0`` and Float ``0.0``. Domains follow suit:
  ``('living_area', '=', 0)`` becomes ``living_area IN (0) OR living_area IS
  NULL``. Raw SQL has to handle NULL itself.
- ⚠️ **Archived records:** ``search()`` adds ``active IS TRUE`` unless the
  domain mentions ``active`` or the context has ``active_test=False``.
  ``browse()`` and ``env.ref()`` still return archived records.
- 💡 **What copy() copies:** Many2many links (tags), not One2many lines
  (offers). Fields with ``copy=False`` get their default (``state``), and
  ``name`` gets " (copy)".
- 💡 **Writing x2many fields:** ``prop.tag_ids += tag`` adds a tag,
  ``prop.tag_ids = tag`` replaces them all.
- 💡 **Display name:** records are shown by their ``display_name``, taken from
  the ``name`` field by default. Offers have none, so they read
  ``estate.property.offer,1``, e.g. in breadcrumbs; ``_rec_name`` picks
  another field.

One2many fields
===============

``offer_ids`` on ``estate.property`` is the reverse side of the Many2one
``property_id`` on ``estate.property.offer``.

- Stored (``store=True``, like any non-computed field) but without a column:
  its data is the child table's ``property_id``, which must exist. The ORM
  reads and writes it through that column, so it can be searched.
- Offers created from the property's inline ``offer_ids`` list are linked
  automatically: on save, the ORM writes the property's id into
  ``property_id``, without any context key. See the ``offer_ids`` field in
  `views/estate_property_views.xml <views/estate_property_views.xml>`__.
- A child has exactly one parent. If records must be shared, use a Many2many.
- Lines added or changed in the form are saved together with the parent.

Tips & Warnings
---------------

- ⚠️ **Subquery searches:** ``[('offer_ids.price', '>', 100000)]`` becomes
  ``EXISTS (SELECT ... FROM estate_property_offer WHERE price > 100000 AND
  property_id = estate_property.id)``. ``property_id`` has no index, so this
  gets slow on large tables: add ``index=True`` to it then. You also can't
  sort or group by a One2many.
- 💡 **Tags as a read-only summary:** ``widget="many2many_tags"`` also works on
  a One2many. Use it with ``readonly="1"``, and only if the child has a
  readable name: offers have no ``name`` field, so their tags would read
  ``estate.property.offer,1``.
- ⚠️ **Removing a tag detaches the child:** it detaches the offer from its
  property. Since ``property_id`` is required, saving fails with a NOT NULL
  error.
- ⚠️ **Adding a tag moves a child:** it links an existing offer, which moves it
  from its current property to this one.
- ⚠️ **Context keys reach the lines:** a ``default_<field>`` key in the
  context, e.g. ``default_validity``, also applies to offers added through the
  property's form or ``write()``. Only ``create()`` removes these keys before
  creating its One2many lines.

Computed fields
===============

``total_area`` and ``best_price`` on properties and ``date_deadline`` on
offers are computed: a method sets their value from the fields listed in
``@api.depends``.

- Not stored by default: computed on first read, then kept in the ORM cache
  until the transaction ends. A web request is one transaction, committed at
  the end, so each new screen or call computes it again.
- Read-only by default, unless it has an ``inverse`` method: ``date_deadline``
  is editable without ``readonly=False``.
- ``store=True`` keeps the value in a column, updated when a dependency
  changes.
- Dependencies can follow relations: ``@api.depends('offer_ids.price')``
  updates ``best_price`` when an offer's price changes.
- Prefer them to onchanges: an onchange only runs in the form view, a
  computed field also runs when code creates or writes records.

``@api.depends`` builds a dependency graph. When a dependency changes,
nothing is computed right away:

- a non-stored field is dropped from the cache, and its next read computes it
  again;
- a stored field is marked as to compute, and is computed on its next read,
  before a search on it, or at the latest when changes are written to the
  database (at the end of the request).

Tips & Warnings
---------------

- ⚠️ **Missing dependency:** changing a field the method reads but
  ``@api.depends`` doesn't list doesn't trigger a recompute: the value stays
  outdated until a listed dependency changes. A non-stored field is also
  fixed at the next request, which computes it from scratch; a stored one
  stays wrong in the database.
- ⚠️ **No @api.depends at all:** a non-stored field is computed once per
  request, so it's fresh on each screen but not after a change in the same
  request. A stored one is computed only for the records that exist when its
  column is created (module install or upgrade): records created later stay
  empty, and changes never update it.
- ⚠️ **Assign every record:** a read-only, non-stored field must get a value
  on every record, even ``0`` or ``False``, or reading it fails with "Compute
  method failed to assign" (a field ``default`` doesn't help). An editable
  non-stored one falls back to ``False``. A stored one gets its ``default`` on
  creation, but on later recomputes it silently keeps its previous value.
- 💡 **Loop over self:** ``self`` can hold many records. A list view computes
  all its rows in a single call, hence ``for prop in self``.
- ⚠️ **Non-stored fields can't be searched:** a domain on ``best_price`` fails
  with "Field has no SQL representation because it is not stored". To search,
  sort or group by a computed field, use ``store=True`` (or a ``search=``
  method, for searching only).
- ⚠️ **Inverses run on save:** in the form, changing ``validity`` updates
  ``date_deadline`` at once, because computes run during onchanges. Changing
  ``date_deadline`` only updates ``validity`` on save: onchanges never call
  inverse methods.
- 💡 **Live inverse:** an onchange calling the inverse updates ``validity``
  while editing; the inverse still runs on save. See
  ``_onchange_date_deadline`` in `models/estate_property_offer.py
  <models/estate_property_offer.py>`__; standard does the same, e.g. for
  ``service_policy`` on products in ``sale_timesheet``.
- ⚠️ **Editable without inverse:** a non-stored computed field with
  ``readonly=False`` keeps a written value only in the cache, so it's lost at
  the next request. Give it an ``inverse`` to save it elsewhere.
- ⚠️ **Raw SQL bypasses the cache:** after ``env.cr.execute('UPDATE ...')``,
  records keep their cached values until the transaction ends or
  ``env.invalidate_all()`` is called.
- ⚠️ **ORM writes are buffered:** a raw ``SELECT`` doesn't see an ORM write
  (``prop.state = 'sold'``) until it's flushed: by a ``search()`` on that
  field, at the end of the request, or with ``env.flush_all()``. Flush before
  raw SQL that reads ORM-written data.

Dates and datetimes
===================

- A ``fields.Date`` field holds a Python ``datetime.date``.
- A ``fields.Datetime`` field, such as ``create_date``, holds a
  ``datetime.datetime`` in UTC.
- A ``Date`` field also accepts a Python ``datetime`` (``datetime.now()``) or
  a string (``'2027-01-31 23:30:00'``) and keeps only the date.
- ``relativedelta`` handles months: ``date(2027, 1, 31) +
  relativedelta(months=1)`` is February 28. A date stays a date unless hours
  or smaller units are added (see below).
  ``fields.Date.add(d, days=7)`` is ``d + relativedelta(days=7)``.
- ``date - date`` gives a ``timedelta``: ``(deadline - start).days`` counts
  days, as in the offer's inverse.

Tips & Warnings
---------------

- ⚠️ **Timezone ignored:** a ``datetime`` assigned to a ``Date`` field keeps
  its calendar date as written; any ``tzinfo`` is ignored, nothing is
  converted. 00:30 on February 1 in Brussels (``+01:00``) is stored as
  February 1, though it's still January 31 in UTC. A naive UTC value such as
  ``fields.Datetime.now()`` keeps its UTC date: at 00:30 in Brussels, the
  previous day. ``fields.Date.context_today(self)`` gives the user's date.
- ⚠️ **Hours turn a date into a datetime:** ``date + relativedelta(hours=2)``
  is a ``datetime``, while ``date + timedelta(hours=30)`` stays a ``date`` and
  only counts whole days.
- ⚠️ **relativedelta isn't a day count:** ``relativedelta(d2, d1).days`` is
  what's left after whole months: e.g. 40 days from January 1 give
  ``months=1, days=9``. Use ``(d2 - d1).days``.
- ⚠️ **No mixing:** ``datetime - date`` and ``datetime < date`` raise a
  ``TypeError``, and ``date == datetime`` is always ``False``, silently.
  Convert with ``.date()`` first, as in
  ``(offer.create_date or fields.Datetime.now()).date()``.

Buttons and errors
==================

``type="object"`` buttons call a public method on the record, such as
``action_sold`` in `models/estate_property.py
<models/estate_property.py>`__; ``type="action"`` buttons open an action,
referenced with ``%(xml_id)d``. That reference is replaced by the action's
database id when the file loads, so the action must be defined before the
button: earlier in the same file or in an earlier file.

- An error rolls back the whole call: when ``action_accept`` runs on two
  offers of the same property, the second one fails and the first one's
  acceptance is undone too.
- ``UserError`` and its subclasses (``ValidationError``, ``AccessError``,
  ``MissingError``) show their message to the user in a dialog.
- A returned dict is run as an action by the web client, e.g. to open
  another view; anything else reloads the form. Return ``True`` rather than
  nothing: the (deprecated) XML-RPC API can't send ``None`` back, so the
  caller gets an error although the change was saved.

Tips & Warnings
---------------

- ⚠️ **No f-strings in messages:** ``self.env._(f"Offer {name} refused")``
  can't be translated, since translations are looked up by the literal text.
  Pass the values as arguments: ``self.env._("Offer %s refused", name)``.

Translations
============

`i18n/estate.pot <i18n/estate.pot>`__ lists the module's translatable terms
and `i18n/es.po <i18n/es.po>`__ their Spanish translations. Labels, selection
values, menus, views and constraint messages are copied to the database when
the module loads; messages from Python code (``self.env._(...)``) are read
from the ``.po`` files when used.

- 💡 **Generate the files with Odoo:** export them from Settings >
  Translations > Import / Export (developer mode), or with
  ``odoo-bin i18n export -c <config> estate -l pot es``, which writes both
  files into ``i18n/``. Odoo sorts the entries, wraps the lines and keeps the
  existing translations, so the next export only shows real changes.
- ⚠️ **In-place export loses code translations:** the command above empties
  ``es.po`` before reading it, and messages from Python code are translated
  only in that file, so they come out untranslated. Export the language to
  another file (``-l es -o /tmp/es.po``) and move it to ``i18n/es.po``.
- ⚠️ **Start from the customer's database:** if it has more translations than
  the code, or translations changed in the UI, export from that database and
  commit the result first, then add your own translations on top.
- 💡 **One file for all variants:** a language like Spanish has regional
  variants (``es_ES``, ``es_MX``, ``es_AR``...). For ``es_MX``, Odoo loads
  ``es.po``, then ``es_419.po`` (Latin America: 419 is the UN M.49 region code
  used in language tags), then ``es_MX.po``, each one overriding the previous.
  A single ``es.po`` covers all of them; add a regional file only for the
  terms that differ.
