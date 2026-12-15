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
