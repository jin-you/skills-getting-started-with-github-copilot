import copy
import os
import sys
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.app import app, activities

client = TestClient(app)
original_activities = copy.deepcopy(activities)


@pytest.fixture(autouse=True)
def reset_activities():
    activities.clear()
    activities.update(copy.deepcopy(original_activities))
    yield
    activities.clear()
    activities.update(copy.deepcopy(original_activities))


def test_root_redirects_to_static_index():
    response = client.get("/", allow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activities():
    response = client.get("/activities")

    assert response.status_code == 200
    data = response.json()
    assert "Chess Club" in data
    assert "Programming Class" in data
    assert isinstance(data["Chess Club"]["participants"], list)


def test_signup_for_activity_adds_participant():
    email = "new_student@mergington.edu"
    response = client.post(f"/activities/{quote('Chess Club')}/signup?email={quote(email)}")

    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for Chess Club"}

    get_response = client.get("/activities")
    assert email in get_response.json()["Chess Club"]["participants"]


def test_signup_for_activity_rejects_duplicate():
    existing_email = "michael@mergington.edu"
    response = client.post(f"/activities/{quote('Chess Club')}/signup?email={quote(existing_email)}")

    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"


def test_remove_participant_from_activity():
    email = "michael@mergington.edu"
    response = client.delete(f"/activities/{quote('Chess Club')}/participants/{quote(email)}")

    assert response.status_code == 200
    assert response.json() == {"message": f"Removed {email} from Chess Club"}

    get_response = client.get("/activities")
    assert email not in get_response.json()["Chess Club"]["participants"]


def test_remove_missing_participant_returns_404():
    email = "missing@mergington.edu"
    response = client.delete(f"/activities/{quote('Chess Club')}/participants/{quote(email)}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Participant not found"


def test_remove_participant_from_missing_activity_returns_404():
    email = "test@mergington.edu"
    response = client.delete(f"/activities/{quote('Nonexistent Activity')}/participants/{quote(email)}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
