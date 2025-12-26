"""
Ollama面接システムの簡易テストコード

このモジュールは以下の機能を提供します:
- JSONファイルから面接質問を読み込み
- インメモリでセッション状態を管理
- Ollamaを使用した回答の評価
"""

import json
import os
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime
from dotenv import load_dotenv
import ollama

# 環境変数の読み込み
load_dotenv()

# 設定
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:4b")
QUESTIONS_FILE = "interview_questions.json"


@dataclass
class Question:
    """面接質問のデータモデル"""
    id: str
    text: str
    topic: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Question':
        """辞書からQuestionオブジェクトを生成"""
        return cls(
            id=data["id"],
            text=data["text"],
            topic=data.get("topic")
        )


@dataclass
class Answer:
    """候補者の回答データモデル"""
    question_id: str
    answer_text: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    evaluation: Optional[str] = None


@dataclass
class InterviewSession:
    """面接セッションのデータモデル"""
    session_id: str
    asked_question_ids: List[str] = field(default_factory=list)
    answers: List[Answer] = field(default_factory=list)
    current_index: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def add_answer(self, question_id: str, answer_text: str, evaluation: Optional[str] = None):
        """回答を追加"""
        answer = Answer(
            question_id=question_id,
            answer_text=answer_text,
            evaluation=evaluation
        )
        self.answers.append(answer)
        if question_id not in self.asked_question_ids:
            self.asked_question_ids.append(question_id)
        self.current_index += 1

    def get_next_question_index(self) -> int:
        """次の質問のインデックスを取得"""
        return self.current_index


