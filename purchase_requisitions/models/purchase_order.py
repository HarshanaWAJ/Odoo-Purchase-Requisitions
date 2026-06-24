from odoo import _, models, api, fields

class PurchaseOrder(models.Model):

    _inherit = 'purchase.order'

    requisition_id = fields.Many2one(
        'purchase.requisition',
        string="Purchase Requisition",
        ondelete='set null'
    )

