# -*- coding: utf-8 -*-
{
    "name": "Real Estate",
    "version": "1.0.0",
    "category": "Sales/Real Estate",
    "summary": "Control and manage real estate",
    "description": "Control and manage real estate",
    "author": "Marc Rodríguez",
    "depends": ["base"],
    "data": [
        "security/ir.access.csv",
        "views/estate_property_views.xml",
        "views/estate_property_type_views.xml",
        "views/estate_property_tag_views.xml",
        "views/estate_property_offer_views.xml",
        "views/estate_menus.xml",
    ],
    "demo": [
        "demo/estate_property_demo.xml",
    ],
}
