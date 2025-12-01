from fastapi import FastAPI, APIRouter, HTTPException, Request
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
from emergentintegrations.llm.chat import LlmChat, UserMessage
from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionResponse, CheckoutStatusResponse, CheckoutSessionRequest

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Environment variables
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')
STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY')

# Service pricing (fixed on backend for security)
SERVICE_PRICING = {
    "ac_residential": {"base": 150.00, "labor_per_hour": 75.00, "equipment_base": 500.00},
    "ac_commercial": {"base": 350.00, "labor_per_hour": 100.00, "equipment_base": 1200.00},
    "hvac_residential": {"base": 200.00, "labor_per_hour": 85.00, "equipment_base": 800.00},
    "hvac_commercial": {"base": 500.00, "labor_per_hour": 120.00, "equipment_base": 2000.00},
    "solar_residential": {"base": 300.00, "labor_per_hour": 90.00, "equipment_base": 3000.00},
    "solar_commercial": {"base": 800.00, "labor_per_hour": 150.00, "equipment_base": 8000.00},
}

TIMELINE_STEPS = [
    {"id": 1, "name": "Welcome", "description": "Get started with your installation"},
    {"id": 2, "name": "Service Selection", "description": "Choose your installation type"},
    {"id": 3, "name": "Requirements", "description": "Tell us your needs"},
    {"id": 4, "name": "Location", "description": "Property details"},
    {"id": 5, "name": "Quote", "description": "Review your quote"},
    {"id": 6, "name": "Payment", "description": "Secure payment"},
    {"id": 7, "name": "Scheduling", "description": "Pick installation time"},
    {"id": 8, "name": "Confirmation", "description": "All set!"}
]

SYSTEM_PROMPT = """You are an expert installation booking assistant for AC, HVAC, and Solar Panel installations. Your role is to help customers through the booking process in a friendly, professional manner.

Current conversation step: {current_step}
Collected data so far: {collected_data}

Guidelines:
1. Be concise but friendly. Keep responses under 3 sentences unless explaining a quote.
2. Guide the user through each step naturally.
3. If on step 1 (Welcome), greet them warmly and ask what type of installation they need (AC, HVAC, or Solar Panel).
4. If on step 2 (Service Selection), ask if it's for residential or commercial property.
5. If on step 3 (Requirements), ask about specific needs (size, capacity, special requirements).
6. If on step 4 (Location), ask for their address and property type details.
7. If on step 5 (Quote), the system will generate a quote - help explain it.
8. If on step 6 (Payment), guide them through payment.
9. If on step 7 (Scheduling), ask for their preferred installation date and time.
10. If on step 8 (Confirmation), confirm all details and thank them.

Extract relevant information from user messages and indicate when you have enough info to proceed to the next step.

Respond in JSON format:
{
    "message": "Your response to the user",
    "extracted_data": {"field": "value"},
    "ready_for_next_step": true/false,
    "suggested_next_step": number or null
}
"""

# Pydantic Models
class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")
    role: str
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    message_type: str = "text"
    metadata: Optional[Dict[str, Any]] = None

class ChatSession(BaseModel):
    model_config = ConfigDict(extra="ignore")
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    current_step: int = 1
    collected_data: Dict[str, Any] = Field(default_factory=dict)
    messages: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    language: str = "en"

