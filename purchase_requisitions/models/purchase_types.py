from odoo import _, api, models, fields
from odoo.exceptions import ValidationError, UserError

class PurchaseType(models.Model):

    _name = 'purchase.type'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Requisition Purchase Types'

    name = fields.Char(string='Purchase Type', required=True, unique=True, copy=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    prefix = fields.Char(string='PR Prefix')
    sequence_id = fields.Many2one('ir.sequence', string='Sequence', copy=False)
    approval_line_ids = fields.One2many(
        'purchase.type.approval',
        'purchase_type_id'
    )
    note = fields.Html(string='Note')

    # Copy Function
    def copy(self, default=None):
        default = dict(default or {})
        default['name'] = self.name + " (Copy)"
        return super().copy(default)
