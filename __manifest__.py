{
    'name': 'Attendance Overtime Module',
    'version': '1.1.0',
    'summary': 'Track Employee Attendance and Overtime',
    'sequence': 10,
    'description': """
        API used by AFR HR to track and allocate attendance and overtime
    """,
    'author': 'Elijah Ntsinga',
    'company': 'ASIGMA',
    'website': 'https://asigmagroup.com',
    'category': 'APIs',
    'depends': ['hr', 'hr_attendance', 'mail', 'portal'],
    'data': [
    'security/ir.model.access.csv',
    'data/ir_cron.xml',
    'data/mail_templates.xml',
    'views/afr_overtime_request_form.xml',
    'views/afr_overtime_menu.xml',
    'views/hr_attendance_list.xml',
    'views/hr_attendance_view_form.xml',
    'views/res_company_views.xml',
    ],
    'application': True
}