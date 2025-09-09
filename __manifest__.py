{
    'name': 'Black',
    'version': '1.1.0',
    'summary': 'Black for Calls to Action',
    'sequence': 10,
    'description': """
        API used by Black to display Calls to Action
    """,
    'author': 'Wilson Kiggundu',
    'company': 'ASIGMA',
    'website': 'https://asigmagroup.com',
    'category': 'APIs',
    'depends': ['base', 'hr_recruitment', 'hr', 'sign'],
    'data': [
        'security/ir.model.access.csv',
        'security/security_groups.xml',
        'views/hr_job_views.xml',
        'views/hr_recruitment_views.xml',
        'views/hr_recruitment_stages.xml',
        'views/job_sector_data.xml',
        'views/whatsapp_message_wizard_view.xml',
        'views/signing_module_view.xml',
    ],
    'application': True
}