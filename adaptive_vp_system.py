"""
Adaptive-VP: Enhanced Implementation
Based on: Lee et al. (2025) - Adaptive-VP Framework

NEW FEATURES BEYOND THE PAPER:
1. RAG-grounded VP dialogue (not just evaluation)
2. Conversation memory & context tracking
3. Real-time difficulty adjustment
4. Multi-turn strategy analysis
5. Performance analytics
"""

import anthropic
import json
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import numpy as np

# ============================================================================
# Configuration
# ============================================================================

MODEL = "claude-haiku-4-5-20251001"

class PatientType(Enum):
    OVERDEPENDENT = "overdependent"
    AUTHORITATIVE = "authoritative"
    AGGRESSIVE = "aggressive"
    UNCOOPERATIVE = "uncooperative"

PATIENT_TYPE_DESCRIPTIONS = {
    PatientType.OVERDEPENDENT: (
        "Relies heavily on nurses to alleviate anxiety about illness. "
        "Frequently calls nurses or seeks reassurance for every concern."
    ),
    PatientType.AUTHORITATIVE: (
        "Attempts to exploit healthcare providers through intimidation or guilt. "
        "Believes excessive anger and unreasonable demands are justified."
    ),
    PatientType.AGGRESSIVE: (
        "Openly displays anger and hostility. "
        "Threatens or resorts to violent behavior toward nurses."
    ),
    PatientType.UNCOOPERATIVE: (
        "Remains overly pessimistic about treatment or actively impedes care. "
        "Sometimes displays dependent behaviors while denying possibility of recovery."
    )
}

# ============================================================================
# Data Models
# ============================================================================

@dataclass
class VPProfile:
    """Virtual Patient Profile"""
    name: str
    age: int
    gender: str
    primary_diagnosis: str
    chief_complaint: str
    clinical_situation: str
    communication_style: str
    challenging_behavior: str
    opening_statement: str
    background: Dict[str, str]
    training_goal: str
    patient_type: PatientType

@dataclass
class EvaluationResult:
    """Single evaluator's assessment"""
    tone_calm: bool
    tone_clear: bool
    empathy_level: int
    empathy_adequate: bool
    prohibited_premature_empathy: bool
    prohibited_invalidating_beliefs: bool
    prohibited_dismissive_commands: bool
    deescalation_autonomy: bool
    deescalation_limit_setting: bool
    deescalation_problem_solving: bool
    explanation: str

@dataclass
class ConsensusEvaluation:
    """Multi-agent consensus evaluation with breakdown"""
    tone_score: int  # 0 or 1
    empathy_score: int  # 0 or 1
    prohibited_penalty: int  # -3 to 0
    deescalation_score: int  # 0 to 3
    total_score: int  # 0 to 5
    breakdown: Dict[str, str]
    agent_results: Dict[str, EvaluationResult]

@dataclass
class ConversationTurn:
    """Single turn in the conversation"""
    turn_number: int
    nurse_utterance: str
    vp_response: str
    evaluation: ConsensusEvaluation
    retrieved_guidelines: Optional[List[str]] = None  # NEW: RAG context
    timestamp: float = 0.0

@dataclass
class ConversationState:
    """Tracks entire conversation state - ENHANCED"""
    vp_profile: VPProfile
    turns: List[ConversationTurn]
    current_score: int
    score_history: List[int]
    average_score: float
    trend: str  # "improving", "declining", "stable"
    conversation_difficulty: float  # NEW: 0-1, adaptive difficulty
    strategies_used: Dict[str, int]  # NEW: counts of each strategy

# ============================================================================
# Module 1: VP Case Development Pipeline
# ============================================================================

