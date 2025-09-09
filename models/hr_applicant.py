from odoo import api, models, fields
from odoo.exceptions import UserError, ValidationError
import requests, logging

_logger = logging.getLogger(__name__)

class Country(models.Model):
    _name = 'countries'
    _description = 'Countries'

    name = fields.Char('Country name', required=True)

    applicant_id = fields.Many2one('hr.applicant', string='Applicant', required=True, ondelete='cascade')

    region_ids = fields.Many2many('regions', 'country_region_rel', 'country_id', 'region_id', string="Regions")

    districts_ids = fields.Many2many('districts', 'country_district_rel', 'country_id', 'district_id', string="Districts", required=True)

    _sql_constraints = [
        ('name_applicant_unique', 'unique(name, applicant_id)', 'The Country Name must be unique for each applicant!')
    ]

class Region(models.Model):
    _name = 'regions'
    _description = 'regions'

    name = fields.Char('Region name', required=True)

    country_ids = fields.Many2many('countries', 'country_region_rel', 'region_id', 'country_id', string="Countries")

    _sql_constraints = [
        ('name_unique', 'unique(name)', 'The Region Name must be unique!')
    ]

class District(models.Model):
    _name = 'districts'
    _description = 'districts'

    name = fields.Char('District name', required=True)

    country_ids = fields.Many2many('countries', 'country_district_rel', 'district_id', 'country_id', string="Countries")

    _sql_constraints = [
        ('name_unique', 'unique(name)', 'The District name must be unique!')
    ]

