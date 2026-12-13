from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture(autouse=True)
def isolate_activities():
    original_activities = deepcopy(activities)
    activities.clear()
    activities["Test Activity"] = {
        "description": "A test activity",
        "schedule": "Mondays",
        "max_participants": 2,
        "participants": [],
    }

    yield

    activities.clear()
    activities.update(original_activities)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_get_activities_returns_available_activities(client):
    # Arrange
    expected_activities = {
        "Test Activity": {
            "description": "A test activity",
            "schedule": "Mondays",
            "max_participants": 2,
            "participants": [],
        }
    }

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json() == expected_activities


def test_signup_adds_participant(client):
    # Arrange
    email = "student@example.com"

    # Act
    response = client.post(
        "/activities/Test Activity/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for Test Activity"}
    assert activities["Test Activity"]["participants"] == [email]


def test_signup_rejects_duplicate_participant(client):
    # Arrange
    email = "student@example.com"
    activities["Test Activity"]["participants"] = [email]

    # Act
    response = client.post(
        "/activities/Test Activity/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student is already signed up for this activity"
    assert activities["Test Activity"]["participants"] == [email]


def test_signup_returns_not_found_for_unknown_activity(client):
    # Arrange
    email = "student@example.com"

    # Act
    response = client.post(
        "/activities/Unknown Activity/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant_and_preserves_others(client):
    # Arrange
    email = "student@example.com"
    other_email = "another-student@example.com"
    activities["Test Activity"]["participants"] = [email, other_email, email]

    # Act
    response = client.delete(
        "/activities/Test Activity/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from Test Activity"}
    assert activities["Test Activity"]["participants"] == [other_email]


def test_unregister_returns_not_found_for_unregistered_participant(client):
    # Arrange
    email = "student@example.com"

    # Act
    response = client.delete(
        "/activities/Test Activity/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"
    assert activities["Test Activity"]["participants"] == []


def test_unregister_returns_not_found_for_unknown_activity(client):
    # Arrange
    email = "student@example.com"

    # Act
    response = client.delete(
        "/activities/Unknown Activity/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
