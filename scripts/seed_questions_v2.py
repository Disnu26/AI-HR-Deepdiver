import asyncio
import sys
import os

sys.path.append(os.getcwd())

from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models import Question

async def seed_questions():
    questions_data = [
        # Explicit IDs provided by user, but usually safer to ignore ID and let DB assign if we want to avoid conflicts with unknown state.
        # However, to match user request exactly, we can try. 
        # But if ID 9 exists, it will fail.
        # Given "9" is likely next, I will OMIT ID and let it auto-increment to be safe, unless user strictly needs mapping.
        # The content is what matters for the interview flow.
        
        {
            "domain": "Machine learning",
            "topic": "Data Preparation",
            "base_question": "What are features in ML?",
            "expected_concept": "features are input variables or attributes used by the model to make predictions; feature engineering improves model performance by selecting/transforming them"
        },
        {
            "domain": "Machine learning",
            "topic": "Data Preparation",
            "base_question": "Difference between training, validation, and test sets",
            "expected_concept": "training set trains model, validation tunes hyperparameters, test set evaluates final performance; ensures unbiased assessment"
        },
        {
            "domain": "Machine learning",
            "topic": "Evaluation",
            "base_question": "What is cross-validation?",
            "expected_concept": "cross-validation splits data into k folds, trains on k-1 and tests on 1, repeats; averages results for robust performance estimate, reduces overfitting risk"
        },
        {
            "domain": "Machine learning",
            "topic": "Algorithms",
            "base_question": "What is linear regression?",
            "expected_concept": "linear regression models relationship between features and target as straight line, uses least squares to minimize error; assumes linearity, no multicollinearity"
        },
        {
            "domain": "Machine learning",
            "topic": "Algorithms",
            "base_question": "Difference between linear and logistic regression",
            "expected_concept": "linear predicts continuous values, logistic predicts probabilities for binary classification using sigmoid function; outputs bounded between 0 and 1"
        },
        {
            "domain": "Machine learning",
            "topic": "Optimization",
            "base_question": "What is gradient descent?",
            "expected_concept": "gradient descent iteratively updates model parameters by moving opposite to gradient of loss function; variants include batch, stochastic, mini-batch for efficiency"
        },
        {
            "domain": "Machine learning",
            "topic": "Neural Networks",
            "base_question": "What are activation functions?",
            "expected_concept": "activation functions introduce non-linearity in neural networks, e.g., ReLU (max(0,x)), sigmoid (1/(1+e^-x)); enable complex pattern learning"
        }
    ]

    async with AsyncSessionLocal() as session:
        print("Seeding new questions...")
        count = 0
        for q_data in questions_data:
            # Check if exists to avoid duplicates
            stmt = select(Question).where(Question.base_question == q_data["base_question"])
            result = await session.execute(stmt)
            existing = result.scalars().first()
            
            if not existing:
                new_q = Question(**q_data)
                session.add(new_q)
                count += 1
                try:
                    print(f"Added: {q_data['base_question']}")
                except:
                    pass
            else:
                try:
                    print(f"Skipped (Exists): {q_data['base_question']}")
                except:
                    pass
        
        await session.commit()
        print(f"Seeding Complete. Added {count} new questions.")

if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(seed_questions())
