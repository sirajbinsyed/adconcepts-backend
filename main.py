from fastapi import FastAPI, HTTPException, BackgroundTasks
from contextlib import asynccontextmanager
from database import db
from email_service import send_email_async
from pydantic import BaseModel, EmailStr
from fastapi.middleware.cors import CORSMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connect to the database on startup
    await db.connect()
    yield
    # Disconnect on shutdown
    await db.disconnect()

app = FastAPI(title="Email Sender Service", lifespan=lifespan)


 
# --- CORS FIX ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://adconcepts.in",
        "https://www.adconcepts.in",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["*"],
)
# --- END CORS FIX ---

class CustomerCreate(BaseModel):
    email: EmailStr

class EmailSendRequest(BaseModel):
    subject: str
    body: str

@app.post("/customers/", status_code=201)
async def create_customer(customer: CustomerCreate, background_tasks: BackgroundTasks):
    # Check if email exists
    existing = await db.fetchrow("SELECT id FROM customer WHERE email = $1", customer.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
        
    query = """
        INSERT INTO customer (email, subscribed, email_status, discount_sent)
        VALUES ($1, $2, $3, $4)
        RETURNING id
    """
    row = await db.fetchrow(query, customer.email, True, 'Pending', False)
    customer_id = row['id']
    
    async def send_welcome_email(cid: int, c_email: str):
        success = await send_email_async(
            subject="Welcome to Ad Mails!",
            email_to=c_email,
            body="<h1>Welcome!</h1><p>Thank you for subscribing to our service. We are excited to have you!</p>"
        )
        status = 'Sent' if success else 'Failed'
        update_query = "UPDATE customer SET email_status = $1, updated_at = CURRENT_TIMESTAMP WHERE id = $2"
        await db.execute(update_query, status, cid)

    background_tasks.add_task(send_welcome_email, customer_id, customer.email)
    
    return {"id": customer_id, "email": customer.email, "message": "Customer created successfully and welcome email is sending"}

@app.post("/send-emails/")
async def send_emails_to_subscribers(request: EmailSendRequest, background_tasks: BackgroundTasks):
    # Fetch all subscribed customers
    query = "SELECT id, email FROM customer WHERE subscribed = TRUE"
    subscribers = await db.fetch(query)
    
    if not subscribers:
        return {"message": "No subscribed customers found"}

    async def process_emails(subs, req):
        for sub in subs:
            customer_id = sub['id']
            email = sub['email']
            
            # Send email
            success = await send_email_async(
                subject=req.subject,
                email_to=email,
                body=req.body
            )
            
            # Update status in db
            status = 'Sent' if success else 'Failed'
            update_query = "UPDATE customer SET email_status = $1, updated_at = CURRENT_TIMESTAMP WHERE id = $2"
            await db.execute(update_query, status, customer_id)

    # Process in background to avoid blocking the request
    background_tasks.add_task(process_emails, subscribers, request)
    
    return {"message": f"Started sending emails to {len(subscribers)} subscribers"}

@app.get("/customers/")
async def get_customers():
    query = "SELECT id, email, subscribed, email_status, discount_sent, created_at, updated_at FROM customer"
    rows = await db.fetch(query)
    return [dict(row) for row in rows]

@app.put("/customers/reset-discount-all")
async def reset_all_discount_status():
    # Update the discount_sent status to False for all customers
    query = "UPDATE customer SET discount_sent = FALSE, updated_at = CURRENT_TIMESTAMP"
    await db.execute(query)
        
    return {"message": "Discount status successfully reset to false for all customers"}
