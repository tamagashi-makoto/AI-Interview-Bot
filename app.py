"""
AI Interview Backend Service - FastAPI Implementation

This module provides the following features:
- POST /start_interview: Start interview session
- POST /submit_answer: Submit answer and get next question
- In-memory session management
- LLM-based evaluation (Ollama or Mock)
"""

import json
import os
import uuid
from typing import Dict, List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Settings
QUESTIONS_FILE = "interview_questions.json"
USE_OLLAMA = os.getenv("USE_OLLAMA", "false").lower() == "true"
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:4b")

# FastAPI Application
app = FastAPI(
    title="AI Interview Bot API",
    description="Text-based AI interview system",
    version="1.0.0"
)

# ==================== Data Models ====================

class Question(BaseModel):
    """Question Model"""
    id: str
    text: str
    topic: Optional[str] = None


class QuestionResponse(BaseModel):
    """Question Response Model (id and text only)"""
    id: str
    text: str


class Answer(BaseModel):
    """Answer Model"""
    question_id: str
    answer_text: str
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class InterviewSession(BaseModel):
    """Interview Session Model"""
    session_id: str
    candidate_name: str
    role: str
    asked_question_ids: List[str] = Field(default_factory=list)
    answers: List[Answer] = Field(default_factory=list)
    current_index: int = 0
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class Evaluation(BaseModel):
    """Evaluation Model"""
    score: int = Field(..., ge=0, le=100, description="Score (0-100)")
    feedback: str = Field(..., description="Strength/Weakness Feedback")


# ==================== Request/Response Models ====================

class StartInterviewRequest(BaseModel):
    """Start Interview Request"""
    candidate_name: str = Field(..., min_length=1, description="Candidate Name")
    role: str = Field(..., min_length=1, description="Role")


class StartInterviewResponse(BaseModel):
    """Start Interview Response"""
    session_id: str
    question: QuestionResponse


class SubmitAnswerRequest(BaseModel):
    """Submit Answer Request"""
    session_id: str
    answer: str = Field(..., min_length=1, description="Answer Text")


class SubmitAnswerResponseWithQuestion(BaseModel):
    """Submit Answer Response (Next Question Exists)"""
    next_question: QuestionResponse


class SubmitAnswerResponseWithEvaluation(BaseModel):
    """Submit Answer Response (Evaluation)"""
    evaluation: Evaluation


# ==================== In-Memory Storage ====================

# Question List (Loaded at startup)
questions: List[Question] = []

# Session Management (session_id -> InterviewSession)
sessions: Dict[str, InterviewSession] = {}


# ==================== Question Management ====================

