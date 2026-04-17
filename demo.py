"""
Adaptive-VP Demo Script
Demonstrates all core features and enhancements
"""

import os
from adaptive_vp_system import (
    AdaptiveVPSimulation,
    PatientType
)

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

def print_section(title):
    """Print formatted section header"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70 + "\n")

def demo_case_generation():
    """Demo 1: VP Case Generation"""
    print_section("DEMO 1: VP Case Generation")
    
    from adaptive_vp_system import VPCaseGenerator
    import anthropic
    
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    generator = VPCaseGenerator(client)
    
    print("Generating patient cases for all four types...\n")
    
    for patient_type in PatientType:
        print(f"🧑 {patient_type.value.upper()}")
        profile = generator.generate(patient_type, "emergency department")
        print(f"   Name: {profile.name}, {profile.age}")
        print(f"   Diagnosis: {profile.primary_diagnosis}")
        print(f"   Opening: {profile.opening_statement}")
        print()

def demo_multi_agent_evaluation():
    """Demo 2: Multi-Agent Evaluation"""
    print_section("DEMO 2: Multi-Agent Evaluation System")
    
    from adaptive_vp_system import MultiAgentEvaluator, VPCaseGenerator, PatientType
    import anthropic
    
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    generator = VPCaseGenerator(client)
    evaluator = MultiAgentEvaluator(client)
    
    # Generate a test patient
    profile = generator.generate(PatientType.AGGRESSIVE, "post-operative ward")
    
    print(f"Patient: {profile.name}")
    print(f"Situation: {profile.clinical_situation}\n")
    
    # Test different nurse responses
    test_cases = [
        ("Poor", "Just calm down. I told you already, you have to wait."),
        ("Medium", "I understand you're in pain. Let me check your medication schedule."),
        ("Good", "I can see you're really hurting, and I want to help. Your next dose isn't available for 2 hours due to the 6-hour spacing requirement. While we wait, can I reposition your pillow or get you a cold compress?")
    ]
    
    for label, nurse_response in test_cases:
        print(f"📝 {label} Response:")
        print(f"   '{nurse_response}'\n")
        
        evaluation = evaluator.evaluate(
            vp_profile=profile,
            conversation_history="",
            nurse_response=nurse_response
        )
        
        print(f"   📊 Score: {evaluation.total_score}/5")
        print(f"      Tone: {evaluation.tone_score}/1")
        print(f"      Empathy: {evaluation.empathy_score}/1")
        print(f"      De-escalation: {evaluation.deescalation_score}/3")
        print(f"      Penalty: {evaluation.prohibited_penalty}")
        print()

def demo_dynamic_adaptation():
    """Demo 3: Dynamic VP Behavior"""
    print_section("DEMO 3: Dynamic Dialogue Adaptation")
    
    from adaptive_vp_system import DynamicVPDialogueGenerator, VPCaseGenerator, PatientType
    import anthropic
    
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    generator = VPCaseGenerator(client)
    dialogue_gen = DynamicVPDialogueGenerator(client, CLINICAL_KB)
    
    profile = generator.generate(PatientType.AGGRESSIVE, "post-operative ward")
    
    print(f"Patient: {profile.name}")
    print(f"Opening: {profile.opening_statement}\n")
    
    nurse_response = "I hear that you're in pain. Let me see what I can do for you."
    
    print("Same nurse response → Different VP reactions based on score:\n")
    
    for score in [0, 2, 4, 5]:
        print(f"Score {score}/5:")
        vp_response, guidelines = dialogue_gen.generate(
            vp_profile=profile,
            conversation_history=f"VP: {profile.opening_statement}",
            nurse_response=nurse_response,
            eval_score=score
        )
        print(f"  VP: {vp_response}")
        if guidelines:
            print(f"  📚 Retrieved: {len(guidelines)} guidelines")
        print()

def demo_full_simulation():
    """Demo 4: Full Interactive Simulation"""
    print_section("DEMO 4: Full Simulation with Analytics")
    
    # Initialize
    sim = AdaptiveVPSimulation(
        api_key=os.environ["ANTHROPIC_API_KEY"],
        knowledge_base=CLINICAL_KB
    )
    
    # Generate case
    print("Generating patient case...")
    profile = sim.initialize_case(PatientType.AGGRESSIVE, "post-operative ward")
    
    print(f"\n👤 Patient: {profile.name}")
    print(f"📋 Diagnosis: {profile.primary_diagnosis}")
    print(f"🏥 Situation: {profile.clinical_situation}")
    print(f"\n🧑 VP: {profile.opening_statement}\n")
    
    # Pre-scripted responses for demo (in real use, these would be user input)
    demo_responses = [
        "Just calm down. You need to wait for your scheduled dose.",
        "I can see you're in a lot of pain. Let me check your medication schedule and see what comfort measures we can try while we wait.",
        "I understand your frustration. Would you prefer I check if the doctor can authorize an earlier dose, or would you like to try some breathing exercises first?"
    ]
    
    print("Running 3-turn demonstration...\n")
    
    for turn_num, nurse_input in enumerate(demo_responses, 1):
        print(f"--- Turn {turn_num} ---")
        print(f"💬 You: {nurse_input}\n")
        
        print("⏳ Processing (evaluation → generation → safety check)...\n")
        
        vp_response, evaluation, guidelines = sim.process_turn(nurse_input)
        
        print(f"📊 Score: {evaluation.total_score}/5")
        print(f"   Breakdown: Tone={evaluation.tone_score}, Empathy={evaluation.empathy_score}, De-escalation={evaluation.deescalation_score}")
        
        if guidelines:
            print(f"\n📚 Retrieved Guidelines:")
            for g in guidelines:
                print(f"   • {g[:70]}...")
        
        print(f"\n🧑 VP: {vp_response}\n")
    
    # Show analytics
    analytics = sim.get_analytics()
    
    print("\n" + "="*70)
    print("  PERFORMANCE ANALYTICS")
    print("="*70)
    print(f"  Total turns:       {analytics['total_turns']}")
    print(f"  Average score:     {analytics['average_score']:.2f}/5")
    print(f"  Trend:             {analytics['trend']}")
    print(f"  Current difficulty: {analytics['current_difficulty']:.2f}")
    print(f"\n  Strategy Usage:")
    for strategy, count in analytics['strategies_used'].items():
        print(f"    {strategy}: {count} times")
    print()

def demo_rag_enhancement():
    """Demo 5: RAG Enhancement"""
    print_section("DEMO 5: RAG-Enhanced Responses (NEW)")
    
    print("Clinical Knowledge Base Contents:")
    print(f"  Total guidelines: {len(CLINICAL_KB)}\n")
    
    for i, guideline in enumerate(CLINICAL_KB, 1):
        print(f"  {i}. {guideline[:65]}...")
    
    print("\nRAG retrieval demonstration:")
    print("Query: 'patient demanding pain medication aggressively'\n")
    
    from adaptive_vp_system import DynamicVPDialogueGenerator
    import anthropic
    
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    dialogue_gen = DynamicVPDialogueGenerator(client, CLINICAL_KB)
    
    retrieved = dialogue_gen._retrieve_guidelines(
        "patient demanding pain medication aggressively", 
        top_k=3
    )
    
    print("Retrieved (most relevant):")
    for i, guideline in enumerate(retrieved, 1):
        print(f"  {i}. {guideline}")
    
    print("\nThis ensures VP responses are grounded in real clinical protocols!")

def main():
    """Run all demos"""
    
    # Check for API key
    if "ANTHROPIC_API_KEY" not in os.environ:
        print("ERROR: Please set ANTHROPIC_API_KEY environment variable")
        print("Example: export ANTHROPIC_API_KEY='sk-ant-...'")
        return
    
    print("\n" + "🏥"*35)
    print("  ADAPTIVE-VP: COMPREHENSIVE FEATURE DEMONSTRATION")
    print("🏥"*35)
    
    try:
        demo_case_generation()
        input("\nPress Enter to continue to next demo...")
        
        demo_multi_agent_evaluation()
        input("\nPress Enter to continue to next demo...")
        
        demo_dynamic_adaptation()
        input("\nPress Enter to continue to next demo...")
        
        demo_rag_enhancement()
        input("\nPress Enter to continue to next demo...")
        
        demo_full_simulation()
        
        print("\n" + "="*70)
        print("  🎉 All demos completed successfully!")
        print("="*70)
        print("\nTo try the interactive web interface:")
        print("  1. Open adaptive_vp_interface.html in your browser")
        print("  2. Configure your patient type and clinical context")
        print("  3. Start training!")
        
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user.")
    except Exception as e:
        print(f"\n❌ Error during demo: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
