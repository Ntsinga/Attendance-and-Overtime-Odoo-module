from odoo import models, fields, api
import requests
from odoo.exceptions import ValidationError

class HrRecruitmentCategory(models.Model):
    _name="hr.recruitment.tag"
    _description="Tags for call to action stages"

    name = fields.Char(string="Tag", required=True)