def load_questions():
    """Load questions from JSON file"""
    global questions
    try:
        with open(QUESTIONS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            questions = [Question(**q) for q in data.get("questions", [])]
        print(f"✓ Loaded {len(questions)} questions")
    except FileNotFoundError:
        print(f"✗ Error: {QUESTIONS_FILE} not found")
        raise
    except json.JSONDecodeError as e:
        print(f"✗ Error: {QUESTIONS_FILE} JSON format invalid - {e}")
        raise


def get_question_by_index(index: int) -> Optional[Question]:
    """Get question by index"""
    if 0 <= index < len(questions):
        return questions[index]
    return None


# ==================== LLM Evaluator ====================

class MockEvaluator:
    """Mock Evaluator (When Ollama is unused)"""
    
    @staticmethod
    def evaluate(qa_pairs: List[tuple]) -> Evaluation:
        """
        Evaluate Q&A pairs
        
        Args:
            qa_pairs: List of tuples (question, answer)
            
        Returns:
            Evaluation result
        """
        # Score: Average length of all answers * 2, capped at 100
        total_length = sum(len(answer) for _, answer in qa_pairs)
        avg_length = total_length // len(qa_pairs) if qa_pairs else 0
        score = min(avg_length * 2, 100)
        
        # Feedback Generation
        if score >= 80:
            feedback = (
                "Excellent answer! Your answers are detailed and show deep technical understanding. "
                "You explained each question with concrete examples."
            )
        elif score >= 60:
            feedback = (
                "Good answer. Your answers were concise and to the point. "
                "Adding more specific examples or practical experience would improve the rating."
            )
        elif score >= 40:
            feedback = (
                "Basic understanding is shown, but more detailed explanation would be better. "
                "It is recommended to dig deeper into technical concepts."
            )
        else:
            feedback = (
                "Answers are too brief. You should explain each question in more detail. "
                "Explaining with concrete examples and implementation experience makes it easier to convey understanding."
            )
        
        return Evaluation(score=score, feedback=feedback)


class OllamaEvaluator:
    """Ollama Evaluator"""
    
    def __init__(self, model: str = OLLAMA_MODEL):
        self.model = model
        try:
            import ollama
            self.client = ollama.Client()
            print(f"✓ Initialized Ollama Evaluator (Model: {model})")
        except Exception as e:
            print(f"✗ Ollama Initialization Error: {e}")
            raise
    
    def evaluate(self, qa_pairs: List[tuple]) -> Evaluation:
        """
        Evaluate Q&A pairs
        
        Args:
            qa_pairs: List of tuples (question, answer)
            
        Returns:
            Evaluation result
        """
        # Create Prompt
        qa_text = "\n\n".join([
            f"[Question {i+1}] {q}\n[Answer] {a}"
            for i, (q, a) in enumerate(qa_pairs)
        ])
        
        prompt = f"""
Below are Q&A from a technical interview. Please evaluate the candidate's answers comprehensively.

{qa_text}

Please provide the evaluation in the following format:

1. Score: 0-100 numerical value (considering technical understanding, clarity of explanation, depth)
2. Feedback: Concisely summarize candidate's strengths and weaknesses (within 200 characters)

Output Format:
Score: [Number]
Feedback: [Text]
"""
        
        try:
            import ollama
            response = self.client.chat(
                model=self.model,
                messages=[{'role': 'user', 'content': prompt}]
            )
            
            # Parse response
            content = response['message']['content']
            
            # Extract score
            score = 70  # Default
            feedback = content
            
            for line in content.split('\n'):
                if 'Score' in line or 'score' in line.lower():
                    # Extract number
                    import re
                    numbers = re.findall(r'\d+', line)
                    if numbers:
                        score = min(int(numbers[0]), 100)
                elif 'Feedback' in line or 'feedback' in line.lower():
                    feedback = line.split(':', 1)[1].strip() if ':' in line else line
            
            return Evaluation(score=score, feedback=feedback)
            
        except Exception as e:
            print(f"✗ Ollama Evaluation Error: {e}")
            # Use Mock Evaluator as fallback
            return MockEvaluator.evaluate(qa_pairs)


# Select Evaluator
evaluator = OllamaEvaluator() if USE_OLLAMA else MockEvaluator()


# ==================== API Endpoints ====================

@app.on_event("startup")
async def startup_event():
    """Load questions at application startup"""
    load_questions()
    print(f"✓ API Server Started")
    print(f"  Evaluation Mode: {'Ollama' if USE_OLLAMA else 'Mock'}")


@app.get("/")
async def root():
    """Root Endpoint"""
    return {
        "message": "AI Interview Bot API",
        "version": "1.0.0",
        "endpoints": {
            "start_interview": "POST /start_interview",
            "submit_answer": "POST /submit_answer"
        }
    }


@app.post("/start_interview", response_model=StartInterviewResponse)
async def start_interview(request: StartInterviewRequest):
    """
    Start Interview Session
    
    - Generate new session ID
    - Save candidate info
    - Return first question
    """
    # Generate Session ID
    session_id = str(uuid.uuid4())
    
    # Get first question
    first_question = get_question_by_index(0)
    if not first_question:
        raise HTTPException(status_code=500, detail="Questions unavailable")
    
    # Create Session
    session = InterviewSession(
        session_id=session_id,
        candidate_name=request.candidate_name,
        role=request.role,
        asked_question_ids=[first_question.id],
        current_index=0
    )
    
    sessions[session_id] = session
    
    return StartInterviewResponse(
        session_id=session_id,
        question=QuestionResponse(id=first_question.id, text=first_question.text)
    )


@app.post("/submit_answer")
async def submit_answer(request: SubmitAnswerRequest):
    """
    Submit Answer
    
    - Save answer to session
    - Return next question if exists
    - Return evaluation if it was the last question
    
    Requirement 4 Compliance:
    - Return HTTP 400 for invalid session_id
    - Return HTTP 400 for out-of-order calls (e.g. already finished session)
    """
    # Check Session (HTTP 400 if invalid session_id)
    session = sessions.get(request.session_id)
    if not session:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid session_id: {request.session_id}"
        )
    
    # Detect out-of-order calls
    # If all questions already answered
    if session.current_index >= len(questions):
        raise HTTPException(
            status_code=400,
            detail="This interview session has already been completed. Please start a new session."
        )
    
    # Check consistency of answer count and question index
    if len(session.answers) != session.current_index:
        raise HTTPException(
            status_code=400,
            detail=f"Out-of-order call. Expected answer count: {session.current_index}, Actual answer count: {len(session.answers)}"
        )
    
    # Get current question
    current_question = get_question_by_index(session.current_index)
    if not current_question:
        raise HTTPException(status_code=500, detail="Question not found")
    
    # Save Answer
    answer = Answer(
        question_id=current_question.id,
        answer_text=request.answer
    )
    session.answers.append(answer)
    
    # Next Question Index
    next_index = session.current_index + 1
    
    # If questions remain
    if next_index < len(questions):
        next_question = get_question_by_index(next_index)
        if not next_question:
            raise HTTPException(status_code=500, detail="Next question not found")
        
        # Update Session
        session.current_index = next_index
        session.asked_question_ids.append(next_question.id)
        
        return SubmitAnswerResponseWithQuestion(
            next_question=QuestionResponse(id=next_question.id, text=next_question.text)
        )
    
    # If it was the last question - Execute Evaluation
    else:
        # Update session to completed state
        session.current_index = next_index
        
        # Create Q&A pairs
        qa_pairs = []
        for ans in session.answers:
            q = next((q for q in questions if q.id == ans.question_id), None)
            if q:
                qa_pairs.append((q.text, ans.answer_text))
        
        # Execute Evaluation
        evaluation = evaluator.evaluate(qa_pairs) if USE_OLLAMA else MockEvaluator.evaluate(qa_pairs)
        
        return SubmitAnswerResponseWithEvaluation(
            evaluation=evaluation
        )


@app.get("/health")
async def health_check():
    """Health Check"""
    return {
        "status": "healthy",
        "questions_loaded": len(questions),
        "active_sessions": len(sessions)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
