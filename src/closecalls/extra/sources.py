"""The extra lists: what each one is called in the report, and which copy stays where two of them hold the same vote.

    0  the state's own record, whole counts
    1  a county's official report
    2  a list kept by an association or a library, with counts
    3  percentages only
"""
LISTS = {}                                          # source: (rank, name for the reader)
RANK = {s: r for s, (r, _) in LISTS.items()}
NAMES = {s: name for s, (_, name) in LISTS.items()}