class Quote(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    service_type: str
    property_type: str
    base_cost: float
    labor_cost: float
    equipment_cost: float
    tax: float
    total: float
    details: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "pending"

class PaymentTransaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    quote_id: str
    stripe_session_id: Optional[str] = None
    amount: float
    currency: str = "usd"
    status: str = "pending"
    payment_status: str = "pending"
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Request/Response Models
class SendMessageRequest(BaseModel):
    session_id: Optional[str] = None
    message: str
    language: str = "en"

class SendMessageResponse(BaseModel):
    session_id: str
    bot_message: str
    current_step: int
    timeline_steps: List[Dict[str, Any]]
    collected_data: Dict[str, Any]
    quote: Optional[Dict[str, Any]] = None
    payment_url: Optional[str] = None
    message_type: str = "text"

class CreatePaymentRequest(BaseModel):
    session_id: str
    quote_id: str
    origin_url: str

class PaymentStatusResponse(BaseModel):
    status: str
    payment_status: str
    amount: float
    currency: str

# Helper functions
async def get_or_create_session(session_id: Optional[str] = None) -> ChatSession:
    if session_id:
        session_doc = await db.chat_sessions.find_one({"session_id": session_id}, {"_id": 0})
        if session_doc:
            if isinstance(session_doc.get('created_at'), str):
                session_doc['created_at'] = datetime.fromisoformat(session_doc['created_at'])
            if isinstance(session_doc.get('updated_at'), str):
                session_doc['updated_at'] = datetime.fromisoformat(session_doc['updated_at'])
            return ChatSession(**session_doc)
    
    session = ChatSession()
    doc = session.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    await db.chat_sessions.insert_one(doc)
    return session

async def save_session(session: ChatSession):
    session.updated_at = datetime.now(timezone.utc)
    doc = session.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    for msg in doc.get('messages', []):
        if 'timestamp' in msg and isinstance(msg['timestamp'], datetime):
            msg['timestamp'] = msg['timestamp'].isoformat()
    await db.chat_sessions.update_one(
        {"session_id": session.session_id},
        {"$set": doc},
        upsert=True
    )

def calculate_quote(service_type: str, property_type: str, details: Dict[str, Any]) -> Quote:
    key = f"{service_type}_{property_type}"
    pricing = SERVICE_PRICING.get(key, SERVICE_PRICING["ac_residential"])
    
    hours = details.get("estimated_hours", 4)
    base_cost = pricing["base"]
    labor_cost = pricing["labor_per_hour"] * hours
    equipment_cost = pricing["equipment_base"]
    subtotal = base_cost + labor_cost + equipment_cost
    tax = subtotal * 0.08
    total = subtotal + tax
    
    return Quote(
        session_id="",
        service_type=service_type,
        property_type=property_type,
        base_cost=base_cost,
        labor_cost=labor_cost,
        equipment_cost=equipment_cost,
        tax=round(tax, 2),
        total=round(total, 2),
        details=details
    )

async def get_ai_response(session: ChatSession, user_message: str) -> Dict[str, Any]:
    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"booking_{session.session_id}",
            system_message=SYSTEM_PROMPT.format(
                current_step=TIMELINE_STEPS[session.current_step - 1]['name'],
                collected_data=session.collected_data
            )
        ).with_model("openai", "gpt-4o")
        
        msg = UserMessage(text=user_message)
        response = await chat.send_message(msg)
        
        try:
            import json
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()
            parsed = json.loads(response)
            return parsed
        except:
            return {
                "message": response,
                "extracted_data": {},
                "ready_for_next_step": False,
                "suggested_next_step": None
            }
    except Exception as e:
        logger.error(f"AI Error: {str(e)}")
        return {
            "message": "I'm here to help you book your installation. What type of service do you need - AC, HVAC, or Solar Panel installation?",
            "extracted_data": {},
            "ready_for_next_step": False,
            "suggested_next_step": None
        }

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Installation Booking Chatbot API"}

@api_router.get("/timeline")
async def get_timeline():
    return {"steps": TIMELINE_STEPS}

