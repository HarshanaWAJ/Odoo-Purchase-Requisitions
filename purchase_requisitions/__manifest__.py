# -*- coding: utf-8 -*-
{
    'name': 'Purchase Requisitions',
    'version': '19.0.1.0.0',
    'category': 'Purchase',
    'summary': 'Pre Aproval for Purchase Requisitions',
    'description': """
                        This module include pre-approval and auto create Purchase Orders for Approved Purchase Requisitions.
                    """,
    'author': 'Janith Harshana',
    'website': 'https://harshanawaj.vercel.app',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'product',
        'uom',
        'account',
        'purchase',
        'sale_management',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/security_rules.xml',
        'views/purchase_types_views.xml',
        'views/purchase_requisition_views.xml',
        'reports/purchase_requisition_report.xml',
        'reports/report_actions.xml',
        'views/menu.xml'
    ],
    'assets': {
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    "images": ["static/description/icon.png"],
}
