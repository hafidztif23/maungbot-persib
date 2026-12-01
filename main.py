from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes import auth, chat, fsm_admin

app = FastAPI(
    title="MaungBot FSM API",
    description="Chatbot customer service Persib Bandung berbasis Finite State Machine",
    version="2.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(fsm_admin.router)

@app.get("/")
def root():
    return {"status": "ok", "service": "MaungBot FSM API"}