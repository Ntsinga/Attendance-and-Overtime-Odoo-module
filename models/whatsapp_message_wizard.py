from odoo import models, fields, api
from odoo.exceptions import UserError
import requests, re

class WhatsAppMessageWizard(models.TransientModel):
    _name = 'whatsapp.message.wizard'
    _description = 'WhatsApp Message Wizard'

    applicant_id = fields.Many2one('hr.applicant', string="Applicant", required=True)
    message = fields.Text(string="Message", required=True)

    def send_whatsapp_message(self):
        """Send WhatsApp Message via External API"""
        applicant = self.applicant_id
        phone_number = applicant.partner_phone or applicant.partner_mobile
        applicant_name = applicant.partner_name
        service_url = "https://test.whatsapp.asigmagroup.com/send"

        if not phone_number:
            raise ValueError("No phone number found for the applicant.")

        # Format phone number for WhatsApp API
        phone_number = phone_number.replace(" ", "").replace("+", "")

        # Replace leading 0 with country code 256
        phone_number = re.sub(r'^0', '256', phone_number)

        #Translate the message to the applicant's preffered language
        source_lang = applicant.lang_id.code if applicant.lang_id else None
        translated_message =applicant._translate_text(self.message, source_lang)

        payload = {
            "message": translated_message,
            "phone_number": phone_number,
            "username": applicant_name
        }
        headers = {
            "Content-Type": "application/json",
        }

        try:
            response = requests.post(service_url, json=payload, headers=headers)
            response_data = response.json()

            if response.status_code != 200:
                raise UserError(f"Error sending WhatsApp message: {response_data.get('error', 'Unknown error')}")
            
            self.env["mail.message"].create({
                'model': 'hr.applicant',
                'res_id': self.applicant_id.id,
                'body' : f"WhatsApp message sent: {self.message}",
                'message_type': 'comment'
            })

        except requests.exceptions.RequestException as e:
            raise UserError(f"Failed to send WhatsApp message: {str(e)}")
        
        return {'type': 'ir.actions.act_window_close'}
