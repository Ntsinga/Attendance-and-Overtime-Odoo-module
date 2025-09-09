from odoo import http
from odoo.http import request, Response
from collections import defaultdict
from datetime import datetime, timedelta
from .domain_handler import build_overview_domain
import json, base64, hashlib, time
import logging

_logger = logging.getLogger(__name__)

SECRET_KEY = "asigma1documents"

class RecruitmentAPI(http.Controller):

    def generate_signed_url(self, attachment_id, expiry_time=3600):
        """Generate a signed URL with expiration"""
        expiry_timestamp = int(time.time()) + expiry_time
        token = hashlib.sha256(f"{attachment_id}{expiry_timestamp}{SECRET_KEY}".encode()).hexdigest()
        return f"/secure_attachment/{attachment_id}/{expiry_timestamp}/{token}"

    @http.route('/api/jobs/applications/<int:job_id>', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def list_applications(self, job_id, **kwargs):

        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        if not job_id:
            return {'status': 'error', 'message': 'job_id is required'}, 400

        job = request.env['hr.job'].sudo().search([('id', '=', job_id)], limit=1)
        if not job:
            return {'status': 'error', 'message': 'Job not found'}, 404

        json_data = request.jsonrequest

        page = json_data.get('page', 1)
        limit = json_data.get('page_size', 10)
        offset = (page - 1) * limit

        # Get all applications related to the job
        applications = request.env['hr.applicant'].sudo().search([('job_id', '=', job_id)], offset=offset, limit=limit)

        grouped_applications = defaultdict(list)
        for application in applications:
            countries = application.country_ids
            complete_countries_data = []
            
            for country in countries:
                country_test = request.env['countries'].sudo().browse(country.id)
                country_region = [region.name for region in country_test.region_ids]
                country_districts = [district.name for district in country_test.districts_ids]
                country_data = {
                    "name": country.name,
                    "regions": country_region,
                    "districts": country_districts
                }
                complete_countries_data.append(country_data)
            # Fetch attachments related to this application
            attachments = request.env['ir.attachment'].sudo().search([
                ('res_model', '=', 'hr.applicant'),
                ('res_id', '=', application.id)
            ])

            attachment_list = []
            for attachment in attachments:
                secure_url = self.generate_signed_url(attachment.id)
                attachment_list.append({
                    'id': attachment.id,
                    'name': attachment.name,
                    'url': secure_url,
                    'mimetype': attachment.mimetype,
                    'file_size': attachment.file_size
                })

            application_data = {
                'id': application.id,
                'sector_ids': application.sector_ids.mapped('name'),
                'year_of_incorporation': application.year_of_incorporation,
                'number_of_employees': application.number_of_employees,
                'number_of_female_employees': application.number_of_female_employees,
                'financing_type': application.job_financing_type,
                'company_registration': application.company_legally_registered,
                'years_in_operation': application.years_in_operation,
                'country': complete_countries_data,
                'investment_ask': application.investment_ask,
                'required_documentation': application.required_documentation,
                'alternate_contact_name': application.alternate_contact_name,
                'alternate_contact_phone_number': application.alternate_contact_phone_number,
                'alternate_contact_email': application.alternate_contact_email,
                'applicant_name': application.display_name,
                'applicant_email': application.email_from,
                'phone': application.partner_phone,
                'call_name': application.job_id.name,
                'stage': application.stage_id.name,
                'application_date': application.create_date,
                'description': application.description,
                'job_category': application.job_category,
                'attachments': attachment_list
            }

            # Group applications by their stage
            grouped_applications[application.stage_id.name].append(application_data)

        grouped_applications = dict(grouped_applications)

        return {'status': 'success', 'applications': grouped_applications}
    
    @http.route('/api/jobs/applicants/<int:applicant_id>', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def get_applicants_details(self, applicant_id, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        if not applicant_id:
            return {'status': 'error', 'message': 'Applicant id is required'}, 400


        json_data = request.jsonrequest

        page = json_data.get('page', 1)
        limit = json_data.get('page_size', 10)
        start_date = json_data.get('start_date', False)
        end_date = json_data.get('end_date', False)
        offset = (page - 1) * limit

        domain = [('id', '=', applicant_id)]
        
        if start_date and end_date:
            domain.append(('create_date', '>=', start_date))
            domain.append(('create_date', '<=', end_date))

        applicant = request.env['hr.applicant'].sudo().search(domain)

        countries = applicant.country_ids
        complete_countries_data = []
        
        for country in countries:
            country_test = request.env['countries'].sudo().browse(country.id)
            country_region = [region.name for region in country_test.region_ids]
            country_districts = [district.name for district in country_test.districts_ids]
            country_data = {
                "name": country.name,
                "regions": country_region,
                "districts": country_districts
            }
            complete_countries_data.append(country_data)

        # Fetch attachments related to this application
        attachments = request.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'hr.applicant'),
            ('res_id', '=', applicant.id)
        ])

        attachment_list = []
        for attachment in attachments:
            secure_url = self.generate_signed_url(attachment.id)
            attachment_list.append({
                'id': attachment.id,
                'name': attachment.name,
                'url': secure_url,
                'mimetype': attachment.mimetype,
                'file_size': attachment.file_size
            })

        application_data = {
            'id': applicant.id,
            'sector_ids': applicant.sector_ids.mapped('name'),
            'year_of_incorporation': applicant.year_of_incorporation,
            'number_of_employees': applicant.number_of_employees,
            'number_of_female_employees': applicant.number_of_female_employees,
            'financing_type': applicant.job_financing_type,
            'company_registration': applicant.company_legally_registered,
            'years_in_operation': applicant.years_in_operation,
            'country': complete_countries_data,
            'investment_ask': applicant.investment_ask,
            'required_documentation': applicant.required_documentation,
            'alternate_contact_name': applicant.alternate_contact_name,
            'alternate_contact_phone_number': applicant.alternate_contact_phone_number,
            'alternate_contact_email': applicant.alternate_contact_email,
            'applicant_name': applicant.display_name,
            'applicant_email': applicant.email_from,
            'phone': applicant.partner_phone,
            'call_name': applicant.job_id.name,
            'stage': applicant.stage_id.name,
            'application_date': applicant.create_date,
            'description': applicant.description,
            'job_category': applicant.job_category,
            'attachments': attachment_list
        }

        return application_data
    
    @http.route('/api/jobs/applicants/messages/<int:applicant_id>', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def get_applicants_emails(self, applicant_id, **kwargs):

        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        if not applicant_id:
            return {'status': 'error', 'message': 'job_id is required'}, 400

        applicant = request.env['hr.applicant'].sudo().search([('id', '=', applicant_id)], limit=1)
        if not applicant:
            return {'status': 'error', 'message': 'Applicant not found'}, 404

        json_data = request.jsonrequest

        page = json_data.get('page', 1)
        limit = json_data.get('page_size', 10)
        start_date = json_data.get('start_date', False)
        end_date = json_data.get('end_date', False)
        offset = (page - 1) * limit

        domain = ["|",('message_type', '=', 'email'), ('message_type','=','comment')]

        domain.append(('model', '=', 'hr.applicant'))
        domain.append(('res_id', '=', applicant.id))
        
        if start_date and end_date:
            domain.append(('create_date', '>=', start_date))
            domain.append(('create_date', '<=', end_date))


        # Fetch emails and correspondence related to the application
        email_communication = request.env['mail.message'].sudo().search(domain,offset=offset, limit=limit)
        # Get the total count of emails for pagination
        total_count = request.env['mail.message'].sudo().search_count(domain)
        email_data = []
        for email in email_communication:
            if email.message_type == "email":
                email_data.append({
                    "subject": email.subject,
                    "body": email.body,
                    "emailFrom": email.email_from,
                    "emailTo": email.partner_ids.mapped('email'),
                    "messageType": email.message_type,
                    "createdAt": email.create_date,
                    "id": str(email.id)
                })
            elif email.message_type == "notification":
                email_data.append({
                    "subject": email.subject or "No Subject",
                    "body": email.body,
                    "emailFrom": email.email_from,
                    "emailTo": email.notification_ids.mapped('res_partner_id.name'),
                    "messageType": email.message_type,
                    "createdAt": email.create_date,
                    "id": str(email.id)
                })
            elif email.message_type == "comment":
                email_data.append({
                    "subject": email.subject or "No Subject",
                    "body": email.body,
                    "emailFrom": email.author_id.name or "Anonymous",
                    "emailTo": [],
                    "messageType": email.message_type,
                    "createdAt": email.create_date,
                    "id": str(email.id)
                })

        # Include pagination metadata
        meta_data = {
            "page": page,
            "pageSize": limit,
            "total": total_count,
            "totalPages": (total_count + limit - 1) // limit,  # Calculate total pages
        }

        return {
            "success": True,
            "data": email_data,
            "meta": meta_data
        }
    
    @http.route('/api/jobs/applicants/create', type='json', auth='public', methods=['POST','OPTIONS'])
    def create_new_application(self, **kwargs):
        try:
            new_application_data = request.jsonrequest
            job_id = int(new_application_data.get('job_id', False))
            country_names = new_application_data.get('country', [])
            region_names = new_application_data.get('region', [])
            district_names = new_application_data.get('district', [])


            job = request.env['hr.job'].sudo().search([('id', '=', job_id)])
            if not job:
                return {'status': 'error', 'message': 'Job not found'}, 404
            
            # create the applicant
            # Ensure they are lists
            if not isinstance(country_names, list):
                country_names = [country_names]
            if not isinstance(region_names, list):
                region_names = [region_names]
            if not isinstance(district_names, list):
                district_names = [district_names]


            # Find or create regions
            region_ids = [
                request.env['regions'].sudo().search([('name', '=', name)], limit=1).id or
                request.env['regions'].sudo().create({'name': name}).id
                for name in region_names
            ]

            # Find or create districts
            district_ids = [
                request.env['districts'].sudo().search([('name', '=', name)], limit=1).id or
                request.env['districts'].sudo().create({'name': name}).id
                for name in district_names
            ]

            country_data = [
                (0, 0, {
                    'name': country_name,
                    'region_ids': [(6, 0, region_ids)],
                    'districts_ids': [(6, 0, district_ids)]
                })
                for country_name in country_names
            ]

            # Find or create sectors
            sector_ids = job.sector_ids.mapped('id')

            # Create the applicant record
            applicant_data = {
                'name': new_application_data.get('full_name'),
                'job_id': job.id,
                'partner_name': new_application_data.get('full_name'),
                'email_from': new_application_data.get('email_from'),
                'partner_phone': new_application_data.get('partner_mobile'),
                'partner_mobile': new_application_data.get('partner_phone'),
                'description': new_application_data.get('description',""),
                'sector_ids': [(6, 0, sector_ids)],
                'alternate_contact_name': new_application_data.get('alternate_contact_name'),
                'alternate_contact_phone_number': new_application_data.get('alternate_contact_phone_number'),
                'alternate_contact_email': new_application_data.get('alternate_contact_email'),
                'company_legally_registered': new_application_data.get('company_legally_registered',"no"),
                'years_in_operation': new_application_data.get('years_in_operation'),
                'auditted_financial_statement': new_application_data.get('auditted_financial_statement',"no"),
                'products_and_services': new_application_data.get('products',False),
                'investment_ask': new_application_data.get('investment_ask',"working"),
                'service_required': new_application_data.get('service_required'),
                'required_documentation': new_application_data.get('required_documentation',"no"),
                'year_of_incorporation': new_application_data.get('year_of_incorporation'),
                'number_of_employees': new_application_data.get('number_of_employees'),
                'number_of_female_employees': new_application_data.get('number_of_female_employees'),
                'owner_gender': new_application_data.get('owner_gender'),
                'age_range': new_application_data.get('age_range'),
                'country_ids': country_data,
            }

            applicant = request.env['hr.applicant'].sudo().create(applicant_data)

            if not applicant:
                return {'status': 'error', 'message':'Error creating application'}, 500
            
            documents = new_application_data.get('documents', {})
            
            # Process and attach documents
            if documents:
                for doc_name, base64_content in documents.items():
                    if base64_content:
                        request.env['ir.attachment'].sudo().create({
                            'name': doc_name.replace('_', ' ').title(),
                            'datas': base64_content,
                            'res_model': 'hr.applicant',
                            'res_id': applicant.id,
                        })

            return {'success': True, "applicant_id": applicant.id, "call_name": job.name}
        except Exception as e:
            _logger.error(f"Error creating new application: {e}")
            return {'status': 'error', 'message': str(e)}, 500
    
    @http.route('/api/jobs/applicants/employees/<int:job_id>', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def get_total_employees_group(self, job_id, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)
        
        json_data = request.jsonrequest

        domain, offset, limit = build_overview_domain(json_data, job_id)

        # Initialize counters
        total_male_employees = 0
        total_female_employees = 0

        results = request.env['hr.applicant'].sudo().search(domain)

        for applicant in results:
            # total_employees += applicant.number_of_employees or 0
            if applicant.owner_gender == "male":
                total_male_employees += 1
            elif applicant.owner_gender == "female":
                total_female_employees += 1

        # Calculate total employees
        total_employees = total_male_employees + total_female_employees

        # Calculate percentages
        male_percentage = round((total_male_employees / total_employees * 100),1) if total_employees > 0 else 0
        female_percentage = round((total_female_employees / total_employees * 100),1) if total_employees > 0 else 0


        applicants_data = [
            {"value": male_percentage, "name": "male"},
            {"value": female_percentage, "name": "female"}
        ]

        return {'status':'success', 'application': applicants_data}
    
    @http.route('/api/jobs/applicants/total/<int:job_id>', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def get_total_applicants_number(self, job_id, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)
        
        json_data = request.jsonrequest

        domain, offset, limit = build_overview_domain(json_data, job_id)

        results = request.env['hr.applicant'].sudo().search(domain)
        
        applicants_data = [
            {"value": len(results), "name": "total"},
        ]

        return {'status':'success', 'application': applicants_data}
    
    @http.route('/api/jobs/applicants/sectors/<int:job_id>', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def get_applicants_by_sectors(self, job_id, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        json_data = request.jsonrequest
        domain, offset, limit = build_overview_domain(json_data, job_id)

        results = request.env['hr.applicant'].sudo().search(domain)
        sector_counts = {}

        for result in results:
            for sector in result.sector_ids:
                if sector.name in sector_counts:
                    sector_counts[sector.name] += 1
                else:
                    sector_counts[sector.name] = 1
        formatted_results = [{"name": sector, "value": count} for sector, count in sector_counts.items()]
        

        return formatted_results
    
    @http.route('/api/jobs/applicants/country/<int:job_id>', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def get_applicants_by_country(self, job_id, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        json_data = request.jsonrequest
        domain, offset, limit = build_overview_domain(json_data, job_id)

        results = request.env['hr.applicant'].sudo().search(domain)
        country_counts = {}
        for result in results:
            country_applicant_count = 0
            for country in result.country_ids:
                country_applicant_count +=1
                # Initialize country information if not already in country_counts
                if country.name not in country_counts:
                    country_counts[country.name] = {
                        "count": 0,
                        "regions": {},
                        "districts": {}
                    }

                # Count applicants in each region for the country 
                country_counts[country.name]["count"] += 1
                for region in country.region_ids:
                    if region.name in country_counts[country.name]["regions"]:
                        country_counts[country.name]["regions"][region.name] += 1
                    else:
                        country_counts[country.name]["regions"][region.name] = 1
                    applicant_counted_for_country = True

                for district in country.districts_ids:
                    if district.name in country_counts[country.name]["districts"]:
                        country_counts[country.name]["districts"][district.name] += 1
                    else:
                        country_counts[country.name]["districts"][district.name] = 1


        # Format the results to include name, count, and regions with their counts
        formatted_results = [
            {
                "name": country,
                "value": info["count"],
                "regions": [{"name": region, "count": count} for region, count in info["regions"].items()],
                "districts": [{"name": district, "count": count} for district, count in info["districts"].items()]
            }
            for country, info in country_counts.items()
        ]
        

        return formatted_results
    
    @http.route('/api/jobs/applicants/week/<int:job_id>', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def applications_made_for_week(self, job_id, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        json_data = request.jsonrequest
        start_date_str = json_data.get('start_date', False)
        end_date_str = json_data.get('end_date', False)
        
        domain, offset, limit = build_overview_domain(json_data, job_id, False)
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
        


        # Group by weeks in the past, e.g., last 4 weeks
        result = {}
        current_start = start_date
        week_index = 1
        while current_start <= end_date:
            current_end = current_start + timedelta(days=6)

            # Adjust the end date if it goes beyond the provided end_date
            if current_end > end_date:
                current_end = end_date

            week_domain = domain[:]
            week_domain += [
                ('create_date', '>=', current_start),
                ('create_date', '<=', current_end),
            ]

            applicants_in_week = request.env['hr.applicant'].sudo().search(week_domain)
            result[f'Week {week_index} ({current_start.date()} - {current_end.date()})'] = len(applicants_in_week)

            # Move to the next week
            current_start = current_end + timedelta(days=1)
            week_index += 1

        return result

    @http.route('/api/jobs/applicants/age/<int:job_id>', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def applicants_by_year_incorporation(self, job_id, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        json_data = request.jsonrequest
        domain, offset, limit = build_overview_domain(json_data, job_id)

        today = datetime.today()


        results = request.env['hr.applicant'].sudo().search(domain)
        age_counts = {}

        for result in results:
            if result.company_legally_registered != "no":
                if result.year_of_incorporation in age_counts:
                    age_counts[result.year_of_incorporation] += 1
                else:
                    age_counts[result.year_of_incorporation] = 1
            
        formatted_results = [{"age": today.year - year, "value": count} for year, count in age_counts.items()]
        

        return formatted_results
    
    @http.route('/api/jobs/owners/age/<int:job_id>', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def get_age_range_counts(self, job_id, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        json_data = request.jsonrequest
        domain, offset, limit = build_overview_domain(json_data, job_id)

        age_ranges = [
            ('under_18', 'Under 18'),
            ('18_24', '18 - 24'),
            ('25_34', '25 - 34'),
            ('35_44', '35 - 44'),
            ('45_54', '45 - 54'),
            ('55_64', '55 - 64'),
            ('65_plus', '65+')
        ]

        # Create a dictionary to store the counts
        age_range_counts = defaultdict(int)

        # Iterate over each age range and count the users in that range
        for code, label in age_ranges:
            final_domain = domain + [('age_range', '=', code)]
            # Search for users with the specific age range
            user_count = request.env['hr.applicant'].sudo().search_count(final_domain)
            age_range_counts[label] = user_count

        return age_range_counts
    
    @http.route('/api/jobs/applicants/ask/<int:job_id>', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def applicants_by_investment_ask(self, job_id, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        json_data = request.jsonrequest
        domain, offset, limit = build_overview_domain(json_data, job_id)

        results = request.env['hr.applicant'].sudo().search(domain)
        investment_ask_count = {}

        for result in results:
            if result.investment_ask in investment_ask_count:
                investment_ask_count[result.investment_ask] += 1
            else:
                investment_ask_count[result.investment_ask] = 1

        # Define a mapping dictionary for selection values to display names
        investment_ask_mapping = {
            'working': 'Working capital',
            'expenditure': 'Capital Expenditure',
            'both': 'Both'
        }
            
        formatted_results = [{"name": investment_ask_mapping.get(ask, "Unknown"), "value": count} for ask, count in investment_ask_count.items()]
        

        return formatted_results

    @http.route('/api/jobs', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def list_jobs(self, **kwargs):

        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        json_data = request.jsonrequest

        # Retrieve financier_id from kwargs if provided
        financier_id = json_data.get('financier_id', False)
        country = json_data.get('country', False)
        sector_id = json_data.get('sectors', False)
        search_param = json_data.get('search_param', False)
        call_amount = json_data.get('call_amount', False)
        start_date = json_data.get('start_date', False)
        end_date = json_data.get('end_date', False)
        page = json_data.get('page', 1)
        limit = json_data.get('page_size', 10)
        offset = (page - 1) * limit
        is_published = json_data.get('isPublished', False)

        # Build domain for search criteria
        domain = [('state', '=', 'recruit'), ('category', '=', 'call-to-action')]

        if financier_id:
            domain.append(('financier_id.external_id', '=', financier_id))
        
        if country:
            domain.append(('country.name', 'in', country))
        
        if is_published:
            domain.append(('is_published', '=', True))

        if search_param:
            domain.append('|')
            domain.append(('name', 'ilike', search_param))
            domain.append(('financing_type', 'ilike', search_param))

        if sector_id:
            domain.append(('sector_ids.name', 'in', sector_id))

        if call_amount:
            domain.append(('call_amount', 'ilike', call_amount))
        
        if start_date and end_date:
            domain.append(('create_date', '>=', start_date))
            domain.append(('create_date', '<=', end_date))

        # return {"status": domain}

        jobs = request.env['hr.job'].sudo().search(domain,offset=offset, limit=limit)

        job_list = []
        for job in jobs:
            sectors = job.sector_ids.mapped('name')
            countries = job.country
            complete_countries_data = []
            
            for country in countries:
                country_test = request.env['countries'].sudo().browse(country.id)
                country_region = [region.name for region in country_test.region_ids]
                country_data = {
                    "name": country.name,
                    "regions": country_region
                }
                complete_countries_data.append(country_data)

            job_list.append({
                'id': job.id,
                'financier_id': job.financier_id.mapped('external_id'),
                'url': '/jobs/detail/%s' % job.id,
                'name': job.name,
                'country': complete_countries_data,
                'date_uploaded': job.create_date,
                'call_amount': job.call_amount,
                'application_count': job.application_count,
                'description': job.description,
                'department': job.department_id.name,
                'is_multiple_financiers': job.multiple_financiers,
                'financier': job.financier_id.mapped('name'),
                'category': job.category,
                'call_category': job.call_category,
                'application_url': job.job_link if job.job_link else None,
                'logo': job.logo,
                'requirements': job.requirements,
                'financing_type': job.financing_type,
                'deadline': job.deadline,
                'number_of_recruitments': job.no_of_recruitment,
                'sectors': sectors
            })

        return {'status': 'success', 'calls': job_list}
    
    @http.route('/api/calls', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def list_calls_by_applicant(self, **kwargs):

        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        json_data = request.jsonrequest

        # Retrieve financier_id from kwargs if provided
        financier_id = json_data.get('financier_id', False)
        country = json_data.get('country', False)
        sector_id = json_data.get('sectors', False)
        search_param = json_data.get('search_param', False)
        call_amount = json_data.get('call_amount', False)
        start_date = json_data.get('start_date', False)
        end_date = json_data.get('end_date', False)
        page = json_data.get('page', 1)
        limit = json_data.get('page_size', 10)
        offset = (page - 1) * limit

        today = datetime.today()

        # Build domain for search criteria
        domain = [('state', '=', 'recruit'), ('category', '=', 'call-to-action')]

        if financier_id:
            domain.append(('financier_id.external_id', '=', financier_id))
        
        if country:
            domain.append(('country.name', 'in', country))

        if search_param:
            domain.append('|')
            domain.append(('name', '=', search_param))
            domain.append(('financing_type', 'ilike', search_param))
        
        if start_date and end_date:
            domain.append(('create_date', '>=', start_date))
            domain.append(('create_date', '<=', end_date))

        if sector_id:
            domain.append(('sector_ids', 'in', sector_id))

        if call_amount:
            domain.append(('call_amount', 'ilike', call_amount))

        # return {"status": domain}

        jobs = request.env['hr.job'].sudo().search(domain,offset=offset, limit=limit)

        job_list = []
        for job in jobs:
            sectors = job.sector_ids.mapped('name')
            countries = job.country
            complete_countries_data = []
            
            for country in countries:
                country_test = request.env['countries'].sudo().browse(country.id)
                country_region = [region.name for region in country_test.region_ids]
                country_data = {
                    "name": country.name,
                    "regions": country_region
                }
                complete_countries_data.append(country_data)

            job_list.append({
                'id': job.id,
                'name': job.name,
            })

        return job_list

    @http.route('/api/jobs/sectors', type='json', auth='public', methods=['POST', 'OPTIONS'], csrf=False)
    def sectors(self, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)
        sector_data = []
        

        sectors = request.env['job.sector'].sudo().search([])
        for sector in sectors:
            sector_data.append({
                'id': sector.id,
                'name': sector.name
            })

        return sector_data

    @http.route('/api/jobs/<int:job_id>', type='json', auth='public', methods=['POST', 'OPTIONS'], csrf=False)
    def job_details(self, job_id, **kwargs):
        job = request.env['hr.job'].sudo().browse(job_id)
        if not job:
            return {'status': 'error', 'message': 'Job not found'}
        countries = job.country
        complete_countries_data = []      
        for country in countries:
            country_test = request.env['countries'].sudo().browse(country.id)
            country_region = [region.name for region in country_test.region_ids]
            country_data = {
                "name": country.name,
                "regions": country_region
            }
            complete_countries_data.append(country_data)
        job_data = {
            'id': job.id,
            'financier_id': job.financier_id,
            'financier': job.financier_id.mapped('name'),
            'url': '/jobs/detail/%s' % job.id,
            'name': job.name,
            'description': job.description,
            'department': job.department_id.name,
            'number_of_recruitments': job.no_of_recruitment,
            'logo': job.logo,
            'requirements': job.requirements,
            'deadline': job.deadline,
            'sectors': job.sector_ids.mapped('name'),
            'country': complete_countries_data,
            'call_amount': job.call_amount,
            'date_uploaded': job.create_date,
        }
        return {'status': 'success', 'call': job_data}
    
    @http.route('/api/jobs/stages/<int:job_id>', type='json', auth='public', methods=['POST', 'OPTIONS'], csrf=False)
    def get_stages(self, job_id, **kwargs):
        stages = request.env['hr.recruitment.stage'].sudo().search([('job_ids','in', [job_id])], order='sequence')
        stage_data = []
        for stage in stages:
            stage_data.append({
                'id': stage.id,
                'name': stage.name,
                'sequence': stage.sequence,
                # Add any other relevant fields
            })
        return {'status': 'success', 'stages': stage_data}
    
    @http.route('/api/applicants/ready', type='json', auth='public', methods=['POST', 'OPTIONS'], csrf=False)
    def get_applicants_in_pipeline(self, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        json_data = request.jsonrequest

        financier_id = json_data.get('financier_id', False)

        # Build domain for search criteria
        domain = [('state', '=', 'recruit'), ('category', '=', 'call-to-action')]

        if financier_id:
            domain.append(('financier_id.external_id', '=', financier_id))

        jobs = request.env['hr.job'].sudo().search(domain)


        pipeline_stage_id = request.env['hr.recruitment.stage'].sudo().search([('name', 'ilike', 'Fundraising: Deal Support')], limit=1)
        application_list = []

        for job in jobs:
            applications = request.env['hr.applicant'].sudo().search([
                ('stage_id', '=', pipeline_stage_id.id),
                ('job_id', '=', job.id)
            ])

            for application in applications:
                countries = application.country_ids
                complete_countries_data = []
                
                for country in countries:
                    country_test = request.env['countries'].sudo().browse(country.id)
                    country_region = [region.name for region in country_test.region_ids]
                    country_districts = [district.name for district in country_test.districts_ids]
                    country_data = {
                        "name": country.name,
                        "regions": country_region,
                        "districts": country_districts
                    }
                    complete_countries_data.append(country_data)
                # Fetch attachments related to this application
                attachments = request.env['ir.attachment'].sudo().search([
                    ('res_model', '=', 'hr.applicant'),
                    ('res_id', '=', application.id)
                ])

                attachment_list = []
                for attachment in attachments:
                    secure_url = self.generate_signed_url(attachment.id)
                    attachment_list.append({
                        'id': attachment.id,
                        'name': attachment.name,
                        'url': secure_url,
                        'mimetype': attachment.mimetype,
                        'file_size': attachment.file_size
                    })

                application_data = {
                    'id': application.id,
                    'sector_ids': application.sector_ids.mapped('name'),
                    'year_of_incorporation': application.year_of_incorporation,
                    'number_of_employees': application.number_of_employees,
                    'number_of_female_employees': application.number_of_female_employees,
                    'financing_type': application.job_financing_type,
                    'company_registration': application.company_legally_registered,
                    'years_in_operation': application.years_in_operation,
                    'country': complete_countries_data,
                    'investment_ask': application.investment_ask,
                    'required_documentation': application.required_documentation,
                    'alternate_contact_name': application.alternate_contact_name,
                    'alternate_contact_phone_number': application.alternate_contact_phone_number,
                    'alternate_contact_email': application.alternate_contact_email,
                    'applicant_name': application.display_name,
                    'applicant_email': application.email_from,
                    'phone': application.partner_phone,
                    'call_name': application.job_id.name,
                    'stage': application.stage_id.name,
                    'application_date': application.create_date,
                    'description': application.description,
                    'job_category': application.job_category,
                    'attachments': attachment_list
                }

                application_list.append(application_data)
        return {"status":"success", "applicants": application_list}
    
    @http.route('/secure_attachment/<int:attachment_id>/<int:expiry_timestamp>/<string:token>', type='http', auth="public")
    def secure_attachment(self, attachment_id, expiry_timestamp, token, **kwargs):
        """Validate and serve the attachment securely"""

        expected_token = hashlib.sha256(f"{attachment_id}{expiry_timestamp}{SECRET_KEY}".encode()).hexdigest()

        # Validate token and check expiration time
        if token != expected_token or time.time() > expiry_timestamp:
            return request.not_found()

        # Fetch the attachment
        attachment = request.env['ir.attachment'].sudo().browse(attachment_id)
        if not attachment.exists():
            return request.not_found()

        # Get the file's binary content
        file_content = attachment.sudo().datas
        if not file_content:
            return request.not_found()

        # Decode the binary data
        file_data = base64.b64decode(file_content)

        # Return the file with correct headers
        return request.make_response(
            file_data,
            headers=[
                ('Content-Type', attachment.mimetype),
                ('Content-Disposition', f'attachment; filename="{attachment.name}"')
            ]
        )

    @http.route('/api/sign/templates', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def list_sign_templates(self, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        # Fetch only templates that have at least one signature field (sign_item_ids)
        templates = request.env['sign.template'].sudo().search([
            ('sign_item_ids', '!=', False)
        ])

        template_list = [
            {'id': template.id, 'name': template.name}
            for template in templates
        ]

        return {'status': 'success', 'templates': template_list}


    @http.route('/api/sign/create', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def create_sign_request(self, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)

        data = request.jsonrequest
        template_id = data.get('template_id')
        financier_name = data.get('financier_name')
        financier_email = data.get('financier_email')
        financier_phone = data.get('financier_phone')
        
        if not template_id:
            return {'status': 'error', 'message': 'Missing template_id'}

        # lookup or create the financier tag
        financier_tag = request.env['res.partner.category'].sudo().search([('name', '=', 'Black-Financier')], limit=1)
        if not financier_tag:
            financier_tag = request.env['res.partner.category'].sudo().create({
                'name': 'Black-Financier'
            })

        # use signature user
        signature_user = request.env['res.users'].sudo().search([('login', '=', 'notifications@asigmagroup.com')], limit=1)
        if not signature_user:
            return {'status': 'error', 'message': 'Signature user not found'}

        # Use the partner associated with the applicant or fallback to creating one
        partner = request.env['res.partner'].sudo().search([('name', 'ilike', financier_name)], limit=1)
        if not partner:
            partner = request.env['res.partner'].sudo().create({
                'name': financier_name,
                'email': financier_email,
                'phone': financier_phone,
                'category_id': [(4, financier_tag.id)]
            })

        # Fetch role_id from the template
        template = request.env['sign.template'].sudo().browse(template_id)
        if not template.exists():
            return {'status': 'error', 'message': 'Template not found'}
        
        roles = template.sudo().sign_item_ids.mapped('responsible_id').filtered(lambda r: r.name == 'Customer')

        if not roles:
            return {'status': 'error', 'message': 'No signer roles defined in the template'}

        # Prepare request items with no partner_id for anonymous signing
        request_items = [
            (0, 0, {
                'partner_id': partner.id,
                'role_id': role.id
            }) for role in roles
        ]

        sign_request = request.env['sign.request'].with_user(signature_user).sudo().create({
            'template_id': template_id,
            'reference': 'Non Disclosure Agreement',
            'request_item_ids': [(0, 0, {
                'partner_id': partner.id,
                'role_id': template.sign_item_ids[0].responsible_id.id,
            })],
        })
        sign_request.action_sent_without_mail()
        request_item = sign_request.request_item_ids[0]
        signing_url = f"https://issho.asigmagroup.com/sign/document/{sign_request.id}/{request_item.access_token}"
        

        return {
            'status': 'success',
            'signing_url': signing_url,
            'request_id': sign_request.id,
            'item_id': request_item.id
        }

    @http.route('/api/sign/status/<int:request_id>', type='json', auth='public', methods=['POST', 'OPTIONS'])
    def sign_status(self, request_id, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            headers = {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
            return Response(status=200, headers=headers)
        sign_request = request.env['sign.request'].sudo().browse(request_id)
        if not sign_request.exists():
            return {'status': 'error', 'message': 'Signature request not found'}

        items = []
        for item in sign_request.request_item_ids:
            items.append({
                'signer': item.partner_id.name,
                'email': item.partner_id.email,
                'state': item.state,  # can be 'sent', 'signed', or 'refused'
                'signing_date': item.signing_date,
                'access_url': f"/sign/document/{sign_request.id}/{sign_request.access_token}"
            })

        return {
            'status': 'success',
            'request_id': sign_request.id,
            'reference': sign_request.reference,
            'completed': sign_request.state == 'signed',
            'state': sign_request.state,
            'signers': items
        }