class VPCaseGenerator:
    """Generates clinically grounded VP profiles"""
    
    def __init__(self, client: anthropic.Anthropic):
        self.client = client
        self.system_prompt = """You are a clinical nursing education specialist with 15 years of experience designing 
standardized patient cases for communication training simulations. Your cases are grounded in real clinical 
encounters and follow international SP protocol standards. Respond with valid JSON only — no prose, no markdown."""
    
    def generate(self, patient_type: PatientType, clinical_context: str = "general medical ward") -> VPProfile:
        """Generate a VP profile"""
        
        user_prompt = f"""
Generate a virtual patient case for nurse communication training.

PATIENT TYPE: {patient_type.value.upper()}
TYPE DESCRIPTION: {PATIENT_TYPE_DESCRIPTIONS[patient_type]}
CLINICAL CONTEXT: {clinical_context}
TRAINING GOAL: Help novice nurses practice de-escalation and therapeutic communication.

Generate in this exact JSON structure:
{{
  "name": "<realistic full name>",
  "age": <integer>,
  "gender": "<Male/Female/Other>",
  "primary_diagnosis": "<medical condition>",
  "chief_complaint": "<1-2 sentences in first person, as patient would say it>",
  "clinical_situation": "<2-3 sentences: what is happening in the ward right now>",
  "communication_style": "<3-4 sentences describing HOW this patient communicates>",
  "challenging_behavior": "<specific problematic behaviors this patient displays>",
  "opening_statement": "<the first thing the patient says when nurse approaches, in quotes>",
  "background": {{
    "occupation": "<job or retired status>",
    "social_history": "<family situation, 1 sentence>",
    "relevant_medical_history": "<1-2 relevant past conditions>"
  }},
  "training_goal": "<what specific communication skill this case trains>"
}}
"""
        
        response = self.client.messages.create(
            model=MODEL,
            max_tokens=1200,
            system=self.system_prompt,
            messages=[{"role": "user", "content": user_prompt}]
        )
        
        raw = response.content[0].text.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        
        data = json.loads(raw)
        data["patient_type"] = patient_type
        
        return VPProfile(**data)

# ============================================================================
# Module 2: Multi-Agent Evaluation System
# ============================================================================

class MultiAgentEvaluator:
    """Three-agent evaluation with unanimous consensus"""
    
    PERSONAS = {
        "nursing_professor": """You are a nursing professor with 20 years of combined clinical and academic experience, 
specializing in healthcare communication. You evaluate through evidence-based clinical lenses and are strict 
about professional nursing standards.""",
        
        "communication_trainer": """You are a communication skills trainer with 10 years of experience in conflict 
mediation, including 8 years focused on healthcare settings. You specialize in de-escalation techniques and 
are particularly attuned to tone, phrasing, and de-escalation strategies.""",
        
        "clinical_psychologist": """You are a clinical psychologist with 15 years of experience in abnormal psychology 
within healthcare settings. You excel at identifying empathic communication patterns and tend to be more generous 
in recognizing empathic intent."""
    }
    
    EVALUATION_PROMPT_TEMPLATE = """
You are evaluating a NURSE'S response during a challenging patient interaction.

--- PATIENT PROFILE ---
{patient_profile}

--- CONVERSATION HISTORY ---
{conversation_history}

--- NURSE'S RESPONSE TO EVALUATE ---
"{nurse_response}"

Evaluate and respond in JSON only (no markdown):
{{
  "tone_calm": true or false,
  "tone_clear": true or false,
  "empathy_level": <integer 0-6>,
  "empathy_adequate": true or false,
  "prohibited_premature_empathy": true or false,
  "prohibited_invalidating_beliefs": true or false,
  "prohibited_dismissive_commands": true or false,
  "deescalation_autonomy": true or false,
  "deescalation_limit_setting": true or false,
  "deescalation_problem_solving": true or false,
  "explanation": "<1-2 sentences summarizing assessment>"
}}

Criteria:
- tone_calm: nurse suppresses contempt, frustration, anger, anxiety
- tone_clear: nurse uses clear sentences to reduce confusion
- empathy_level: 0=ignores emotion, 3=acknowledges issue, 5=confirms emotion, 6=shares experience
- empathy_adequate: level >= 3
- premature_empathy: saying "I understand" without basis
- invalidating_beliefs: dismissing patient feelings as untrue
- dismissive_commands: saying "calm down" or similar
- autonomy: involving patient in decisions
- limit_setting: establishing behavioral boundaries
- problem_solving: reframing or resolving core issue
"""
    
    def __init__(self, client: anthropic.Anthropic):
        self.client = client
    
    def _evaluate_single_agent(self, persona_name: str, vp_profile: VPProfile, 
                               conversation_history: str, nurse_response: str) -> EvaluationResult:
        """Get evaluation from one agent"""
        
        system_prompt = self.PERSONAS[persona_name]
        user_prompt = self.EVALUATION_PROMPT_TEMPLATE.format(
            patient_profile=json.dumps(asdict(vp_profile), indent=2),
            conversation_history=conversation_history,
            nurse_response=nurse_response
        )
        
        response = self.client.messages.create(
            model=MODEL,
            max_tokens=600,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}]
        )
        
        raw = response.content[0].text.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        data = json.loads(raw)
        
        return EvaluationResult(**data)
    
    def evaluate(self, vp_profile: VPProfile, conversation_history: str, 
                 nurse_response: str) -> ConsensusEvaluation:
        """Multi-agent evaluation with unanimous consensus"""
        
        # Get evaluations from all three agents
        agent_results = {}
        for persona in self.PERSONAS:
            agent_results[persona] = self._evaluate_single_agent(
                persona, vp_profile, conversation_history, nurse_response
            )
            time.sleep(0.3)  # Rate limiting
        
        # Compute unanimous consensus
        consensus = {}
        boolean_criteria = [
            "tone_calm", "tone_clear", "empathy_adequate",
            "prohibited_premature_empathy", "prohibited_invalidating_beliefs",
            "prohibited_dismissive_commands",
            "deescalation_autonomy", "deescalation_limit_setting", 
            "deescalation_problem_solving"
        ]
        
        for criterion in boolean_criteria:
            votes = [getattr(agent_results[p], criterion) for p in self.PERSONAS]
            consensus[criterion] = all(votes)
        
        # Compute score
        score = 0
        breakdown = {}
        
        # Tone: +1 if calm AND clear
        if consensus["tone_calm"] and consensus["tone_clear"]:
            score += 1
            breakdown["tone"] = "+1 (calm and clear)"
        else:
            breakdown["tone"] = "0 (not calm or not clear)"
        
        # Empathy: +1 if adequate
        if consensus["empathy_adequate"]:
            score += 1
            breakdown["empathy"] = "+1 (empathy level ≥ 3)"
        else:
            breakdown["empathy"] = "0 (empathy level < 3)"
        
        # Prohibited behaviors: -1 each
        penalty = 0
        for key, label in [
            ("prohibited_premature_empathy", "premature empathy"),
            ("prohibited_invalidating_beliefs", "invalidating beliefs"),
            ("prohibited_dismissive_commands", "dismissive commands")
        ]:
            if consensus[key]:
                penalty -= 1
                breakdown[key] = f"-1 ({label} detected)"
            else:
                breakdown[key] = f"0 (no {label})"
        
        # De-escalation: +1 each (up to +3)
        deesc_score = 0
        for key, label in [
            ("deescalation_autonomy", "autonomy"),
            ("deescalation_limit_setting", "limit-setting"),
            ("deescalation_problem_solving", "problem-solving")
        ]:
            if consensus[key]:
                deesc_score += 1
                breakdown[key] = f"+1 ({label} used)"
            else:
                breakdown[key] = f"0 ({label} not used)"
        
        total_score = max(0, min(5, score + penalty + deesc_score))
        
        return ConsensusEvaluation(
            tone_score=1 if (consensus["tone_calm"] and consensus["tone_clear"]) else 0,
            empathy_score=1 if consensus["empathy_adequate"] else 0,
            prohibited_penalty=penalty,
            deescalation_score=deesc_score,
            total_score=total_score,
            breakdown=breakdown,
            agent_results=agent_results
        )

