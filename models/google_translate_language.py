import requests
import logging
from odoo import api, fields, models

_logger = logging.getLogger(__name__)

class GoogleTranslateLanguage(models.Model):
    _name = 'google.translate.language'
    _description = 'Google Translate Languages'

    code = fields.Char("Language Code", required=True)
    name = fields.Char("Language Name", required=True)

    def refresh_languages(self):
        """Fetch the list of languages from Google Translate API and update records."""
        api_key = self.env['ir.config_parameter'].sudo().get_param('google_translate.api_key')
        if not api_key:
            _logger.error("Google Translate API key is not configured.")
            return False

        url = "https://translation.googleapis.com/language/translate/v2/languages"
        params = {
            'key': api_key,
            'target': 'en'  # Get language names in English
        }
        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                languages = data.get('data', {}).get('languages', [])
                # Optionally, clear the current list to refresh completely:
                self.search([]).unlink()
                for lang in languages:
                    self.create({
                        'code': lang.get('language'),
                        'name': lang.get('name', lang.get('language')),
                    })
                _logger.info("Successfully refreshed Google Translate languages.")
                return True
            else:
                _logger.error("Failed to fetch languages: %s", response.text)
        except Exception as e:
            _logger.exception("Error fetching languages: %s", e)
        return False
