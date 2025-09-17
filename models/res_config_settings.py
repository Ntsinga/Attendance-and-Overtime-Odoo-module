from odoo import models, fields
import logging
_logger = logging.getLogger(__name__)

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    grace_minutes_late = fields.Integer(default=10, config_parameter='afr_attendance.grace_minutes_late')
    grace_minutes_early_leave = fields.Integer(default=10, config_parameter='afr_attendance.grace_minutes_early_leave')
    max_open_attendance_hours = fields.Integer(default=12, config_parameter='afr_attendance.max_open_attendance_hours')
    reminder_days_overtime = fields.Integer(default=2, config_parameter='afr_attendance.reminder_days_overtime')
    overtime_two_steps = fields.Integer(default=2, config_parameter='afr_attendance.overtime_two_steps')

    _logger.info("Loaded ResConfigSettings V=2025-09-17-1")
