import openai
import os
import logging
from typing import List, Dict, Optional
import json
from functools import lru_cache

class QuestionService:
    def __init__(self):
        openai.api_key = os.getenv("OPENAI_API_KEY")
        self.model = "gpt-4"  # or "gpt-3.5-turbo" for cost efficiency
    
    @lru_cache(maxsize=100)
    async def generate_questions(self, transcription_text: str, 
                               context: Optional[str] = None) -> List[Dict]:
        """
        Generate reflexive questions based on medical transcription
        """
        try:
            prompt = self._create_question_prompt(transcription_text, context)
            
            response = await openai.ChatCompletion.acreate(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a medical assistant helping doctors during patient encounters. Generate relevant, reflexive questions based on the conversation to ensure comprehensive medical assessment."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            questions_text = response.choices[0].message.content.strip()
            return self._parse_questions(questions_text)
            
        except Exception as e:
            logging.error(f"Question generation error: {str(e)}")
            return []
    
    def _create_question_prompt(self, transcription: str, context: Optional[str]) -> str:
        """Create prompt for question generation"""
        base_prompt = """
        Based on the following medical conversation transcript, generate 3-5 specific, 
        reflexive questions that a doctor should consider asking to ensure comprehensive 
        medical assessment. Focus on:
        
        1. Clarifying symptoms or concerns mentioned
        2. Exploring related medical history
        3. Assessing risk factors
        4. Considering differential diagnoses
        5. Ensuring patient understanding and compliance
        
        Return the questions as a JSON array of objects with 'question' and 'category' fields.
        
        Transcript: {transcription}
        """
        
        if context:
            base_prompt += f"\nAdditional Context: {context}"
            
        return base_prompt.format(transcription=transcription)
    
    def _parse_questions(self, questions_text: str) -> List[Dict]:
        """Parse generated questions from text response"""
        try:
            # Try to parse as JSON
            questions = json.loads(questions_text)
            if isinstance(questions, list):
                return questions
        except json.JSONDecodeError:
            # Fallback: simple text parsing
            questions = []
            lines = questions_text.split('\n')
            for line in lines:
                line = line.strip()
                if line and line[0].isdigit() and '. ' in line:
                    question = line.split('. ', 1)[1]
                    questions.append({
                        "question": question,
                        "category": "general"
                    })
            return questions
        
        return []