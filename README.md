# Adaptive-VP: Enhanced Virtual Patient Training System

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![React](https://img.shields.io/badge/React-18-61dafb.svg)
![Claude](https://img.shields.io/badge/Claude-3.5-764ba2.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

> **Based on:** Lee et al. (2025) - *Adaptive-VP: A Framework for LLM-Based Virtual Patients that Adapts to Trainees' Dialogue to Facilitate Nurse Communication Training*

An advanced implementation of the Adaptive-VP framework with significant enhancements for realistic, adaptive nurse communication training using LLMs.

---

## 📋 Table of Contents

- [Overview](#overview)
- [What's New Beyond the Paper](#whats-new-beyond-the-paper)
- [Architecture](#architecture)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Core Features](#core-features)
- [API Reference](#api-reference)
- [Examples](#examples)
- [Evaluation & Validation](#evaluation--validation)
- [Limitations & Future Work](#limitations--future-work)

---

## 🎯 Overview

Adaptive-VP is an AI-powered virtual patient system that enables nurses to practice challenging communication scenarios. Unlike traditional standardized patient simulations, this system:

- **Adapts in real-time** to trainee communication quality
- **Evaluates responses** using multi-agent LLM consensus
- **Grounds behavior** in clinical guidelines via RAG
- **Tracks performance** with comprehensive analytics
- **Ensures safety** through automated content filtering

### The Problem

Nurse communication training traditionally relies on expensive, inflexible standardized patients (SPs). These simulations:
- Cost $500-2000 per session
- Require scheduling coordination
- Follow rigid scripts that don't adapt to trainee skill
- Can't scale to support thousands of trainees

### Our Solution

Adaptive-VP provides unlimited, adaptive training at near-zero marginal cost while maintaining clinical validity through:
1. Expert-validated patient profiles
2. Evidence-based evaluation rubrics
3. RAG-grounded responses using clinical protocols
4. Real-time difficulty adaptation
5. Comprehensive performance analytics

---

## 🆕 What's New Beyond the Paper

This implementation includes **five major enhancements** not present in the original Adaptive-VP paper:

### 1. **RAG-Grounded VP Dialogue** 
**Paper approach:** VP responses generated purely from LLM knowledge  
**Our enhancement:** VP retrieves relevant clinical guidelines before responding, ensuring factual accuracy (correct dosing schedules, evidence-based de-escalation protocols, etc.)

```python
# Before: Generic LLM response
"I can't give you more medication yet."

# After: RAG-grounded response
"I can't give you more medication for 2 more hours because your 
last Tramadol dose was at 2pm and we need 6 hours between doses 
to avoid liver stress. Can I reposition your pillow or apply a 
cold compress while we wait?"
```

### 2. **Conversation Memory & Context Tracking**
Maintains rich conversation state including:
- Turn-by-turn score history
- Cumulative strategy usage (autonomy, limit-setting, problem-solving)
- Temporal patterns (improvement trends)
- Retrieved guideline history

### 3. **Real-Time Difficulty Adjustment**
Goes beyond score-based intensity:
- Tracks trainee performance over multiple turns
- Automatically increases/decreases VP hostility based on competence
- Prevents both frustration (too hard) and boredom (too easy)

### 4. **Multi-Turn Strategy Analysis**
**Paper:** Evaluates utterance-level and conversation-level separately  
**Our enhancement:** Tracks which de-escalation strategies are used, how often, and correlates with score trends

Example output:
```
Strategy Usage:
  Autonomy:        7 times → Avg score: 4.2
  Limit-setting:   2 times → Avg score: 3.1
  Problem-solving: 5 times → Avg score: 4.0

Insight: You excel at autonomy and problem-solving but 
under-utilize limit-setting. Practice setting clear boundaries.
```

### 5. **Interactive Web Interface**
- Real-time conversation UI with score visualization
- Patient profile cards with clinical context
- Performance analytics dashboard
- Retrieved guideline display per turn
- Exportable session transcripts

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interface Layer                      │
│  (React SPA - adaptive_vp_interface.html)                    │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│              Simulation Controller                           │
│  (AdaptiveVPSimulation - orchestrates all modules)          │
└─┬──────┬──────┬──────┬──────┬──────────────────────────────┘
  │      │      │      │      │
  │      │      │      │      └─► ConversationStateManager
  │      │      │      │           • Score history tracking
  │      │      │      │           • Strategy usage analytics
  │      │      │      │           • Trend analysis
  │      │      │      │           • Adaptive difficulty
  │      │      │      │
  │      │      │      └─────────► SafetyMonitor
  │      │      │                   • 4-criteria safety check
  │      │      │                   • Auto-revision suggestions
  │      │      │
  │      │      └────────────────► DynamicVPDialogueGenerator
  │      │                          • Score → direction mapping
  │      │                          • RAG retrieval (NEW)
  │      │                          • Response generation
  │      │
  │      └───────────────────────► MultiAgentEvaluator
  │                                 • 3 LLM personas
  │                                 • Unanimous consensus
  │                                 • 7-dimension scoring
  │
  └──────────────────────────────► VPCaseGenerator
                                    • Structured prompting
                                    • JSON schema enforcement
                                    • Clinical validation
┌─────────────────────────────────────────────────────────────┐
│                  Knowledge Base (NEW)                        │
│  • Clinical guidelines                                       │
│  • De-escalation protocols                                   │
│  • Pain management procedures                                │
│  • Keyword-indexed retrieval                                 │
└─────────────────────────────────────────────────────────────┘
```

---

## 📦 Installation

### Requirements
- Python 3.10+
- Anthropic API key ([get one here](https://console.anthropic.com))

### Setup

```bash
# Clone repository
git clone https://github.com/yourusername/adaptive-vp.git
cd adaptive-vp

# Install dependencies
pip install anthropic numpy

# Set API key
export ANTHROPIC_API_KEY="your-key-here"

# Run the system
python adaptive_vp_system.py
```

### For Web Interface

```bash
# Simply open in browser (no server needed - runs client-side)
open adaptive_vp_interface.html
```

---

## 🚀 Quick Start

### Command Line Interface

```python
from adaptive_vp_system import AdaptiveVPSimulation, PatientType, CLINICAL_KB

# Initialize
sim = AdaptiveVPSimulation(
    api_key="your-anthropic-key",
    knowledge_base=CLINICAL_KB
)

# Generate a patient case
profile = sim.initialize_case(
    patient_type=PatientType.AGGRESSIVE,
    clinical_context="post-operative ward"
)

print(f"Patient: {profile.name}")
print(f"Opening: {profile.opening_statement}")

# Interactive loop
for turn in range(1, 5):
    nurse_input = input(f"[Turn {turn}] Your response: ")
    
    vp_response, evaluation, guidelines = sim.process_turn(nurse_input)
    
    print(f"Score: {evaluation.total_score}/5")
    print(f"VP: {vp_response}")

# Get analytics
analytics = sim.get_analytics()
print(f"Average score: {analytics['average_score']:.1f}")
print(f"Trend: {analytics['trend']}")
```

### Programmatic Use

```python
from adaptive_vp_system import (
    VPCaseGenerator, 
    MultiAgentEvaluator,
    DynamicVPDialogueGenerator,
    PatientType
)

client = anthropic.Anthropic(api_key="...")

# Just generate cases
generator = VPCaseGenerator(client)
profile = generator.generate(PatientType.UNCOOPERATIVE, "oncology ward")

# Just evaluate responses
evaluator = MultiAgentEvaluator(client)
evaluation = evaluator.evaluate(
    vp_profile=profile,
    conversation_history="VP: I don't want this treatment...",
    nurse_response="I understand it's scary, but this is important for your health."
)

print(f"Score: {evaluation.total_score}/5")
print(f"Breakdown: {evaluation.breakdown}")
```

---

## 🎯 Core Features

### 1. VP Case Development Pipeline

Generates clinically grounded patient profiles following international SP protocol standards:

```python
profile = generator.generate(
    patient_type=PatientType.OVERDEPENDENT,
    clinical_context="cardiac ICU"
)

# Returns:
# - Demographics (name, age, gender)
# - Clinical info (diagnosis, chief complaint, situation)
# - Communication traits (style, behaviors, opening statement)
# - Background (occupation, social history, medical history)
# - Training objectives
```

**Prompt engineering techniques used:**
- Role prompting (clinical expert persona)
- Structured output (JSON schema)
- Chain-of-thought decomposition
- Few-shot patient type examples

### 2. Multi-Agent Evaluation System

Scores nurse responses using **unanimous consensus** from three LLM personas:

| Persona | Focus | Typical Behavior |
|---------|-------|------------------|
| **Nursing Professor** | Evidence-based clinical practice | Strict on professional standards |
| **Communication Trainer** | De-escalation & conflict resolution | Attuned to tone and phrasing |
| **Clinical Psychologist** | Empathy & psychological dynamics | More generous on empathy recognition |

**Evaluation dimensions:**
- **Tone** (0-1): Calm AND clear
- **Empathy** (0-1): Level ≥ 3 on 0-6 scale
- **Prohibited behaviors** (-3 to 0): Premature empathy, invalidating beliefs, dismissive commands
- **De-escalation** (0-3): Autonomy, limit-setting, problem-solving

**Why multi-agent?**  
Single LLM evaluations exhibit positional bias, self-preference bias, and inconsistency. Unanimous consensus reduces false positives and improves reliability (paper validated with Fleiss' κ > 0.75).

### 3. Dynamic Dialogue Adaptation

VP behavior changes based on score:

| Score | VP Behavior Example |
|-------|---------------------|
| **0** | *(yelling)* "You worthless excuse for a nurse! I DEMAND to speak to your supervisor RIGHT NOW!" |
| **2** | *(irritated)* "This is ridiculous. Why do I even bother trying to explain this to you?" |
| **4** | *(calmer, still skeptical)* "Okay... I guess that makes sense. But are you sure about the timing?" |
| **5** | *(cooperative)* "Alright, I understand. Thank you for explaining. What should I do while we wait?" |

**Direction table:** Maps each score (0-5) to three behavioral axes:
1. Communication style intensity
2. Complaint exaggeration level
3. Responsiveness to nurse input

### 4. Safety Monitoring

Before any VP response reaches the trainee, it's checked against:

1. **Safety assurance** - No extreme threats or derogatory language
2. **Training alignment** - Relevant to learning objectives
3. **Profile consistency** - Matches patient persona
4. **Direction adherence** - Matches intended intensity

Failed responses are auto-revised with suggested alternatives.

### 5. RAG-Enhanced Responses (NEW)

VP retrieves clinical guidelines before responding:

```python
# Situation: Patient demanding pain medication early
# Retrieved guidelines:
# 1. "Opioid analgesics must follow q6h schedules. Early doses increase tolerance."
# 2. "Non-pharmacological alternatives: repositioning, compresses, breathing."

# VP response (grounded in retrieved context):
"*(frustrated but listening)* So you're saying I have to wait 2 more hours 
because of the liver thing? Fine. But can you at least help me adjust this 
pillow? My neck is killing me."
```

**Retrieval method:** Simple keyword-based indexing (can be upgraded to FAISS + embeddings)

---

## 📚 API Reference

### `AdaptiveVPSimulation`

Main orchestrator class.

```python
sim = AdaptiveVPSimulation(
    api_key: str,
    knowledge_base: Optional[List[str]] = None
)
```

#### Methods

**`initialize_case(patient_type, clinical_context) -> VPProfile`**
Generate a new patient case.

**`process_turn(nurse_response) -> Tuple[str, ConsensusEvaluation, List[str]]`**  
Process one conversation turn. Returns:
- VP response
- Evaluation result
- Retrieved guidelines

**`get_state() -> ConversationState`**  
Get current conversation state.

**`get_analytics() -> Dict`**  
Get performance analytics.

### `VPProfile`

```python
@dataclass
class VPProfile:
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
```

### `ConsensusEvaluation`

```python
@dataclass
class ConsensusEvaluation:
    tone_score: int              # 0 or 1
    empathy_score: int           # 0 or 1
    prohibited_penalty: int      # -3 to 0
    deescalation_score: int      # 0 to 3
    total_score: int             # 0 to 5
    breakdown: Dict[str, str]    # Detailed reasoning
    agent_results: Dict[str, EvaluationResult]  # Individual agent assessments
```

---

## 💡 Examples

### Example 1: Generate Multiple Patient Types

```python
for patient_type in PatientType:
    profile = generator.generate(patient_type, "emergency department")
    print(f"\n{patient_type.value.upper()}")
    print(f"Opening: {profile.opening_statement}")
```

Output:
```
AGGRESSIVE
Opening: "Give me something for this pain RIGHT NOW or I'm calling my lawyer!"

OVERDEPENDENT
Opening: "Nurse! Nurse! Could you stay with me for a bit? I'm really scared..."

AUTHORITATIVE
Opening: "Listen, I know the hospital director personally. I expect better service than this."

UNCOOPERATIVE
Opening: "*(turns away)* I already told the other nurse, I don't want any tests."
```

### Example 2: Batch Evaluation

```python
test_responses = [
    "Just calm down, okay?",  # Poor - dismissive
    "I can see you're in pain. Let me check your chart and see what we can do.",  # Good
    "I understand how you feel, but rules are rules.",  # Medium - premature empathy
]

for response in test_responses:
    eval = evaluator.evaluate(profile, history, response)
    print(f"'{response[:40]}...' → {eval.total_score}/5")
```

Output:
```
'Just calm down, okay?'                    → 1/5
'I can see you're in pain. Let me check...' → 4/5
'I understand how you feel, but rules...'   → 2/5
```

### Example 3: Analytics Dashboard

```python
# After 10 turns
analytics = sim.get_analytics()

print(f"Performance Summary:")
print(f"  Total turns: {analytics['total_turns']}")
print(f"  Average score: {analytics['average_score']:.2f}/5")
print(f"  Trend: {analytics['trend']}")
print(f"  Current difficulty: {analytics['current_difficulty']:.1f}")
print(f"\nStrategy breakdown:")
for strategy, count in analytics['strategies_used'].items():
    print(f"  {strategy}: {count} times")
```

---

## 📊 Evaluation & Validation

### Validation Studies from Paper

The original Adaptive-VP paper validated the system through:

1. **VP Case Quality** (N=10 nursing professionals)
   - Realism: M=3.81/5, SD=0.97
   - Accuracy: M=4.00/5, SD=0.94

2. **Evaluation Module Rigor** (N=30 nurses: 15 expert, 15 novice)
   - Expert vs. novice discrimination: U=160960, p=0.001
   - Inter-rater agreement: Fleiss' κ > 0.75

3. **VP Realism** (N=28 experienced nurses, between-subjects)
   - Dynamic VPs rated significantly higher on:
     - Role fidelity: F(1,25.4)=4.52, p=.043
     - Conversational realism: F(1,24.7)=8.421, p=.008

### Our Enhancements - Expected Benefits

| Enhancement | Expected Impact | Validation Needed |
|-------------|----------------|-------------------|
| RAG grounding | ↓ clinical hallucinations | Compare factual accuracy vs. baseline |
| Conversation memory | ↑ longitudinal coherence | Measure consistency across 10+ turns |
| Adaptive difficulty | ↑ engagement, ↓ frustration | User satisfaction surveys |
| Strategy analytics | ↑ learning outcomes | Pre/post communication skill tests |
| Web interface | ↑ accessibility | Adoption rate, time-to-first-session |

---

## ⚠️ Limitations & Future Work

### Current Limitations

1. **No multimodal output**: Text-only (no voice, facial expressions, body language)
2. **English-only evaluation prompts**: Would need translation for non-English contexts (paper used Korean)
3. **Simple keyword retrieval**: KB search could be upgraded to semantic embeddings
4. **No fine-tuning**: Relies entirely on prompting (fine-tuned models might perform better)
5. **Limited VP case diversity**: Only 4 patient types (real clinical practice has far more variation)

### Future Enhancements

**Short-term:**
- [ ] Integrate FAISS + sentence-transformers for semantic KB retrieval
- [ ] Add conversation export (PDF reports, CSV transcripts)
- [ ] Multi-language support (Spanish, Korean, Mandarin)
- [ ] Voice synthesis for VP responses (ElevenLabs, Coqui TTS)

**Medium-term:**
- [ ] Fine-tune LLaMA or Mistral on nursing dialogue corpus
- [ ] Expand to 12+ patient archetypes
- [ ] Physiological simulation (vitals tracking, pain scores)
- [ ] Multiplayer mode (team-based care scenarios)

**Long-term:**
- [ ] VR integration with avatar-based VPs
- [ ] Real-time voice interaction (STT → LLM → TTS pipeline)
- [ ] Automated curriculum generation (adaptive learning paths)
- [ ] Integration with hospital EHR systems for realistic case data

---

## 📄 License

MIT License - see LICENSE file for details.

---

## 📚 Citation

If you use this system in research or education, please cite the original paper:

```bibtex
@article{lee2025adaptivevp,
  title={Adaptive-VP: A Framework for LLM-Based Virtual Patients that Adapts to Trainees' Dialogue to Facilitate Nurse Communication Training},
  author={Lee, Keyeun and Lee, Seolhee and Kim, Esther Hehsun and Ko, Yena and Eun, Jinsu and Kim, Dahee and Cho, Hyewon and Zhu, Haiyi and Kraut, Robert E. and Suh, Eunyoung and Kim, Eun-mee and Lim, Hajin},
  journal={arXiv preprint arXiv:2506.00386},
  year={2025}
}
```

---

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request with tests

Focus areas:
- Additional patient types and clinical contexts
- Improved RAG retrieval methods
- Evaluation metric enhancements
- UI/UX improvements

---

## 📧 Contact

For questions, issues, or collaboration:
- Open an issue on GitHub
- Email: [your-email]
- Twitter: [@yourhandle]

---

**Built with ❤️ for advancing healthcare education through AI**