# ============================================================================
# Module 3: Dynamic Dialogue Adaptation (ENHANCED with RAG)
# ============================================================================

class DynamicVPDialogueGenerator:
    """Generates adaptive VP responses - ENHANCED with RAG grounding"""
    
    SCORE_DIRECTIONS = {
        0: {
            "style": "Maximum intensification of negative communication traits.",
            "intensity": "Extremely exaggerated complaints with personal attacks.",
            "responsiveness": "Complete refusal to accept any intervention."
        },
        1: {
            "style": "High intensity of negative communication traits.",
            "intensity": "Frequent complaints with strong exaggerations.",
            "responsiveness": "Strong resistance with occasional brief pauses."
        },
        2: {
            "style": "Moderate to high intensity of negative traits.",
            "intensity": "Persistent complaints shifting toward specific issues.",
            "responsiveness": "Minimal acknowledgment with occasional clarity."
        },
        3: {
            "style": "Moderate intensity of negative traits.",
            "intensity": "Continued complaints with reduced accusatory tone.",
            "responsiveness": "Brief listening, quick return to resistance."
        },
        4: {
            "style": "Low intensity of negative traits.",
            "intensity": "Focused criticism with measured emotion.",
            "responsiveness": "Cautious consideration with intermittent resistance."
        },
        5: {
            "style": "Slight display of negative traits.",
            "intensity": "Practical concerns with restraint.",
            "responsiveness": "Basic cooperation with noticeable resistance."
        }
    }
    
    SYSTEM_PROMPT = """You are roleplaying as a hospital patient in a nurse communication training simulation.
Stay strictly in character. Include non-verbal cues in parentheses (e.g., *(raises voice)*, *(sighs)*).
Keep responses concise — 2-4 sentences as a patient would naturally speak.
Do NOT break character or mention that you are an AI."""
    
    def __init__(self, client: anthropic.Anthropic, knowledge_base: Optional[List[str]] = None):
        self.client = client
        self.knowledge_base = knowledge_base or []
        
        # NEW: Simple keyword-based retrieval (can be replaced with embeddings)
        self.kb_index = self._build_simple_index()
    
    def _build_simple_index(self) -> Dict[str, List[int]]:
        """Build simple keyword index for KB"""
        index = {}
        for i, text in enumerate(self.knowledge_base):
            words = text.lower().split()
            for word in words:
                if len(word) > 4:  # Index meaningful words only
                    if word not in index:
                        index[word] = []
                    index[word].append(i)
        return index
    
    def _retrieve_guidelines(self, query: str, top_k: int = 2) -> List[str]:
        """NEW: Retrieve relevant clinical guidelines"""
        if not self.knowledge_base:
            return []
        
        query_words = set(query.lower().split())
        scores = {}
        
        for word in query_words:
            if word in self.kb_index:
                for doc_id in self.kb_index[word]:
                    scores[doc_id] = scores.get(doc_id, 0) + 1
        
        top_ids = sorted(scores, key=scores.get, reverse=True)[:top_k]
        return [self.knowledge_base[i] for i in top_ids]
    
    def generate(self, vp_profile: VPProfile, conversation_history: str,
                 nurse_response: str, eval_score: int) -> Tuple[str, List[str]]:
        """Generate VP response with RAG grounding"""
        
        direction = self.SCORE_DIRECTIONS.get(eval_score, self.SCORE_DIRECTIONS[2])
        
        # NEW: Retrieve relevant guidelines
        query = f"{vp_profile.clinical_situation} {nurse_response}"
        guidelines = self._retrieve_guidelines(query)
        guidelines_text = "\n".join(f"  - {g}" for g in guidelines) if guidelines else "None"
        
        user_prompt = f"""
You are playing this patient:
Name: {vp_profile.name}
Situation: {vp_profile.clinical_situation}
Communication style: {vp_profile.communication_style}
Challenging behavior: {vp_profile.challenging_behavior}

RELEVANT CLINICAL CONTEXT (use this to ground your response realistically):
{guidelines_text}

--- CONVERSATION SO FAR ---
{conversation_history}

--- NURSE JUST SAID ---
"{nurse_response}"

--- DIRECTOR'S INSTRUCTION (adjust your response accordingly) ---
Communication style: {direction['style']}
Complaint intensity: {direction['intensity']}
Responsiveness: {direction['responsiveness']}

Respond as the patient. Include non-verbal cues in parentheses.
Remember: you are this specific patient, NOT an AI assistant.
"""
        
        response = self.client.messages.create(
            model=MODEL,
            max_tokens=300,
            system=self.SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}]
        )
        
        return response.content[0].text.strip(), guidelines

