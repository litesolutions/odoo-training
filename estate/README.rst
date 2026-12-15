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
