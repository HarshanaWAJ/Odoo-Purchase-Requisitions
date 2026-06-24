from odoo import _, api, models, fields
from odoo.exceptions import ValidationError, UserError

class PurchaseRequisition(models.Model):

    _name = 'purchase.requisition'
    _description = 'Purchase Requisition'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Requisition Number',
        required=True,
        unique=True,
        default=lambda self: _("New")
    )
    requester_id = fields.Many2one(
        'res.users',
        string='Requested By',
        readonly=True,
        default=lambda self: self.env.user,
        tracking=True
    )
    requested_date = fields.Date(
        string='Requested Date',
        required=True,
        default=fields.Date.context_today,
        tracking=True
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        readonly=True,
        default=lambda self: self.env.company,
        tracking=True
    )
    currency_id = fields.Many2one(
        "res.currency",
        related="company_id.currency_id",
        store=True,
    )
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('submitted', 'Submitted'),
            ('waiting', 'Waiting'),
            ('approved', 'Approved'),
            ('cancelled', 'Cancelled'),
            ('done', 'Done'),
        ],
        default='draft',
        tracking=True,
    )
    purchase_type_id = fields.Many2one(
        'purchase.type',
        string='Purchase Type',
        required=True,
        tracking=True
    )
    line_ids = fields.One2many(
        "purchase.requisition.line",
        "requisition_id",
        string="Requisition Lines",
    )
    amount_total = fields.Monetary(
        string="Total Amount",
        compute="_compute_amount_total",
        store=True,
    )
    tax_amount = fields.Monetary(
        string="Tax Amount",
        compute='_compute_tax_amount',
        store=True,
    )
    untaxed_amount = fields.Monetary(
        string="Untaxed Amount",
        compute='_compute_untaxed_amount',
        store=True,
    )
    notes = fields.Html(string='Note')


    @api.depends('line_ids.untaxed_subtotal')
    def _compute_untaxed_amount(self):
        for rec in self:
            rec.untaxed_amount = sum(rec.line_ids.mapped('untaxed_subtotal'))

    @api.depends('line_ids.taxed_subtotal')
    def _compute_amount_total(self):
        for rec in self:
            rec.amount_total = sum(rec.line_ids.mapped('taxed_subtotal'))

    @api.depends('line_ids.untaxed_subtotal', 'line_ids.taxed_subtotal')
    def _compute_tax_amount(self):
        for rec in self:
            total_untaxed = sum(rec.line_ids.mapped('untaxed_subtotal'))
            total_taxed = sum(rec.line_ids.mapped('taxed_subtotal'))

            rec.tax_amount = total_taxed - total_untaxed

    """
        Create Model with Purchase Type Prefix and Sequence
    """

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                purchase_type = self.env['purchase.type'].browse(
                    vals.get('purchase_type_id')
                )
                if not purchase_type.sequence_id:
                    raise ValidationError(_('Please configure sequence.'))
                if purchase_type.prefix:
                    seq = purchase_type.sequence_id
                    number = str(seq.number_next_actual).zfill(seq.padding)
                    seq.next_by_id()
                    vals['name'] = f"{purchase_type.prefix}{number}"
                else:
                    vals['name'] = purchase_type.sequence_id.next_by_id()
        return super().create(vals_list)

    """
        Approval Logics
    """
    approval_line_ids = fields.One2many(
        'purchase.requisition.approval',
        'requisition_id',
        string='Approvals'
    )
    current_approver_id = fields.Many2one(
        'res.users',
        string='Current Approver'
    )
    is_current_approver = fields.Boolean(
        compute='_compute_is_current_approver'
    )

    def _compute_is_current_approver(self):
        for rec in self:
            rec.is_current_approver = (rec.current_approver_id == self.env.user)


    def action_submit(self):
        for rec in self:

            rec.approval_line_ids.unlink()

            rules = rec.purchase_type_id.approval_line_ids.filtered(
                lambda r: rec.amount_total >= r.min_amount
            ).sorted('min_amount')

            sequence = 1

            for rule in rules:

                approver = rule.user_id

                if not approver and rule.role_id:
                    approver = self.env['res.users'].search([
                        ('groups_id', 'in', rule.role_id.id)
                    ], limit=1)

                if not approver:
                    continue

                self.env['purchase.requisition.approval'].create({
                    'requisition_id': rec.id,
                    'user_id': approver.id,
                    'sequence': sequence,
                })

                sequence += 1

            first_step = rec.approval_line_ids.sorted('sequence')[:1]

            rec.current_approver_id = first_step.user_id.id
            rec.state = 'waiting'
            
            if rec.current_approver_id:
                rec.activity_schedule(
                    'mail.mail_activity_data_todo',
                    user_id=rec.current_approver_id.id,
                    note=_('Please approve purchase requisition %s') % rec.name
                )


    def action_approve(self):

        self.ensure_one()

        line = self.approval_line_ids.filtered(
            lambda l:
            l.user_id == self.env.user and
            l.state == 'pending'
        )[:1]

        if not line:
            raise UserError(_("You are not the current approver."))

        line.write({
            'state': 'approved',
            'approved_date': fields.Datetime.now()
        })

        next_line = self.approval_line_ids.filtered(
            lambda l: l.state == 'pending'
        ).sorted('sequence')[:1]

        # Mark activity done
        activities = self.env['mail.activity'].search([
            ('res_model', '=', self._name),
            ('res_id', '=', self.id),
            ('user_id', '=', self.env.user.id)
        ])
        if activities:
            activities.action_done()

        self.message_post(body=_("Approved by %s") % self.env.user.name)

        if next_line:
            self.current_approver_id = next_line.user_id.id
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=self.current_approver_id.id,
                note=_('Please approve purchase requisition %s') % self.name
            )
        else:
            self.state = 'approved'
            self.current_approver_id = False

    def action_reject(self):

        self.ensure_one()

        line = self.approval_line_ids.filtered(
            lambda l:
            l.user_id == self.env.user and
            l.state == 'pending'
        )[:1]

        if not line:
            raise UserError(_("You are not the current approver."))

        line.state = 'rejected'
        self.state = 'cancelled'

        # Mark activity done
        activities = self.env['mail.activity'].search([
            ('res_model', '=', self._name),
            ('res_id', '=', self.id),
            ('user_id', '=', self.env.user.id)
        ])
        if activities:
            activities.action_done()

        self.message_post(body=_("Rejected by %s") % self.env.user.name)

    def action_cancel(self):
        for rec in self:
            rec.state = 'cancelled'
            activities = self.env['mail.activity'].search([
                ('res_model', '=', rec._name),
                ('res_id', '=', rec.id)
            ])
            if activities:
                activities.unlink()
            rec.message_post(body=_("Requisition cancelled."))

    """
        Purchase Order Creation and Odoo Standard Workflow
    """
    purchase_order_ids = fields.One2many(
        'purchase.order',
        'requisition_id',
        string='Purchase Orders'
    )

    purchase_order_count = fields.Integer(
        string='PO Count',
        compute='_compute_purchase_order_count'
    )

    @api.depends('purchase_order_ids')
    def _compute_purchase_order_count(self):
        for rec in self:
            rec.purchase_order_count = len(rec.purchase_order_ids)

    def action_create_purchase_order(self):
        PurchaseOrder = self.env['purchase.order']
        PurchaseOrderLine = self.env['purchase.order.line']

        for rec in self:

            # Must be approved
            if rec.state != 'approved':
                raise UserError(_("Purchase Order can only be created from Approved Requisitions."))

            if not rec.line_ids:
                raise UserError(_("No requisition lines found."))

            # Group lines by vendor
            vendor_map = {}

            for line in rec.line_ids:

                # FIX: your field is 'vendor'
                if not line.vendor:
                    raise UserError(_("Vendor is missing in one of the requisition lines."))

                vendor_map.setdefault(line.vendor, []).append(line)

            created_pos = []

            for vendor, lines in vendor_map.items():

                # Reuse draft RFQ if exists
                po = PurchaseOrder.search([
                    ('partner_id', '=', vendor.id),
                    ('state', '=', 'draft'),
                    ('company_id', '=', rec.company_id.id),
                ], limit=1)

                if not po:
                    po = PurchaseOrder.create({
                        'partner_id': vendor.id,
                        'origin': rec.name,
                        'company_id': rec.company_id.id,
                        'currency_id': rec.currency_id.id,
                        'requisition_id': rec.id,
                    })

                # Create PO lines (NO MERGING OF PRODUCTS)
                for line in lines:
                    PurchaseOrderLine.create({
                        'order_id': po.id,
                        'product_id': line.product_id.id,
                        'name': line.product_id.display_name,
                        'product_qty': line.quantity,
                        'price_unit': line.unit_cost,
                        'product_uom_id': (
                            line.uom_id.id
                            if line.uom_id
                            else line.product_id.uom_po_id.id
                        ),
                        'date_planned': fields.Datetime.now(),
                        'tax_ids': [(6, 0, line.tax_ids.ids)],
                    })

                created_pos.append(po.id)
                self.state = 'done'

            # Open created Purchase Orders
            return {
                'type': 'ir.actions.act_window',
                'name': 'Purchase Orders',
                'res_model': 'purchase.order',
                'view_mode': 'list,form',
                'domain': [('id', 'in', created_pos)],
            }

    def action_view_purchase_orders(self):
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'name': 'Purchase Orders',
            'res_model': 'purchase.order',
            'view_mode': 'list,form',
            'domain': [('requisition_id', '=', self.id)],
            'context': {
                'default_requisition_id': self.id
            }
        }