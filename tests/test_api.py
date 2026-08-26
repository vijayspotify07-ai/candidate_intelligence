from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_registration_login_and_profile_flow():
    payload = {"email": "candidate@example.com", "password": "password123", "full_name": "Jane Candidate"}
    res = client.post("/auth/register", json=payload)
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    resume_path = Path(__file__).with_name("sample_resume.txt")
    resume_path.write_text(
        "Jane Candidate\n"
        "candidate@example.com\n"
        "+1 555 111 2222\n"
        "Boston, MA\n"
        "Education: B.S. in Computer Science, University of Massachusetts, 2022\n"
        "Skills: Python, SQL, FastAPI, Docker, AWS, React\n"
        "Experience: Software Engineer Intern at Acme Labs\n"
        "Projects: Built a dashboard for product analytics using Python and SQL\n",
        encoding="utf-8",
    )

    with resume_path.open("rb") as fh:
        upload = client.post("/resume/upload", files={"file": (resume_path.name, fh, "text/plain")}, headers=headers)
    assert upload.status_code == 200, upload.text
    profile = client.get("/profile/me", headers=headers)
    assert profile.status_code == 200, profile.text
    data = profile.json()
    assert data["profile"]["email"] == "candidate@example.com"
    assert data["completeness_score"] >= 20

    gaps = client.get("/profile/gaps", headers=headers)
    assert gaps.status_code == 200, gaps.text

    question_id = gaps.json()["questions"][0]["id"] if gaps.json()["questions"] else "skills"
    answer = client.post("/profile/gap-fill", json={"question_id": question_id, "answer": "Boston, MA"}, headers=headers)
    assert answer.status_code == 200, answer.text


def test_recommendations_and_assessment_flow():
    payload = {"email": "candidate2@example.com", "password": "secret123", "full_name": "Alex Candidate"}
    res = client.post("/auth/register", json=payload)
    assert res.status_code == 200, res.text

    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    resume_text = (
        "Alex Candidate\n"
        "alex@example.com\n"
        "Skills: Python, SQL, FastAPI, Docker, Redis, AWS\n"
        "Education: B.Sc. Computer Science\n"
        "Experience: Backend Engineer at StartupX\n"
        "Projects: Built microservices and APIs"
    )
    with client:
        pass
    upload = client.post(
        "/resume/upload",
        files={"file": ("resume.txt", resume_text.encode("utf-8"), "text/plain")},
        headers=headers,
    )
    assert upload.status_code == 200, upload.text

    recommendations = client.get("/recommendations", headers=headers)
    assert recommendations.status_code == 200, recommendations.text
    roles = recommendations.json()["recommendations"]
    assert roles and roles[0]["role_id"]

    selected = client.post("/profile/role-preferences", json={"role_ids": [roles[0]["role_id"]]}, headers=headers)
    assert selected.status_code == 200, selected.text

    start = client.post("/assessments/start", json={"role_ids": [roles[0]["role_id"]]}, headers=headers)
    assert start.status_code == 200, start.text
    session_id = start.json()["session_id"]

    question_id = start.json()["current_question"]["question_id"]
    answer = client.post(f"/assessments/{session_id}/answer", json={"session_id": session_id, "answer_text": "Status codes communicate success or error states to the client."}, headers=headers)
    assert answer.status_code == 200, answer.text

    benchmark = client.get("/benchmark", headers=headers)
    assert benchmark.status_code == 200, benchmark.text
    assert benchmark.json()["benchmark"]["score"] >= 0
