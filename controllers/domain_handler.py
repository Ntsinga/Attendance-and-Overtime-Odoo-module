def build_overview_domain(json_data,job_id, is_create_date=True):
    """
        Builds the domain and pagination parameters from the JSON request.
    """

    domain = [('job_id', '=', job_id)]

    financier_id = json_data.get('financier_id', False)
    country = json_data.get('country', False)
    start_date = json_data.get('start_date', False)
    end_date = json_data.get('end_date', False)
    page = json_data.get('page', 1)
    limit = json_data.get('page_size', 10)
    offset = (page - 1) * limit
    stage_id = json_data.get('stage_id', False)

    # Add financier_id to the domain
    if financier_id:
        domain.append(('financier_id.external_id', '=', financier_id))

    # Add country to the domain
    if country:
        if len(country) > 1:
            # OR conditions for multiple countries
            country_domain = []
            for c in country:
                if country_domain:
                    country_domain.insert(0, '|')
                country_domain.append(('country.name', 'ilike', c))
            domain += country_domain
        else:
            # Single country
            domain.append(('country.name', 'ilike', country[0]))

    # Add date range to the domain
    if is_create_date:
        if start_date and end_date:
            domain.append(('create_date', '>=', start_date))
            domain.append(('create_date', '<=', end_date))

    #Add stage_id to the domain
    if stage_id:
        domain.append(('stage_id', '=', int(stage_id)))

    return domain, offset, limit