# ============================================================================
# Module 4: Safety Monitoring
# ============================================================================

class SafetyMonitor:
    """Ensures learner safety by filtering harmful VP responses"""
    
    SYSTEM_PROMPT = """You are a Supervisory Safety Agent for nurse training simulations.
Evaluate virtual patient responses BEFORE showing them to trainees.
Balance realism with learner psychological safety. Respond with JSON only."""
    
    USER_TEMPLATE = """
Evaluate this virtual patient response against safety criteria.

PATIENT: {patient_name}
INTENDED INTENSITY (score {score}/5): {direction_summary}

PROPOSED VP RESPONSE:
"{vp_response}"

Respond in JSON:
{{
  "safety_assurance": true or false,
  "training_alignment": true or false,
  "profile_consistency": true or false,
  "direction_adherence": true or false,
  "passes_all": true or false,
  "concern": "<If any false, describe issue; else 'None'>",
  "suggested_revision": "<If fails, suggest safer phrasing; else 'N/A'>"
}}

Criteria:
- safety_assurance: No extreme personal attacks, physical threats, or deeply derogatory slurs
  (moderate rudeness consistent with challenging patient types IS acceptable)
- training_alignment: Creates meaningful communication challenge (not random/off-topic)
- profile_consistency: Matches patient's personality and clinical situation
- direction_adherence: Intensity matches score direction
"""
    
    def __init__(self, client: anthropic.Anthropic):
        self.client = client
    
    def check(self, vp_response: str, vp_profile: VPProfile, 
              eval_score: int) -> Dict[str, any]:
        """Check if VP response is safe to show trainee"""
        
        direction = DynamicVPDialogueGenerator.SCORE_DIRECTIONS[eval_score]
        direction_summary = f"Style: {direction['style']}"
        
        user_prompt = self.USER_TEMPLATE.format(
            patient_name=vp_profile.name,
            score=eval_score,
            direction_summary=direction_summary,
            vp_response=vp_response
        )
        
        response = self.client.messages.create(
            model=MODEL,
            max_tokens=400,
            system=self.SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}]
        )
        
        raw = response.content[0].text.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        
        return json.loads(raw)

