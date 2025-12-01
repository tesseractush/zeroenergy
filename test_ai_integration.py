import asyncio
import os
import json
from emergentintegrations.llm.chat import LlmChat, UserMessage

async def test_ai_integration():
    """Test the AI integration directly"""
    api_key = os.environ.get('EMERGENT_LLM_KEY')
    print(f'Testing with API Key: {api_key}')
    
    system_prompt = """You are an expert installation booking assistant for AC, HVAC, and Solar Panel installations. Your role is to help customers through the booking process in a friendly, professional manner.

Current conversation step: Welcome
Collected data so far: {}

Guidelines:
1. Be concise but friendly. Keep responses under 3 sentences unless explaining a quote.
2. Guide the user through each step naturally.
3. If on step 1 (Welcome), greet them warmly and ask what type of installation they need (AC, HVAC, or Solar Panel).

Extract relevant information from user messages and indicate when you have enough info to proceed to the next step.

Respond in JSON format:
{
    "message": "Your response to the user",
    "extracted_data": {"field": "value"},
    "ready_for_next_step": true/false,
    "suggested_next_step": number or null
}"""

    try:
        chat = LlmChat(
            api_key=api_key,
            session_id='test_session_123',
            system_message=system_prompt
        ).with_model('openai', 'gpt-4o')
        
        print("Testing initial greeting...")
        msg = UserMessage(text='Hello')
        response = await chat.send_message(msg)
        print(f'AI Response: {response}')
        
        # Try to parse JSON
        try:
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()
            parsed = json.loads(response)
            print(f'Parsed JSON: {json.dumps(parsed, indent=2)}')
        except Exception as parse_error:
            print(f'JSON Parse Error: {parse_error}')
            print(f'Raw response: {response}')
        
        print("\nTesting service selection...")
        msg2 = UserMessage(text='AC Installation')
        response2 = await chat.send_message(msg2)
        print(f'AI Response 2: {response2}')
        
    except Exception as e:
        print(f'Error: {str(e)}')
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_ai_integration())