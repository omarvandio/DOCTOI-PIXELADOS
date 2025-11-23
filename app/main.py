from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.limiter import limiter
from app.routers import auth, doctors

app = FastAPI(title="DOCTOIO IA - BACK", version="1.0.0")

# Set up Rate Limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Include Routers
app.include_router(auth.router, tags=["Authentication"])
app.include_router(doctors.router, tags=["Doctors"])