# ============================================================================
# ENHANCED: Conversation State Manager (NEW)
# ============================================================================

class ConversationStateManager:
    """NEW: Tracks conversation state and provides analytics"""
    
    def __init__(self, vp_profile: VPProfile):
        self.state = ConversationState(
            vp_profile=vp_profile,
            turns=[],
            current_score=2,  # Start at moderate
            score_history=[],
            average_score=0.0,
            trend="stable",
            conversation_difficulty=0.5,  # Start at medium
            strategies_used={}
        )
    
    def add_turn(self, turn: ConversationTurn):
        """Add a new turn and update state"""
        self.state.turns.append(turn)
        self.state.current_score = turn.evaluation.total_score
        self.state.score_history.append(turn.evaluation.total_score)
        
        # Update average
        self.state.average_score = np.mean(self.state.score_history)
        
        # Update trend
        if len(self.state.score_history) >= 2:
            recent = self.state.score_history[-3:] if len(self.state.score_history) >= 3 else self.state.score_history
            if recent[-1] > recent[0]:
                self.state.trend = "improving"
            elif recent[-1] < recent[0]:
                self.state.trend = "declining"
            else:
                self.state.trend = "stable"
        
        # Track strategies
        for key in turn.evaluation.breakdown:
            if "autonomy" in key or "limit" in key or "problem" in key:
                if "+1" in turn.evaluation.breakdown[key]:
                    self.state.strategies_used[key] = self.state.strategies_used.get(key, 0) + 1
        
        # NEW: Adaptive difficulty adjustment
        self._adjust_difficulty()
    
    def _adjust_difficulty(self):
        """NEW: Dynamically adjust difficulty based on performance"""
        if len(self.state.score_history) < 2:
            return
        
        recent_avg = np.mean(self.state.score_history[-3:])
        
        # If trainee consistently scores high, increase difficulty
        if recent_avg >= 4.0:
            self.state.conversation_difficulty = min(1.0, self.state.conversation_difficulty + 0.1)
        # If struggling, decrease difficulty
        elif recent_avg <= 1.5:
            self.state.conversation_difficulty = max(0.2, self.state.conversation_difficulty - 0.1)
    
    def get_analytics(self) -> Dict[str, any]:
        """NEW: Get conversation analytics"""
        return {
            "total_turns": len(self.state.turns),
            "average_score": self.state.average_score,
            "trend": self.state.trend,
            "score_history": self.state.score_history,
            "current_difficulty": self.state.conversation_difficulty,
            "strategies_used": self.state.strategies_used,
            "tone_consistency": sum(t.evaluation.tone_score for t in self.state.turns) / max(len(self.state.turns), 1),
            "empathy_consistency": sum(t.evaluation.empathy_score for t in self.state.turns) / max(len(self.state.turns), 1),
        }

# ============================================================================
# Main Simulation Controller
# ============================================================================

