{
    'name': "Real Estate",
    'author': "Odoo Training",
    'depends': ['base'],
    'data': [
        'security/ir.access.csv',
        'data/ir_default_data.xml',
        'views/estate_property_views.xml',
        'views/estate_menus.xml',
    ],
    'application': True,
    'license': 'LGPL-3',
}