class QuestionManager:
    """質問管理クラス"""

    def __init__(self, questions_file: str = QUESTIONS_FILE):
        """
        質問マネージャーの初期化

        Args:
            questions_file: 質問が保存されているJSONファイルのパス
        """
        self.questions: List[Question] = []
        self.load_questions(questions_file)

    def load_questions(self, questions_file: str):
        """JSONファイルから質問を読み込み"""
        try:
            with open(questions_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.questions = [
                    Question.from_dict(q) for q in data.get("questions", [])
                ]
            print(f"✓ {len(self.questions)}個の質問を読み込みました")
        except FileNotFoundError:
            print(f"✗ エラー: {questions_file} が見つかりません")
            raise
        except json.JSONDecodeError:
            print(f"✗ エラー: {questions_file} のJSON形式が不正です")
            raise

    def get_question_by_id(self, question_id: str) -> Optional[Question]:
        """IDで質問を取得"""
        for q in self.questions:
            if q.id == question_id:
                return q
        return None

    def get_question_by_index(self, index: int) -> Optional[Question]:
        """インデックスで質問を取得"""
        if 0 <= index < len(self.questions):
            return self.questions[index]
        return None

    def get_all_questions(self) -> List[Question]:
        """すべての質問を取得"""
        return self.questions


class SessionManager:
    """セッション管理クラス（インメモリ）"""

    def __init__(self):
        """セッションマネージャーの初期化"""
        self.sessions: Dict[str, InterviewSession] = {}

    def create_session(self, session_id: str) -> InterviewSession:
        """新しいセッションを作成"""
        session = InterviewSession(session_id=session_id)
        self.sessions[session_id] = session
        print(f"✓ セッション {session_id} を作成しました")
        return session

    def get_session(self, session_id: str) -> Optional[InterviewSession]:
        """セッションを取得"""
        return self.sessions.get(session_id)

    def delete_session(self, session_id: str):
        """セッションを削除"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            print(f"✓ セッション {session_id} を削除しました")


class OllamaEvaluator:
    """Ollamaを使用した回答評価クラス"""

    def __init__(self, model: str = OLLAMA_MODEL):
        """
        評価器の初期化

        Args:
            model: 使用するOllamaモデル名
        """
        self.model = model
        self.client = ollama.Client()

    def evaluate_answer(self, question: Question, answer: str) -> str:
        """
        回答を評価

        Args:
            question: 質問オブジェクト
            answer: 候補者の回答

        Returns:
            評価結果のテキスト
        """
        prompt = f"""
あなたは技術面接官です。以下の質問と候補者の回答を評価してください。

【質問トピック】: {question.topic or "一般"}
【質問】: {question.text}

【候補者の回答】:
{answer}

以下の観点で評価してください：
1. 回答の正確性
2. 理解の深さ
3. 説明の明確さ
4. 改善点

簡潔に評価してください（200文字以内）。
"""

        try:
            response = self.client.chat(
                model=self.model,
                messages=[
                    {
                        'role': 'user',
                        'content': prompt,
                    },
                ]
            )
            evaluation = response['message']['content']
            return evaluation.strip()
        except Exception as e:
            print(f"✗ Ollama評価エラー: {e}")
            return f"評価エラー: {str(e)}"


# ==================== テストコード ====================

def run_interview_test():
    """面接システムの簡易テスト"""

    print("=" * 60)
    print("Ollama面接システム - テスト開始")
    print("=" * 60)
    print()

    # 1. 質問マネージャーの初期化
    print("1. 質問の読み込み")
    print("-" * 60)
    qm = QuestionManager()
    print(f"   利用可能な質問数: {len(qm.get_all_questions())}")
    print()

    # 2. セッションマネージャーの初期化
    print("2. セッション管理")
    print("-" * 60)
    sm = SessionManager()
    session = sm.create_session("test-session-001")
    print(f"   セッションID: {session.session_id}")
    print(f"   作成日時: {session.created_at}")
    print()

    # 3. Ollama評価器の初期化
    print("3. Ollama評価器の初期化")
    print("-" * 60)
    evaluator = OllamaEvaluator(model=OLLAMA_MODEL)
    print(f"   使用モデル: {OLLAMA_MODEL}")
    print()

    # 4. 質問の取得とテスト回答
    print("4. 面接シミュレーション")
    print("-" * 60)

    # 最初の3つの質問でテスト
    test_answers = [
        "リスト内包表記は、forループを1行で記述できる構文です。コードが簡潔になり、実行速度も速くなる利点があります。",
        "正規化はデータの冗長性を排除する手法です。第一正規形は繰り返しをなくし、第二正規形は部分関数従属を排除し、第三正規形は推移的関数従属を排除します。",
        "RESTful APIでは、GETはリソースの取得、POSTは新規作成、PUTは更新、DELETEは削除に使います。ステートレスな設計が重要です。"
    ]

    for i in range(min(3, len(qm.get_all_questions()))):
        question = qm.get_question_by_index(i)
        if not question:
            continue

        print(f"\n質問 {i+1}/{min(3, len(qm.get_all_questions()))}")
        print(f"トピック: {question.topic}")
        print(f"質問: {question.text}")
        print()

        # テスト回答
        test_answer = test_answers[i] if i < len(test_answers) else "わかりません。"
        print(f"候補者の回答: {test_answer}")
        print()

        # Ollamaで評価
        print("評価中...")
        evaluation = evaluator.evaluate_answer(question, test_answer)
        print(f"評価結果:\n{evaluation}")
        print()

        # セッションに回答を保存
        session.add_answer(question.id, test_answer, evaluation)

    # 5. セッション状態の確認
    print("5. セッション状態")
    print("-" * 60)
    print(f"   回答済み質問数: {len(session.answers)}")
    print(f"   質問ID履歴: {session.asked_question_ids}")
    print(f"   現在のインデックス: {session.current_index}")
    print()

    # 6. セッションデータの表示
    print("6. 保存された回答データ")
    print("-" * 60)
    for idx, answer in enumerate(session.answers, 1):
        print(f"\n回答 {idx}:")
        print(f"  質問ID: {answer.question_id}")
        print(f"  回答: {answer.answer_text[:50]}...")
        print(f"  評価: {answer.evaluation[:100] if answer.evaluation else 'なし'}...")
        print(f"  タイムスタンプ: {answer.timestamp}")

    print()
    print("=" * 60)
    print("テスト完了")
    print("=" * 60)


if __name__ == "__main__":
    try:
        run_interview_test()
    except Exception as e:
        print(f"\n✗ エラーが発生しました: {e}")
        import traceback
        traceback.print_exc()
