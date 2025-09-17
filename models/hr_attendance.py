import math
from datetime import timedelta, datetime, time
import pytz
from odoo import models, fields, api
import logging


_logger = logging.getLogger(__name__)

def float_to_time(hours: float) -> time:
    total = int(round(hours * 3600))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    # wrap >24h just in case
    h %= 24
    return time(h, m, s)

class HrAttendance(models.Model):
    _inherit = 'hr.attendance'

    is_late= fields.Boolean('Is Late',compute="_compute_is_late_or_left_early",required=True)
    left_early= fields.Boolean('Left Early',compute="_compute_is_late_or_left_early", required=True)
    open_too_long= fields.Boolean('Open Too Long',compute="_compute_open_too_long", required=True)
    latitude= fields.Float('Latitude', digits=(12,8), required=False)
    longitude= fields.Float('Longitude',  digits=(12,8), required=False)
    location_note= fields.Char('Location Note', required=False)
    minutes_late= fields.Integer('Minutes Late ', required=False)
    early_leave_minutes= fields.Integer('Early Leave Minutes', required=False)
    anomaly_state =fields.Selection(
        [('ok', 'OK'), ('late', 'Late'), ('left early', 'Left Early'),
         ('open', 'Open Too Long'), ('mixed', 'Late & Left Early')],
        compute = '_compute_anomaly_state', store = True
    )

    @api.depends('check_in', 'check_out','employee_id')
    def _compute_is_late_or_left_early(self):
        ICP = self.env['ir.config_parameter'].sudo()
        grace_late = int(ICP.get_param('afr_attendance.grace_minutes_late', 10))
        grace_early = int(ICP.get_param('afr_attendance.grace_minutes_early_leave', 10))

        for rec in self:
            rec.is_late = rec.left_early = False

            if not rec.check_in:
                continue

            calendar = (rec.employee_id.resource_calendar_id
                   or rec.employee_id.company_id.resource_calendar_id)

            expected_time_in = expected_time_out = None
            date_local = fields.Datetime.context_timestamp(rec,rec.check_in).date()
            dayofweek = date_local.weekday()

            if calendar:
                lines = calendar.attendance_ids.filtered(
                    lambda l: int(l.dayofweek) == dayofweek
                    and (not l.date_from or l.date_from.date() <= date_local)
                    and (not l.date_to or l.date_to.date() >= date_local)
                )

                if lines:
                    start_hour = min(lines.mapped('hour_from'))
                    end_hour = max(lines.mapped('hour_to'))

                    # build local datetimes, then convert back to UTC
                    tz = pytz.timezone(rec.employee_id.tz or rec.env.user.tz or 'UTC')
                    expected_in_local = tz.localize(datetime.combine(date_local, float_to_time(start_hour)))
                    expected_out_local = tz.localize(datetime.combine(date_local, float_to_time(end_hour)))
                    expected_time_in = expected_in_local.astimezone(pytz.UTC).replace(tzinfo=None)
                    expected_time_out = expected_out_local.astimezone(pytz.UTC).replace(tzinfo=None)

                    rec.is_late = bool(expected_time_in and rec.check_in > (expected_time_in + timedelta(minutes=grace_late)))
                    rec.left_early = bool(
                        rec.check_out and expected_time_out and rec.check_out < (
                                expected_time_out - timedelta(minutes=grace_early))
                    )
                    if rec.is_late:
                        rec.minutes_late = math.ceil((rec.check_in - (expected_time_in+ timedelta(minutes=grace_late))).total_seconds()/60.0)

                    if rec.left_early:
                        rec.early_leave_minutes = math.ceil((expected_time_out-(timedelta(minutes=grace_late)) - rec.check_out).total_seconds()/60.0)


    def _compute_open_too_long(self):
        ICP = self.env['ir.config_parameter'].sudo()
        max_hours= float(ICP.get_param('afr_attendance.max_open_attendance_hours', 10))
        now = fields.Datetime.now()

        for rec in self:
            too_long = False
            if rec.check_in and not rec.check_out:
                too_long = (now - rec.check_in) > timedelta(hours=max_hours)
            rec.open_too_long = too_long

    def _company_coords(self):
        partner = self.employee_id.company_id.partner_id
        lat = partner.partner_latitude or 0.0
        lon = partner.partner_longitude or 0.0
        return lat, lon

    @classmethod
    def _geoensure(cls, partner):
        if partner and not (partner.partner_latitude and partner.partner_longitude):
            partner.geo_localize()

    def write(self, vals):
        return super().write(vals)

    @api.model_create_multi
    def create(self, vals_list):

        emp_ids = [v['employee_id'] for v in vals_list if v.get('employee_id')]
        emp_map = {e.id: e for e in self.env['hr.employee'].browse(emp_ids)}

        for vals in vals_list:
            if 'latitude' in vals or 'longitude' in vals:
                continue
            emp = emp_map.get(vals.get('employee_id'))
            partner = (emp.company_id.partner_id if emp else self.env.company.partner_id)

            if partner and (partner.partner_latitude is None or partner.partner_longitude is None):
                try:
                    partner.geo_localize()
                except Exception:
                    pass

            # Snapshot once
            vals.setdefault('latitude', partner.partner_latitude or 0.0)
            vals.setdefault('longitude', partner.partner_longitude or 0.0)

        return super().create(vals_list)

    @api.depends('is_late', 'left_early', 'open_too_long')
    def _compute_anomaly_state(self):
        for rec in self:
            if rec.open_too_long:
                rec.anomaly_state = 'open'  # highest severity
            elif rec.is_late and rec.left_early:
                rec.anomaly_state = 'mixed'
            elif rec.is_late:
                rec.anomaly_state = 'late'
            elif rec.left_early:
                rec.anomaly_state = 'left early'
            else:
                rec.anomaly_state = 'ok'

    @api.model
    def _cron_email_open_attendance(self):
        ICP = self.env['ir.config_parameter'].sudo()
        hours = float(ICP.get_param('afr_attendance.max_open_attendance_hours', '8'))
        now = fields.Datetime.now()
        domain = [
            ('check_out', '=', False),
            ('check_in', '<', now - timedelta(hours=hours)),
        ]
        to_remind = self.search(domain)
        tmpl = self.env.ref('afr_hr_attendance_overtime.mail_tmpl_open_attendance_reminder', raise_if_not_found=False)
        if not tmpl:
            return
        for att in to_remind:
            try:
                tmpl.send_mail(att.id, force_send=True)
            except Exception:
                # don't crash cron if one email fails
                self.env.cr.rollback()

