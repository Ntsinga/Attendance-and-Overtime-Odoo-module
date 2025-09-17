from collections import defaultdict
from datetime import timedelta
from odoo.exceptions import AccessError

from odoo import models, fields, api

class afr_overtime_request(models.Model):
    _name = 'afr.overtime.request'
    _description = 'AFR Overtime Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']  # <-- enables chatter


    employee_id = fields.Many2one('hr.employee', string='Employee')
    date = fields.Date(required=True, tracking=True)
    start_time = fields.Datetime(string='Start Time', required=True)
    end_time = fields.Datetime(string='End Time', required=True)
    duration = fields.Float('Duration',compute="_compute_duration", required=False)
    reason = fields.Char('Reason', required=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('manager_to_approve', 'Manager to Approve'),
        ('hr_to_approve', 'HR to Approve'),
        ('approved', 'Approved'),
        ('denied', 'Denied'),
    ], default='draft', tracking=True)
    approver_ids = fields.Many2many('res.users', string='Approvers')

    @api.onchange('start_time','end_time')
    def _compute_duration(self):
        for rec in self:
            if rec.start_time and rec.end_time:
                rec.duration = (rec.end_time - rec.start_time).total_seconds() / 3600.0
            else:
                rec.duration = 0.0

    two_steps_enabled = fields.Boolean(compute='_compute_two_steps', compute_sudo=True)
    can_manager_approve = fields.Boolean(compute='_compute_can_approve', compute_sudo=True)
    can_hr_approve = fields.Boolean(compute='_compute_can_approve', compute_sudo=True)

    def _raise_if_not(self, cond, msg):
        if not cond:
            raise AccessError(msg)

    def _is_line_manager(self):
        user = self.env.user
        # Your rule here (example: employee's parent’s user)
        return any(r.employee_id.parent_id.user_id == user for r in self)

    def _is_hr(self):
        user = self.env.user
        # Either HR Manager group or company-specific default HR approver
        return (user.has_group('hr.group_hr_manager')
                or any(r.company_id.overtime_hr_user_id == user for r in self))

    def _compute_two_steps(self):
        ICP = self.env['ir.config_parameter'].sudo()
        val = ICP.get_param('afr_attendance.overtime_two_steps', 'True') == 'True'
        for r in self:
            r.two_steps_enabled = val

    def _compute_can_approve(self):
        is_mgr = self._is_line_manager()
        is_hr = self._is_hr()
        for r in self:
            r.can_manager_approve = (r.state == 'manager_to_approve') and is_mgr
            r.can_hr_approve = (r.state == 'hr_to_approve') and is_hr

    # TRANSITIONS
    def action_submit(self):
        for r in self:
            r._raise_if_not(r.state == 'draft', "Only Draft can be submitted.")
            # If two steps OFF, send straight to HR step; else to manager step
            r.state = 'manager_to_approve' if r.two_steps_enabled else 'hr_to_approve'

    def action_manager_approve(self):
        self._raise_if_not(self._is_line_manager(), "Only the line manager can approve this step.")
        for r in self:
            r._raise_if_not(r.state == 'manager_to_approve', "Wrong state.")
            r.state = 'hr_to_approve' if r.two_steps_enabled else 'approved'

    def action_manager_reject(self):
        self._raise_if_not(self._is_line_manager(), "Only the line manager can reject at this step.")
        for r in self:
            r._raise_if_not(r.state == 'manager_to_approve', "Wrong state.")
            r.state = 'rejected'

    def action_hr_approve(self):
        self._raise_if_not(self._is_hr(), "Only HR can approve this step.")
        for r in self:
            r._raise_if_not(r.state == 'hr_to_approve', "Wrong state.")
            r.state = 'approved'

    def action_hr_reject(self):
        self._raise_if_not(self._is_hr(), "Only HR can reject at this step.")
        for r in self:
            r._raise_if_not(r.state == 'hr_to_approve', "Wrong state.")
            r.state = 'rejected'

    @api.model
    def _cron_email_pending_overtime_digest(self):
        ICP = self.env['ir.config_parameter'].sudo()
        days = int(ICP.get_param('afr_attendance.reminder_days_overtime', '2'))
        now = fields.Datetime.now()
        domain = [
            ('state', 'in', ['manager_to_approve', 'hr_to_approve']),
            ('create_date', '<', now - timedelta(days=days)),
        ]
        reqs = self.search(domain)
        if not reqs:
            return

        # group requests per approver user
        per_user = defaultdict(list)
        for r in reqs:
            for u in r.approver_ids:  # assuming Many2many to res.users
                per_user[u.id].append(r)

        tmpl = self.env.ref('afr_hr_attendance_overtime.mail_tmpl_overtime_digest', raise_if_not_found=False)
        if not tmpl:
            return
        for uid, items in per_user.items():
            user = self.env['res.users'].browse(uid)
            try:
                tmpl.with_context(requests=items, days=days).send_mail(user.id, force_send=True)
            except Exception:
                self.env.cr.rollback()

        @api.onchange('employee_id')
        def _onchange_employee_set_approvers(self):

            for rec in self:
                users = []
                emp = rec.employee_id
                if not emp:
                    rec.approver_ids = [(6, 0, [])]
                    continue

                mgr_user = False
                if 'attendance_manager_id' in emp._fields and emp.attendance_manager_id:
                    comodel = emp._fields['attendance_manager_id'].comodel_name
                    if comodel == 'res.users':
                        mgr_user = emp.attendance_manager_id
                    elif comodel == 'hr.employee':
                        mgr_user = emp.attendance_manager_id.user_id
                # Fallbacks if available in your DB
                if not mgr_user and getattr(emp, 'parent_id', False):
                    mgr_user = emp.parent_id.user_id
                if not mgr_user and getattr(emp, 'department_id', False) and emp.department_id.manager_id:
                    mgr_user = emp.department_id.manager_id.user_id
                if mgr_user:
                    users.append(mgr_user.id)

                # --- HR approver ---
                # Prefer a company setting if you add one (recommended):
                #   rec.env.company.overtime_hr_user_id
                hr_user = getattr(rec.env.company, 'overtime_hr_user_id', False)
                if not hr_user:
                    # Fallback to any HR Manager user
                    try:
                        hr_user = rec.env.ref('hr.group_hr_manager').users[:1]
                    except Exception:
                        hr_user = rec.env['res.users']  # empty
                if hr_user:
                    users.append(hr_user.id)

                # Deduplicate, preserve order
                rec.approver_ids = [(6, 0, list(dict.fromkeys([u for u in users if u])))]