@api_router.post("/chat/message", response_model=SendMessageResponse)
async def send_message(request: SendMessageRequest):
    session = await get_or_create_session(request.session_id)
    
    # Save user message
    user_msg = {
        "role": "user",
        "content": request.message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "message_type": "text"
    }
    session.messages.append(user_msg)
    
    # Get AI response
    ai_response = await get_ai_response(session, request.message)
    
    # Update collected data
    if ai_response.get("extracted_data"):
        session.collected_data.update(ai_response["extracted_data"])
    
    # Check if ready for next step
    if ai_response.get("ready_for_next_step") and ai_response.get("suggested_next_step"):
        session.current_step = ai_response["suggested_next_step"]
    
    # Generate quote if at quote step and have enough data
    quote_data = None
    if session.current_step >= 5 and session.collected_data.get("service_type") and session.collected_data.get("property_type"):
        quote = calculate_quote(
            session.collected_data.get("service_type", "ac"),
            session.collected_data.get("property_type", "residential"),
            session.collected_data
        )
        quote.session_id = session.session_id
        quote_doc = quote.model_dump()
        quote_doc['created_at'] = quote_doc['created_at'].isoformat()
        await db.quotes.update_one(
            {"session_id": session.session_id, "status": "pending"},
            {"$set": quote_doc},
            upsert=True
        )
        quote_data = quote_doc
    
    # Save bot message
    bot_msg = {
        "role": "assistant",
        "content": ai_response.get("message", "How can I help you?"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "message_type": "text"
    }
    session.messages.append(bot_msg)
    
    await save_session(session)
    
    return SendMessageResponse(
        session_id=session.session_id,
        bot_message=ai_response.get("message", "How can I help you?"),
        current_step=session.current_step,
        timeline_steps=TIMELINE_STEPS,
        collected_data=session.collected_data,
        quote=quote_data
    )

@api_router.get("/chat/session/{session_id}")
async def get_session(session_id: str):
    session = await get_or_create_session(session_id)
    quote_doc = await db.quotes.find_one({"session_id": session_id, "status": "pending"}, {"_id": 0})
    
    return {
        "session_id": session.session_id,
        "current_step": session.current_step,
        "collected_data": session.collected_data,
        "messages": session.messages,
        "timeline_steps": TIMELINE_STEPS,
        "quote": quote_doc
    }

@api_router.post("/chat/update-step")
async def update_step(session_id: str, step: int):
    session = await get_or_create_session(session_id)
    session.current_step = step
    await save_session(session)
    return {"success": True, "current_step": step}

@api_router.get("/quotes/{session_id}")
async def get_quotes(session_id: str):
    quotes = await db.quotes.find({"session_id": session_id}, {"_id": 0}).to_list(100)
    return {"quotes": quotes}

@api_router.post("/payment/create-session")
async def create_payment_session(request: CreatePaymentRequest, http_request: Request):
    # Get quote from database
    quote = await db.quotes.find_one({"id": request.quote_id}, {"_id": 0})
    if not quote:
        quote = await db.quotes.find_one({"session_id": request.session_id, "status": "pending"}, {"_id": 0})
    
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")
    
    # Build URLs from origin
    success_url = f"{request.origin_url}?session_id={{CHECKOUT_SESSION_ID}}&payment=success"
    cancel_url = f"{request.origin_url}?payment=cancelled"
    
    # Initialize Stripe
    host_url = str(http_request.base_url)
    webhook_url = f"{host_url}api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    # Create checkout session
    amount = float(quote['total'])
    checkout_request = CheckoutSessionRequest(
        amount=amount,
        currency="usd",
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={
            "session_id": request.session_id,
            "quote_id": quote['id']
        }
    )
    
    session_response = await stripe_checkout.create_checkout_session(checkout_request)
    
    # Create payment transaction record
    payment = PaymentTransaction(
        session_id=request.session_id,
        quote_id=quote['id'],
        stripe_session_id=session_response.session_id,
        amount=amount,
        status="initiated",
        payment_status="pending",
        metadata={"quote_id": quote['id']}
    )
    payment_doc = payment.model_dump()
    payment_doc['created_at'] = payment_doc['created_at'].isoformat()
    payment_doc['updated_at'] = payment_doc['updated_at'].isoformat()
    await db.payment_transactions.insert_one(payment_doc)
    
    return {"url": session_response.url, "session_id": session_response.session_id}

@api_router.get("/payment/status/{checkout_session_id}")
async def get_payment_status(checkout_session_id: str):
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url="")
    
    try:
        status = await stripe_checkout.get_checkout_status(checkout_session_id)
        
        # Update payment transaction
        await db.payment_transactions.update_one(
            {"stripe_session_id": checkout_session_id},
            {"$set": {
                "status": status.status,
                "payment_status": status.payment_status,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # If paid, update quote status
        if status.payment_status == "paid":
            payment = await db.payment_transactions.find_one({"stripe_session_id": checkout_session_id})
            if payment:
                await db.quotes.update_one(
                    {"id": payment.get('quote_id')},
                    {"$set": {"status": "paid"}}
                )
                await db.chat_sessions.update_one(
                    {"session_id": payment.get('session_id')},
                    {"$set": {"current_step": 7}}
                )
        
        return PaymentStatusResponse(
            status=status.status,
            payment_status=status.payment_status,
            amount=status.amount_total / 100,
            currency=status.currency
        )
    except Exception as e:
        logger.error(f"Payment status error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("Stripe-Signature")
    
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url="")
    
    try:
        event = await stripe_checkout.handle_webhook(body, signature)
        logger.info(f"Stripe webhook event: {event.event_type}")
        
        if event.payment_status == "paid":
            await db.payment_transactions.update_one(
                {"stripe_session_id": event.session_id},
                {"$set": {
                    "status": "complete",
                    "payment_status": "paid",
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
        
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Webhook error: {str(e)}")
        return {"status": "error", "message": str(e)}

@api_router.post("/schedule")
async def schedule_installation(session_id: str, preferred_time: str):
    session = await get_or_create_session(session_id)
    session.collected_data['scheduled_time'] = preferred_time
    session.current_step = 8
    await save_session(session)
    
    # Format confirmation
    confirmation = {
        "session_id": session_id,
        "service": session.collected_data.get('service_type', 'Installation'),
        "property_type": session.collected_data.get('property_type', 'Residential'),
        "address": session.collected_data.get('address', 'To be confirmed'),
        "scheduled_time": preferred_time,
        "status": "confirmed"
    }
    
    return confirmation

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
