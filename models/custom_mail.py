from odoo import models, api, _
import logging
_logger = logging.getLogger(__name__)

class MailMail(models.Model):
    _inherit = 'mail.mail'

    def send(self, auto_commit=False, raise_exception=False):
        for mail in self:
            # Check if this email is coming from an hr.applicant message
            if mail.model == 'hr.applicant':
                applicant = self.env['hr.applicant'].browse(mail.res_id)
                target_lang = applicant.lang_id.code if applicant.lang_id else 'en'
                if target_lang != 'en':
                    mail.subject = applicant._translate_text(mail.subject, target_lang)
                    mail.body_html = applicant._translate_text(mail.body_html, target_lang)
        return super(MailMail, self).send(auto_commit=auto_commit, raise_exception=raise_exception)
