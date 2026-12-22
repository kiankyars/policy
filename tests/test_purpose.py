import pytest

from closecalls.purpose import purpose_from_text as p, renewal_from_text as r


@pytest.mark.parametrize("text,want", [
    ("Funding A Police Officer", "public_safety"),
    ("Fund Library Operations", "parks_culture"),
    ("General Operating Budget", "general"),
    ("Police,Fire,Library,Airport,Sch,Hwy", "general"),
    ("Upgrading Of Gravel Roads", "roads"),
    ("Landfill Closure", "water_sewer"),
    ("New Elem School", "schools"),
    ("Funding High School Student Stabilization Fund", "schools"),
    ("Addition and parking lot at the high school", "schools"),
    ("Purchase conservation land on Robinson Road for open space", "parks_culture"),
    ("Coa Nutrition Program", "health"),
    ("Resurfacing the town parking lot", "roads"),
    ("Parks and trails bond", "parks_culture"),
    ("County hospital levy", "health"),
    ("Reconstruction of School Street", "roads"),
    ("Replace the School Street bridge and Park Avenue culvert", "roads"),
    ("Something nobody can classify", "unknown"),
    (None, "unknown"),
])
def test_purpose(text, want):
    assert p(text) == want


def test_renewal():
    assert r("Renewal of 2.5 mill levy") == "renewal"
    assert r("Additional 1 mill for roads") == "new"
    assert r("Renewable energy project") == "unknown"
    assert r("Continuing education center") == "unknown"
