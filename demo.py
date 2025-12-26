"""
Demo script for AI Interview System

Actually calls the API to display the interview process.
"""

import requests
import time

BASE_URL = "http://localhost:8000"

def print_separator():
    """Print separator line"""
    print("\n" + "=" * 70 + "\n")

def start_demo():
    """Start interview demo"""
    print_separator()
    print("🎯 AI Interview System Demo")
    print_separator()
    
    # 1. Start Interview
    print("📝 1. Starting Interview...")
    time.sleep(0.5)
    
    response = requests.post(
        f"{BASE_URL}/start_interview",
        json={
            "candidate_name": "Taro Yamada",
            "role": "Software Engineer"
        }
    )
    
    if response.status_code != 200:
        print(f"❌ Error: {response.status_code}")
        print(response.text)
        return
    
    data = response.json()
    session_id = data["session_id"]
    
    print(f"✅ Session ID: {session_id[:8]}...")
    print(f"\n📋 First Question:")
    print(f"   {data['question']['text']}")
    
    # Sample Answer List
    sample_answers = [
        "List comprehensions are a concise way to create lists in Python. Compared to normal for loops, the code is shorter and execution speed is faster. For example, it is used like [x*2 for x in range(10)].",
        "Database normalization is a technique to eliminate data redundancy and maintain integrity. First Normal Form eliminates repeating groups, Second Normal Form eliminates partial functional dependencies, and Third Normal Form eliminates transitive functional dependencies.",
        "In RESTful API design, resource-oriented design and proper use of HTTP methods are important. GET is used for retrieving resources, POST for creation, PUT for updates, and DELETE for deletion. Also, stateless design is a basic principle.",
        "Time complexity O(n) increases processing time in proportion to data amount n. For example, linear search of an array. O(n^2) increases in proportion to the square of n, such as bubble sort. The difference becomes significant with large amounts of data.",
        "Git Flow is a branching strategy that revolves around the main and develop branches. By using role-specific branches like feature, release, and hotfix, team development can be streamlined.",
        "Asynchronous processing is a method of executing the next process without waiting for the completion of the current process. Python's async/await is syntax for defining and executing asynchronous functions, allowing effective use of I/O wait time.",
        "The MVC pattern is a design pattern that separates into Model (data), View (display), and Controller (control). This realizes separation of concerns and improves maintainability and scalability.",
        "Unit testing is a method of testing individual functions independently. TDD (Test-Driven Development) allows for clarification of specifications and early bug detection by writing tests before implementation.",
        "Docker containers are a technology for packaging applications and their dependencies. Compared to virtual machines, they share the OS kernel, so they are lightweight, start fast, and have good resource efficiency.",
        "In user authentication, proper implementation of password hashing, HTTPS communication, and session management is important. Measures against SQL injection and XSS attacks, and introduction of two-factor authentication should also be considered."
    ]
    
    # 2. Answer questions in order
    print_separator()
    print("💬 2. Answering questions...")
    print_separator()
    
    question_count = 0
    
    for i, answer in enumerate(sample_answers, 1):
        time.sleep(0.5)
        
        print(f"\n[Answer {i}/10]")
        print(f"Answer: {answer[:60]}...")
        
        response = requests.post(
            f"{BASE_URL}/submit_answer",
            json={
                "session_id": session_id,
                "answer": answer
            }
        )
        
        if response.status_code != 200:
            print(f"❌ Error: {response.status_code}")
            break
        
        data = response.json()
        
        if "next_question" in data:
            print(f"\n📋 Next Question:")
            print(f"   {data['next_question']['text'][:80]}...")
            question_count = i
        elif "evaluation" in data:
            # Evaluation returned
            print_separator()
            print("🎓 3. Evaluation Result")
            print_separator()
            
            evaluation = data['evaluation']
            score = evaluation['score']
            feedback = evaluation['feedback']
            
            # Visualizing Score
            bar_length = 50
            filled = int(bar_length * score / 100)
            bar = "█" * filled + "░" * (bar_length - filled)
            
            print(f"\n📊 Score: {score}/100")
            print(f"   [{bar}] {score}%")
            print(f"\n💭 Feedback:")
            print(f"   {feedback}")
            
            # Emoji based on score
            if score >= 80:
                emoji = "🌟🌟🌟"
                grade = "Excellent"
            elif score >= 60:
                emoji = "🌟🌟"
                grade = "Good"
            elif score >= 40:
                emoji = "🌟"
                grade = "Passed"
            else:
                emoji = "📝"
                grade = "Needs Improvement"
            
            print(f"\nRating: {emoji} {grade}")
            
            print_separator()
            print("✅ Interview Completed!")
            print_separator()
            break
    
    # Statistics
    print(f"\n📈 Statistics:")
    print(f"   Questions Answered: {question_count + 1}")
    print(f"   Session ID: {session_id}")
    print(f"   Candidate Name: Taro Yamada")
    print(f"   Role: Software Engineer")
    print()


if __name__ == "__main__":
    try:
        # Check if server is running
        print("🔍 Checking API Server...")
        response = requests.get(f"{BASE_URL}/health", timeout=2)
        if response.status_code == 200:
            print("✅ API Server is running")
            start_demo()
        else:
            print("❌ Cannot connect to API Server")
    except requests.exceptions.RequestException as e:
        print("\n❌ Error: API Server is not running")
        print("\nPlease start the server with the following command:")
        print("  uvicorn app:app --reload")
        print("\nThen run this script in another terminal:")
        print("  python demo.py")
