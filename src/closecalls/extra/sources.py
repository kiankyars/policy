"""What each list is called in the report, and for the extra lists which copy stays where two of them hold the same vote.

    0  the state's own record, whole counts
    1  a county's or a town's official report
    2  a list kept by an association or a library, with counts
    3  percentages only
"""
LISTS = {                                           # source: (rank, name for the reader)
    "in_referendums": (0, "Indiana, state election division"),
    "id_questions": (0, "Idaho, secretary of state"),
    "ut_questions": (0, "Utah, state results site"),
    "al_counties": (0, "Alabama, secretary of state"),
    "de_referendums": (0, "Delaware, department of elections"),
    "nm_older": (0, "New Mexico, secretary of state, 2004 to 2012"),
    "sd_results": (0, "South Dakota, secretary of state"),
    "il_counties": (1, "Illinois, counties"),
    "oh_more_counties": (1, "Ohio, more counties"),
    "oh_web_archive": (1, "Ohio, counties whose reports a web archive has"),
    "or_counties": (1, "Oregon counties"),
    "mi_counties": (1, "Michigan, counties"),
    "fl_counties": (1, "Florida, counties"),
    "nj_counties": (1, "New Jersey, counties"),
    "nh_sb2": (1, "New Hampshire, town reports"),
    "ne_counties": (1, "Nebraska, counties"),
    "ia_measures": (0, "Iowa, state results site"),
    "fl_taxwatch": (2, "Florida, list of a taxpayers' institute"),
    "ny_dissolutions": (2, "New York, votes on ending a village"),
    "az_pima": (1, "Arizona, Pima County"),
    "ks_sedgwick": (1, "Kansas, Sedgwick County"),
    "ks_johnson": (1, "Kansas, Johnson County"),
    "ia_counties": (1, "Iowa, counties"),
    "wv_counties": (1, "West Virginia, counties"),
    "mo_jackson": (1, "Missouri, Jackson County"),
    "mo_st_charles": (1, "Missouri, St. Charles County"),
    "mo_more_counties": (1, "Missouri, Jefferson and Cass counties"),
    "ut_counties": (1, "Utah, three counties"),
    "or_more_counties": (1, "Oregon, three more counties"),
    "or_cities": (2, "Oregon, list of the cities' league"),
    "az_stifel": (3, "Arizona, list of a bank"),
    "ca_santa_cruz": (2, "California, a library's list for Santa Cruz County"),
    "ca_debtwatch": (3, "California, state treasurer"),
}
LAST = {                                            # read after the results of the lists above were known (last.py), and kept apart from them
    "last_iowa": (1, "Iowa, more counties"),
    "last_michigan": (1, "Michigan, more counties"),
    "last_michigan_scans": (1, "Michigan, St. Clair, Oakland and Macomb counties"),
    "last_oregon": (1, "Oregon, more counties"),
    "last_four_counties": (1, "Riley (Kansas), Adams (Illinois), Callaway (Missouri) and Gloucester (New Jersey) counties"),
    "last_florida": (1, "Florida, more counties"),
    "last_portland": (1, "Oregon, Portland's tax commission"),
    "last_wisconsin": (1, "Wisconsin, counties"),
    "last_ohio": (1, "Ohio, Morrow County"),
    "last_short_names": (1, "Missouri, Cole, Christian and St. Francois counties, and Kansas, Douglas County"),
    "last_minnesota": (1, "Minnesota, counties and cities"),
    "last_nh_schools": (1, "New Hampshire, more school districts"),
}
STUDY = {
    "ar_sos": "Arkansas, secretary of state", "ca_ceda": "California, elections data archive", "co_clarity": "Colorado, counties and associations",
    "ct_local": "Connecticut, state archive", "ga_sos": "Georgia, secretary of state", "ia_doe": "Iowa, education department", "la_sos": "Louisiana, secretary of state",
    "landvote": "LandVote", "ma_dls": "Massachusetts, revenue department", "ma_local": "Massachusetts, state ballots", "ma_sos_overrides": "Massachusetts, votes the revenue department lacks",
    "mi_treasury": "Michigan, treasury", "mn_sos": "Minnesota, secretary of state", "nc_sbe": "North Carolina, board of elections", "nd_leg": "North Dakota, article on school bonds",
    "nd_sos": "North Dakota, secretary of state", "nj_doe": "New Jersey, education department", "nm_sos": "New Mexico, secretary of state", "ny_nysed": "New York, education department",
    "oh_counties": "Ohio, twelve counties", "oh_osba": "Ohio, school boards association", "oh_sos": "Ohio, secretary of state", "or_osba": "Oregon, school boards association",
    "ri_local": "Rhode Island, board of elections", "sc_elect": "South Carolina, state archive", "tx_brb": "Texas, bond review board", "tx_tabc": "Texas, alcohol commission",
    "va_elect": "Virginia, state archive", "wa_counties": "Washington, counties", "wa_sos": "Washington, secretary of state", "wi_dpi": "Wisconsin, education department",
}
BY_TOWN = {"nh_sb2"}                                # read from the yearly reports of single towns, of which we have only some
RANK = {s: r for s, (r, _) in (LISTS | LAST).items()}
NAMES = STUDY | {s: name for s, (_, name) in (LISTS | LAST).items()}
