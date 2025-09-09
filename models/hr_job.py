from odoo import models, fields, api
import requests
from odoo.exceptions import UserError, ValidationError
from lxml import etree

class JobSector(models.Model):
    _name = 'job.sector'
    _description = 'Job Sectors'

    name = fields.Char('Sector Name', required=True)

class JobCountry(models.Model):
    _name = 'job.country'
    _description = 'Job Countires'
    name = fields.Char('Country name', required=True)
    region_ids = fields.One2many(
        'job.region',  # related model
        'country_id',  # field in job.region linking back to the country
        string="Regions"
    )

    _sql_constraints = [
        ('name_unique', 'unique(name)', 'The Country Name must be unique!')
    ]

class JobRegion(models.Model):
    _name = 'job.region'
    _description = 'Job Regions'

    name = fields.Char('Region name', required=True)
    country_id = fields.Many2one(
        'job.country',
        string="Country",
        ondelete="cascade",
        required=True
    )

    _sql_constraints = [
        ('name_unique', 'unique(name)', 'The Region Name must be unique!')
    ]

class ExternalApiData(models.Model):
    _name = 'external.api.data'
    _description = 'Model to store API Data'

    name = fields.Char("Name")
    external_id = fields.Char("External ID")


class HrJob(models.Model):
    _inherit = 'hr.job'

    # Define your new field here
    category = fields.Selection(
        [
            ('fulltime', 'Full time Job'),
            ('contractor', 'Contractor'),
            ('call-to-action', 'Call to Action'),
        ],
        default='fulltime',
        string='Category',
        help="This is a custom field added to the hr.job model"
    )

    sector_ids = fields.Many2many('job.sector', string='Sectors')

    tag_ids = fields.Many2many('hr.recruitment.tag', string="Tags")

    # Call Category
    call_category = fields.Selection(
        [
            ('internal','Internal ASIGMA Opportunity'),
            ('external', 'External Opportunity')
        ],
        default='internal',
        string='Category of the Opportunity'
    )

    #External Application link
    job_link = fields.Char(string="job link", help="Enter opportunity link for external opportunity")

    requirements = fields.Html(string='Eligibility Criteria')
    deadline = fields.Datetime(string="Application Deadline")
    logo = fields.Image("Logo")
    call_amount = fields.Char(string="The call amount")
    financing_type = fields.Selection(
        [
            ('grant', 'Grant'),
            ('finance', 'Financing'),
        ],
        default='finance',
        string='Financing Type',
        help="This field shows the type of financing"
    )
    region = fields.Many2many('job.regions', string="Regions", help="Select one or more regions the call covers")
    country = fields.Many2many('job.country', string="Countries", help="Select one or more countries the call covers")

    financier_id = fields.Many2many('external.api.data', string="financiers")
    stage_ids = fields.Many2many('hr.recruitment.stage', string="Stages")
    multiple_financiers = fields.Boolean(
        string="Covers multiple Financiers",
        help="If checked, all relevant financiers will be automatically linked based on region, sector, or country."
    )
    

    def write(self, vals):
        # Ensure that when writing (updating) a job, it still has at least one stage
        res = super(HrJob, self).write(vals)
        if not self.stage_ids:
            raise ValidationError("A job must have at least one stage.")
        return res
    
    def unlink(self):
        # Delete all stages linked to the job before deleting the job
        for job in self:
            job.stage_ids.unlink()
        return super(HrJob, self).unlink()
    
    @api.onchange('category', 'tag_ids')
    def _onchange_category(self):
        """
        Apply a domain to filter stages based on the selected category and tags.
        """
        domain = []
        if self.category:
            domain.append(('job_category', '=', self.category))
        if self.tag_ids:
            domain.append(('tag_ids', 'in', self.tag_ids.ids))
        return {
                'domain': {
                    'stage_ids': domain
                }
            }
        
    def name_get(self):
        result = []
        for job in self:
            name = job.name
            if job.category == 'call-to-action':
                name = 'Call to Action: ' + name
            result.append((job.id, name))
        return result
    
    @api.model
    def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
        res = super(HrJob, self).fields_view_get(view_id=view_id, view_type=view_type, toolbar=toolbar, submenu=submenu)
        # Example to get a category (you can modify this logic based on your requirements)
        job_position_string = 'Job Position'  # Default value
        active_job = self.env['hr.job'].search([], limit=1)  # Adjust search logic as needed

        # Check if there's an active job with a category
        if active_job.category == "call-to-action":
            job_position_string = "Call to Action"

        if view_type == 'search':
            doc = etree.XML(res['arch'])
            # Find the field where we want to set the string dynamically
            for field in doc.xpath("//field[@name='name']"):
                field.set('string', job_position_string)
            res['arch'] = etree.tostring(doc, encoding='unicode')
        
        return res
    
    def get_financiers_id (self):
        if self.financing_type == "finance":
            api_url = f"https://financiers.black.asigmagroup.com/api/v1/financier/issho"
            try:
                response = requests.get(api_url)
                if response.status_code == 200:
                    data = response.json()
                    self.env['external.api.data'].search([]).unlink()
                    for item in data:
                        self.env['external.api.data'].create({
                            'name': item['name'],
                            'external_id':item['id']
                        })
                else:
                    raise UserError("Error fetching data from API. Status Code: %s" % response.status_code)
            except Exception as e:
                raise UserError("Error fetching data from API: %s" % str(e))
        else:
            api_url = f"https://dev-partners.black.asigmagroup.com/api/v1/development/partners"
            try:
                response = requests.get(api_url)
                if response.status_code == 200:
                    data = response.json()
                    self.env['external.api.data'].search([]).unlink()
                    for item in data["data"]:
                        self.env['external.api.data'].create({
                            'name': item['name'],
                            'external_id':item['id']
                        })
                else:
                    raise UserError("Error fetching data from API. Status Code: %s" % response.status_code)
            except Exception as e:
                raise UserError("Error fetching data from API: %s" % str(e))
