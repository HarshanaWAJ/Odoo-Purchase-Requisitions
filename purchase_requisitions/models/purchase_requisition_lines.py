from odoo import _, api, models, fields

class PurchaseRequisitionLine(models.Model):

    _name = 'purchase.requisition.line'
    _description = 'Purchase Requisition Line'

    requisition_id = fields.Many2one(
        "purchase.requisition",
        required=True,
        ondelete="cascade"
    )

    product_id = fields.Many2one('product.product', string='Product', required=True)
    product_template_id = fields.Many2one(
        'product.template',
        string='Product Template',
        related='product_id.product_tmpl_id',
        store=True,
    )
    quantity = fields.Float(string='Quantity')
    uom_id = fields.Many2one('uom.uom', string='UoM', required=True)
    unit_cost = fields.Float(string='Unit Cost', required=True)
    tax_ids = fields.Many2many('account.tax', string='Taxes')
    untaxed_subtotal = fields.Float(string='Subtotal without Tax', compute='_compute_subtotals',)
    taxed_subtotal = fields.Float(string='Subtotal with Tax', compute='_compute_subtotals',)
    vendor = fields.Many2one('res.partner', string='Vendor')

    # UOM, Vendors and Taxes Auto Select
    @api.onchange('product_id')
    def _onchange_product_id(self):
        for line in self:
            product = line.product_id

            if not product:
                line.uom_id = False
                line.tax_ids = [(5, 0, 0)]
                line.vendor = False
                line.unit_cost = 0.0
                continue

            # UoM
            line.uom_id = product.uom_id

            # Taxes
            line.tax_ids = product.supplier_taxes_id

            # Default cost
            line.unit_cost = product.standard_price

            # First vendor from vendor list (supports variant specific sellers)
            seller = product.seller_ids[:1]

            if seller:
                line.vendor = seller.partner_id
                line.unit_cost = seller.price
            else:
                line.vendor = False

    # Subtotals Calculations
    @api.depends('quantity', 'unit_cost', 'tax_ids')
    def _compute_subtotals(self):
        for line in self:
            price = line.quantity * line.unit_cost

            # No taxes
            line.untaxed_subtotal = price

            # Apply taxes properly using Odoo tax engine
            if line.tax_ids:
                taxes = line.tax_ids.compute_all(
                    price_unit=line.unit_cost,
                    quantity=line.quantity,
                    product=line.product_id,
                    partner=line.vendor,
                )

                line.taxed_subtotal = taxes.get('total_included', price)
            else:
                line.taxed_subtotal = price
