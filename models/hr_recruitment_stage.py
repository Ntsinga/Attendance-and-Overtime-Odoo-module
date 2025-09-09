from odoo import models, fields, api
import requests
from odoo.exceptions import UserError


class ExternalApiData(models.Model):
    _name = 'external.api.data'
    _description = 'Model to store API Data'

    name = fields.Char("Name")
    external_id = fields.Char("External ID")


class HrRecruitmentStages(models.Model):
    _inherit = 'hr.recruitment.stage'

    # Define your new field here
    job_id = fields.Many2one(
        'hr.job',
        string='Job',
        help="The job to which this stage is linked.",
        ondelete='cascade'
    )

    job_category = fields.Selection([
        ('fulltime', 'Full time Job'),
        ('contractor', 'Contractor'),
        ('call-to-action', 'Call to Action')
    ], string="Job Category", default='fulltime')

    tag_ids = fields.Many2many('hr.recruitment.tag', string="Tags")

