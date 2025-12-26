"""
AI Interview Backend API Tests

pytest implementation - Requirement 5 compliance
"""

import pytest
from fastapi.testclient import TestClient
from app import app, sessions, questions, load_questions

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_and_teardown():
    """Clear sessions before/after each test"""
    # Setup
    sessions.clear()
    # Load questions only if not loaded (should be loaded at app startup)
    if len(questions) == 0:
        load_questions()
    
    yield
    
    # Cleanup
    sessions.clear()


class TestHealthCheck:
    """Health Check Tests"""
    
    def test_health_endpoint(self):
        """Health check endpoint works normally"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "questions_loaded" in data
        assert "active_sessions" in data


class TestStartInterview:
    """Start Interview Tests"""
    
    def test_start_interview_success(self):
        """Start interview works normally"""
        response = client.post(
            "/start_interview",
            json={
                "candidate_name": "Taro Yamada",
                "role": "Software Engineer"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify Response
        assert "session_id" in data
        assert "question" in data
        assert "id" in data["question"]
        assert "text" in data["question"]
        
        # Confirm session creation
        assert data["session_id"] in sessions
    
    def test_start_interview_missing_fields(self):
        """Error if required fields missing"""
        response = client.post(
            "/start_interview",
            json={"candidate_name": "Taro Yamada"}
        )
        
        assert response.status_code == 422  # Validation Error
    
    def test_start_interview_empty_name(self):
        """Error if name is empty"""
        response = client.post(
            "/start_interview",
            json={
                "candidate_name": "",
                "role": "Engineer"
            }
        )
        
        assert response.status_code == 422  # Validation Error


class TestSubmitAnswer:
    """Submit Answer Tests"""
    
    def test_submit_answer_next_question(self):
        """Next question is returned after submitting answer"""
        # Start Interview First
        start_response = client.post(
            "/start_interview",
            json={
                "candidate_name": "Taro Yamada",
                "role": "Engineer"
            }
        )
        session_id = start_response.json()["session_id"]
        
        # Submit Answer
        response = client.post(
            "/submit_answer",
            json={
                "session_id": session_id,
                "answer": "List comprehensions are a concise way to create lists."
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Next question returned
        assert "next_question" in data
        assert "id" in data["next_question"]
        assert "text" in data["next_question"]
    
    def test_submit_answer_invalid_session(self):
        """
        Requirement 5 - Error Flow: Execute submit_answer with invalid session_id
        Confirm HTTP 400 error is returned
        """
        response = client.post(
            "/submit_answer",
            json={
                "session_id": "invalid-session-id-12345",
                "answer": "Test Answer"
            }
        )
        
        assert response.status_code == 400
        assert "Invalid session_id" in response.json()["detail"]
    
    def test_submit_answer_empty_answer(self):
        """Error if answer is empty"""
        # Start Interview
        start_response = client.post(
            "/start_interview",
            json={
                "candidate_name": "Taro Yamada",
                "role": "Engineer"
            }
        )
        session_id = start_response.json()["session_id"]
        
        # Submit Empty Answer
        response = client.post(
            "/submit_answer",
            json={
                "session_id": session_id,
                "answer": ""
            }
        )
        
        assert response.status_code == 422  # Validation Error


class TestFullInterview:
    """Full Interview Flow Tests"""
    
    def test_complete_interview_flow(self):
        """
        Requirement 5 - Normal Flow: Start -> Answer all -> Evaluation
        Test complete flow from start to evaluation
        """
        # 1. Start Interview
        start_response = client.post(
            "/start_interview",
            json={
                "candidate_name": "Taro Yamada",
                "role": "Software Engineer"
            }
        )
        
        assert start_response.status_code == 200
        session_id = start_response.json()["session_id"]
        
        # 2. Answer all questions
        question_count = len(questions)
        
        for i in range(question_count):
            response = client.post(
                "/submit_answer",
                json={
                    "session_id": session_id,
                    "answer": f"This is a detailed answer to question {i+1}. To show technical understanding, I will explain with concrete examples."
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            # Non-last questions return next question
            if i < question_count - 1:
                assert "next_question" in data
                assert "evaluation" not in data
            else:
                # Last question returns evaluation
                assert "evaluation" in data
                assert "next_question" not in data
                
                # Verification of evaluation
                evaluation = data["evaluation"]
                assert "score" in evaluation
                assert "feedback" in evaluation
                assert 0 <= evaluation["score"] <= 100
                assert isinstance(evaluation["feedback"], str)
                assert len(evaluation["feedback"]) > 0


class TestSessionSeparation:
    """Session Separation Tests (Requirement 4)"""
    
    def test_multiple_sessions_are_separate(self):
        """Confirm multiple sessions are correctly separated"""
        # Start Session 1
        response1 = client.post(
            "/start_interview",
            json={
                "candidate_name": "Candidate A",
                "role": "Engineer"
            }
        )
        session_id_1 = response1.json()["session_id"]
        
        # Start Session 2
        response2 = client.post(
            "/start_interview",
            json={
                "candidate_name": "Candidate B",
                "role": "Designer"
            }
        )
        session_id_2 = response2.json()["session_id"]
        
        # Confirm different session IDs
        assert session_id_1 != session_id_2
        
        # Answer in Session 1
        client.post(
            "/submit_answer",
            json={
                "session_id": session_id_1,
                "answer": "Session 1 Answer 1"
            }
        )
        
        # Answer in Session 2
        client.post(
            "/submit_answer",
            json={
                "session_id": session_id_2,
                "answer": "Session 2 Answer 1"
            }
        )
        
        # Check state of each session
        assert session_id_1 in sessions
        assert session_id_2 in sessions
        assert sessions[session_id_1].candidate_name == "Candidate A"
        assert sessions[session_id_2].candidate_name == "Candidate B"
        assert len(sessions[session_id_1].answers) == 1
        assert len(sessions[session_id_2].answers) == 1


class TestRootEndpoint:
    """Root Endpoint Tests"""
    
    def test_root_endpoint(self):
        """Root endpoint returns information"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "endpoints" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
