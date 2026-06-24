from odoo import _, api, models, fields
from odoo.exceptions import ValidationError, UserError

class PurchaseTypeApproval(models.Model):

    _name = 'purchase.type.approval'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Purchase Type Approval Hierarchy'

    purchase_type_id = fields.Many2one(
        'purchase.type',
        ondelete='cascade'
    )
    user_id = fields.Many2one('res.users', string="Approver")
    role_id = fields.Many2one(
        'res.groups',
        string="Role"
    )
    min_amount = fields.Float(string="Minimum Amount")

    sequence = fields.Integer(
        default=10
    )