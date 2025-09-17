from odoo import fields, models
import logging
_logger = logging.getLogger(__name__)

class ResCompany(models.Model):
    _inherit = 'res.company'

    overtime_hr_user_id = fields.Many2one('res.users', string='Default HR Approver')


_logger.info("Loaded afr_hr_attendance_overtime.models.res_company")