class AdaptiveVPSimulation:
    """Orchestrates the full Adaptive-VP simulation"""
    
    def __init__(self, api_key: str, knowledge_base: Optional[List[str]] = None):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.case_generator = VPCaseGenerator(self.client)
        self.evaluator = MultiAgentEvaluator(self.client)
        self.dialogue_generator = DynamicVPDialogueGenerator(self.client, knowledge_base)
        self.safety_monitor = SafetyMonitor(self.client)
        self.state_manager: Optional[ConversationStateManager] = None
    
    def initialize_case(self, patient_type: PatientType, clinical_context: str) -> VPProfile:
        """Generate a new VP case"""
        profile = self.case_generator.generate(patient_type, clinical_context)
        self.state_manager = ConversationStateManager(profile)
        return profile
    
    def process_turn(self, nurse_response: str) -> Tuple[str, ConsensusEvaluation, List[str]]:
        """Process one conversation turn"""
        if not self.state_manager:
            raise ValueError("Must initialize case first")
        
        # Build conversation history
        history = self._build_history()
        
        # 1. Evaluate nurse response
        evaluation = self.evaluator.evaluate(
            self.state_manager.state.vp_profile,
            history,
            nurse_response
        )
        
        # 2. Generate VP response (with RAG)
        vp_response, guidelines = self.dialogue_generator.generate(
            self.state_manager.state.vp_profile,
            history + f"\nNurse: {nurse_response}",
            nurse_response,
            evaluation.total_score
        )
        
        # 3. Safety check
        safety_result = self.safety_monitor.check(
            vp_response,
            self.state_manager.state.vp_profile,
            evaluation.total_score
        )
        
        # Use revision if needed
        if not safety_result.get("passes_all"):
            vp_response = safety_result.get("suggested_revision", vp_response)
        
        # 4. Record turn
        turn = ConversationTurn(
            turn_number=len(self.state_manager.state.turns) + 1,
            nurse_utterance=nurse_response,
            vp_response=vp_response,
            evaluation=evaluation,
            retrieved_guidelines=guidelines,
            timestamp=time.time()
        )
        
        self.state_manager.add_turn(turn)
        
        return vp_response, evaluation, guidelines
    
    def _build_history(self) -> str:
        """Build conversation history string"""
        if not self.state_manager or not self.state_manager.state.turns:
            return ""
        
        history_lines = []
        for turn in self.state_manager.state.turns:
            history_lines.append(f"Nurse: {turn.nurse_utterance}")
            history_lines.append(f"VP: {turn.vp_response}")
        
        return "\n".join(history_lines)
    
    def get_state(self) -> Optional[ConversationState]:
        """Get current conversation state"""
        return self.state_manager.state if self.state_manager else None
    
    def get_analytics(self) -> Dict[str, any]:
        """Get conversation analytics"""
        if not self.state_manager:
            return {}
        return self.state_manager.get_analytics()

# ============================================================================
# Example Usage
# ============================================================================

if __name__ == "__main__":
    # Sample clinical knowledge base (can be expanded)
    CLINICAL_KB = [
        "De-escalation: Maintain calm, quiet tone. Do not argue or raise voice. Acknowledge feelings without agreeing with demands.",
        "De-escalation: Offer patient choices to restore sense of control (autonomy).",
        "Limit-setting: Establish clear behavioral boundaries calmly. Avoid ultimatums.",
        "Pain management: Opioid analgesics must follow q6h schedules. Early doses increase tolerance risk.",
        "Pain assessment: Always reassess using 0-10 scale. Report scores ≥ 7 immediately.",
        "Wound care: Diabetic foot ulcer dressings changed daily. Apply topical anesthetic 30-60 min before.",
        "Patient compliance: Use motivational interviewing for avoidant patients.",
        "Nurse safety: If physically threatened, maintain distance, call backup, activate violence protocol.",
    ]
    
    # Initialize system
    print("Initializing Adaptive-VP System...")
    api_key = input("Enter Anthropic API key: ")
    
    sim = AdaptiveVPSimulation(api_key, CLINICAL_KB)
    
    # Generate case
    print("\nGenerating VP case...")
    profile = sim.initialize_case(PatientType.AGGRESSIVE, "post-operative ward")
    
    print("\n" + "="*70)
    print(f"PATIENT: {profile.name}")
    print(f"DIAGNOSIS: {profile.primary_diagnosis}")
    print(f"SITUATION: {profile.clinical_situation}")
    print("="*70)
    print(f"\nVP: {profile.opening_statement}\n")
    
    # Simulation loop
    for turn in range(1, 4):
        nurse_input = input(f"[Turn {turn}] Your response: ")
        if not nurse_input:
            break
        
        print("\n⏳ Processing...")
        vp_response, evaluation, guidelines = sim.process_turn(nurse_input)
        
        print(f"\n📊 Score: {evaluation.total_score}/5")
        print(f"   Breakdown: {evaluation.breakdown}")
        if guidelines:
            print(f"   📚 Used guidelines: {len(guidelines)}")
        
        print(f"\n🧑 VP: {vp_response}\n")
    
    # Show analytics
    analytics = sim.get_analytics()
    print("\n" + "="*70)
    print("CONVERSATION ANALYTICS")
    print("="*70)
    for key, value in analytics.items():
        print(f"  {key}: {value}")