class HrApplicant(models.Model):
    _inherit = 'hr.applicant'

    job_category = fields.Selection(
        related='job_id.category', 
        string='Job Category', 
        store=True, required=False
    )

    job_financing_type = fields.Selection(
        [
            ('grant', 'Grant'),
            ('finance', 'Financing'),
        ],
        default='finance',
        string='Financing Type',
        help="This field shows the type of financing", required=False
    )

    # Applicant Language
    lang_id  = fields.Many2one('google.translate.language', string="Preferred Language")

    #fields from the EOI
    alternate_contact_name = fields.Char("Alternate contact name")
    alternate_contact_phone_number = fields.Char("Alternate contact number")
    alternate_contact_email = fields.Char("Alternate contact email")
    company_legally_registered = fields.Selection(
        [
            ('yes','Company registered'),
            ('no', 'Company not registered')
        ],
        default='no',
        string='Is company legally registered', required=False
    )
    years_in_operation = fields.Integer(string='Years of operation')
    auditted_financial_statement = fields.Selection(
        [
            ('yes','I have auditted statements'),
            ('no', "I don't have audiited statements")
        ],
        default='no',
        string='Auditted Financial Statement', required=False
    )
    district = fields.Many2many('districts', string="Districts", help="Select one or more districts", required=False)
    products_and_services = fields.Text(string="Products and services", required=False)
    investment_ask = fields.Selection(
        [
            ('working','Working capital'),
            ('expenditure','Capital Expenditure'),
            ('both', 'Both')
        ],
        default = 'working',
        string='Investment needs'
    )
    service_required = fields.Selection(
        [
            ('bds','Business Development Services'),
            ('frs','Fund Raising Support'),
            ('both', 'Both')
        ],
        default = 'bds',
        string='Services required from Asigma'
    )
    required_documentation = fields.Selection(
        [
            ('yes', 'I have required documentation'),
            ('no', "I don't have all required documentation")
        ],
        default = "no",
        string="Required documentation", required=False
    )

    sector_ids = fields.Many2many('job.sector', string='Sectors', required=False)
    year_of_incorporation = fields.Integer(string='Year of Incorporation', required=False)
    number_of_employees = fields.Integer(string='Number of Employees', required=False)
    number_of_female_employees = fields.Integer(string='Number of Female Employees', required=False)
    region = fields.Many2many('regions', string="Regions", help="Select one or more regions the call covers", required=False)
    country_ids = fields.One2many('countries', 'applicant_id', string='Countries')
    stage_ids = fields.Many2many('hr.recruitment.stage', related='job_id.stage_ids', string='Job Stages')
    owner_gender = fields.Selection(
        [
            ('male','Male owned company'),
            ('female','Female owned company')
        ],
        default = 'male',
        string="Gender of the Company owner"
    )
    age_range = fields.Selection([
        ('under_18', 'Under 18'),
        ('18_24', '18 - 24'),
        ('25_34', '25 - 34'),
        ('35_44', '35 - 44'),
        ('45_54', '45 - 54'),
        ('55_64', '55 - 64'),
        ('65_plus', '65+')
    ], string='Age Range', default="25_34")
    
    # Data for normal job applications
    cgpa = fields.Float(string="Cumulative Grade Point Average", required=False)
    display_cgpa = fields.Float(
        string="Display CGPA", 
        compute='_compute_display_cgpa',
        inverse='_inverse_display_cgpa', 
        required=False
        )
    degree = fields.Char("degree", required=False)
    display_degree = fields.Char(
        string="Display degree", 
        compute='_compute_display_degree',
        inverse='_inverse_display_degree', 
        required=False
        )
    high_school = fields.Char("High School Attended", required=False)
    display_high_school = fields.Char(
        string="Display High School", 
        compute='_compute_display_high_school',
        inverse='_inverse_display_high_school', 
        required=False
    )
    hsc_points = fields.Integer(string='High school points', required=False)
    display_hsc_points = fields.Integer(
        string="Display High School Points", 
        compute='_compute_display_hsc_points',
        inverse='_inverse_display_hsc_points', 
        required=False
    )
    graduation = fields.Integer(string='Year of Graduation', required=False)
    display_graduation = fields.Integer(
        string="Display Year of Graduation", 
        compute='_compute_display_graduation',
        inverse='_inverse_display_graduation', 
        required=False
    )
    university = fields.Char('University Attended')
    display_university = fields.Char(
        string="Display University", 
        compute='_compute_display_university',
        inverse='_inverse_display_university', 
        required=False
    )
    experince = fields.Integer(string='Working Experince', required=False)
                
    @api.depends('x_cgpa', 'cgpa')
    def _compute_display_cgpa(self):
        for record in self:
           record.display_cgpa = record.x_cgpa if record.x_cgpa else record.cgpa
    
    @api.depends('x_degree', 'degree')
    def _compute_display_degree(self):
        for record in self:
           record.display_degree = record.x_degree if record.x_degree else record.degree

    @api.depends('x_high_school_category', 'high_school')
    def _compute_display_high_school(self):
        for record in self:
           record.display_high_school = record.x_high_school_category if record.x_high_school_category else record.high_school

    @api.depends('x_hsc_points', 'hsc_points')
    def _compute_display_hsc_points(self):
        for record in self:
           record.display_hsc_points = record.x_hsc_points if record.x_hsc_points else record.hsc_points

    @api.depends('x_studio_char_field_tYG12', 'graduation')
    def _compute_display_graduation(self):
        for record in self:
           record.display_graduation = record.x_studio_char_field_tYG12 if record.x_studio_char_field_tYG12 else record.graduation

    @api.depends('x_university', 'university')
    def _compute_display_university(self):
        for record in self:
           record.display_university = record.x_university if record.x_university else record.university

    def _inverse_display_degree(self):
        for record in self:
            record.degree = record.display_degree

    def _inverse_display_cgpa(self):
        for record in self:
            record.cgpa = record.display_cgpa

    def _inverse_display_high_school(self):
        for record in self:
            record.high_school = record.display_high_school

    def _inverse_display_hsc_points(self):
        for record in self:
            record.hsc_points = record.display_hsc_points

    def _inverse_display_graduation(self):
        for record in self:
            record.graduation = record.display_graduation

    def _inverse_display_university(self):
        for record in self:
            record.university = record.display_university

    @api.model
    def create(self, vals):
        # Set cgpa to the value of display_cgpa if display_cgpa is provided
        if 'display_cgpa' in vals:
            vals['cgpa'] = vals['display_cgpa']
        if 'display_degree' in vals:
            vals['degree'] = vals['display_degree']
        if 'display_high_school' in vals:
            vals['high_school'] = vals['display_high_school']
        if 'display_hsc_points' in vals:
            vals['hsc_points'] = vals['display_hsc_points']
        if 'display_graduation' in vals:
            vals['graduation'] = vals['display_graduation']
        if 'display_university' in vals:
            vals['university'] = vals['display_university']
        value_map = {
            '18': '18_24',
            '25': '25_34',
            '35': '35_44',
            '45': '45_54',
            '55': '55_64',
            '65+': '65_plus',
            '18_24': '18_24',
            '25_34': '25_34',
            '35_44': '35_44',
            '45_54': '45_54',
            '55_64': '55_64',
            '65_plus': '65_plus',
        }
        if 'age_range' in vals:
            age_value = str(vals['age_range'])  # Ensure it's a string
            if age_value in value_map:
                vals['age_range'] = value_map[age_value]
            else:
                raise ValueError(f"Invalid age range: {vals['age_range']}")
        if 'partner_mobile' in vals:
            vals['partner_phone'] = vals['partner_mobile']
        return super(HrApplicant, self).create(vals)

    def write(self, vals):
        # Update cgpa to the value of display_cgpa if display_cgpa is provided
        if 'display_cgpa' in vals:
            vals['cgpa'] = vals['display_cgpa']
        if 'display_degree' in vals:
            vals['degree'] = vals['display_degree']
        if 'display_high_school' in vals:
            vals['high_school'] = vals['display_high_school']
        if 'display_hsc_points' in vals:
            vals['hsc_points'] = vals['display_hsc_points']
        if 'display_graduation' in vals:
            vals['graduation'] = vals['display_graduation']
        if 'display_university' in vals:
            vals['university'] = vals['display_university']
        old_stage_id = self.stage_id.id if 'stage_id' in vals else False
        # Call the original write method to save changes
        res = super(HrApplicant, self).write(vals)

        #detect stage change
        if 'stage_id' in vals and old_stage_id != vals['stage_id']:
            new_stage = self.env['hr.recruitment.stage'].browse(vals['stage_id'])
            old_stage = self.env['hr.recruitment.stage'].browse(old_stage_id)
            
            # Notify your external Python service
            for applicant in self:
                if new_stage.name in [
                    "Onboarding: Client Feedback",
                    "Onboarding: Finalised Agreement",
                    "BDS: Closeout Report",
                    "Fundraising: Internal Review",
                    "Fundraising: Case Finalisation",
                    "Fundraising: Investor Matching",
                    "Fundraising: Deal Support"
                ]:
                    self._notify_python_service(applicant, old_stage, new_stage)

        # Check if stage_id needs to trigger job and stage change
        # for applicant in self:
        #     current_stage_id = self.env['hr.recruitment.stage'].sudo().search([('name', 'ilike', 'BDS: Closeout Report')], limit=1)

        #     if 'stage_id' in vals and vals["stage_id"] == current_stage_id.id:
        #         target_job = self.env['hr.job'].sudo().search([('name', 'ilike', 'Fundraising Call')], limit=1)
        #         target_stage = self.env['hr.recruitment.stage'].sudo().search([('name', 'ilike', 'Fundraising: Data Review')], limit=1)

        #         if target_job and target_stage:
        #             applicant.write({
        #                 'job_id': target_job.id,
        #                 'stage_id': target_stage.id
        #             })

        return res
    
    def message_new(self, msg_dict, custom_values=None):
        """Intercept new incoming emails and translate content to English."""
        if msg_dict.get('subject'):
            if msg_dict.get('subject').lower().startswith("re:"):
                subject_text = msg_dict['subject'][3:].strip()
                msg_dict['subject'] = self._translate_text(subject_text, 'en')
        if msg_dict.get('body'):
            msg_dict['body'] = self._translate_text(msg_dict.get('body'), 'en', 'html')
        return super(HrApplicant, self).message_new(msg_dict, custom_values=custom_values)

    def message_update(self, msg_dict, update_vals=None):
        """Intercept updates for incoming emails (replies) and translate content to English."""
        source_lang = self.lang_id.code if self.lang_id else None
        if msg_dict.get('subject'):
            if msg_dict.get('subject').lower().startswith("re:"):
                subject_text = msg_dict['subject'][3:].strip()
                msg_dict['subject'] = self._translate_text(subject_text, 'en', source_lang=source_lang)
        if msg_dict.get('body'):
            msg_dict['body'] = self._translate_text(msg_dict.get('body'), 'en', source_lang=source_lang, format='html')
        return super(HrApplicant, self).message_update(msg_dict, update_vals=update_vals)

    def _translate_text(self, text, target_lang, source_lang=None, format='text'):
        """
        Calls Google Cloud Translate to translate the given text.
        """
        # Retrieve the API key from system parameters
        api_key = self.env['ir.config_parameter'].sudo().get_param('google_translate.api_key')
        if not api_key:
            _logger.error("Google Translate API key is not configured.")
            return text

        url = "https://translation.googleapis.com/language/translate/v2"
        params = {
            'q': text,
            'target': target_lang,
            'format': format,
            'key': api_key,
        }
        if source_lang:
            params['source'] = source_lang
        try:
            response = requests.post(url, data=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                translations = data.get('data', {}).get('translations', [])
                if translations:
                    return translations[0].get('translatedText', text)
            else:
                _logger.error("Google Translate API error %s: %s", response.status_code, response.text)
        except Exception as e:
            _logger.exception("Error during translation: %s", e)
        # Return original text if translation fails
        return text
    
    def action_send_whatsapp_message(self):
        """Open the whatsapp message wizard"""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Send WhatsApp Message',
            'res_model': 'whatsapp.message.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_applicant_id': self.id},
        }

    def action_refresh_google_languages(self):
        """Button action to refresh Google Translate languages."""
        self.env['google.translate.language'].refresh_languages()
        # Optionally, you can return an action to reload the form view.
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    def _notify_python_service(self,applicant, old_stage, new_stage):
        try:
            to_numbers = []
            service_url = "https://financiers.black.asigmagroup.com/api/v1/calls/applicant/notify"  # Replace with your service URL
            message = (
                    f"Hello {applicant.partner_name},\n"
                    f"Your application stage has changed from '{old_stage.name}' to '{new_stage.name}'."
                )
            to_numbers.append(applicant.partner_phone)
            payload = {
                "message": message,
                "phone_number": to_numbers,
            }
            headers = {
                "Content-Type": "application/json",
            }
            response = requests.post(service_url, json=payload, headers=headers)
            
            if response.status_code == 200:
                _logger.info(f"Notification sent successfully for applicant {applicant.id}")
            else:
                _logger.error(f"Failed to send notification: {response.content}")
        except Exception as e:
            _logger.error(f"Error notifying Python service: {e}")