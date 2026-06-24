from odoo import _, api, models, fields

class PurchaseRequisitionApproval(models.Model):

    _name = 'purchase.requisition.approval'
    _description = 'Purchase Requisition Approval'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    sequence = fields.Integer(
        string='Sequence',
        default=1,
    )
    requisition_id = fields.Many2one(
        'purchase.requisition',
        required=True,
        ondelete='cascade'
    )
    user_id = fields.Many2one(
        'res.users',
        required=True,
    )
    state = fields.Selection(
        [
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        default='pending',
    )
    approved_date = fields.Datetime(string='Approved Date')