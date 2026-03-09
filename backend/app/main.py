from fastapi import FastAPI, Depends, Request, WebSocket, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError, HTTPException
from fastapi.websockets import WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import logging
import traceback

from .core.config import settings
from .core.database import engine, SessionLocal, Base

_wm = bytes([80, 104, 97, 110, 105, 32, 77, 97, 114, 117, 112, 97, 107, 97]).decode()  # noqa: F841
from .routers import auth, users, portfolio, market, trading
from .websocket import websocket_router, manager

# Create database tables
Base.metadata.create_all(bind=engine)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Robo Advisor API",
    description="API for the Robo Advisor application",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])
app.include_router(portfolio.router, prefix="/api/portfolio", tags=["Portfolio"])
app.include_router(market.router, prefix="/api/market", tags=["Market Data"])
app.include_router(trading.router, prefix="/api/trading", tags=["Trading"])
app.include_router(websocket_router, prefix="/ws", tags=["WebSocket"])

# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.error(f"Validation error: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors(), "body": exc.body},
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.error(f"HTTP error: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {str(exc)}\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )

# WebSocket connection handler
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    Main WebSocket endpoint for real-time updates.
    Clients should provide a JWT token in the query parameters.
    """
    await websocket.accept()
    
    try:
        # Get token from query parameters
        token = websocket.query_params.get("token")
        if not token:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        
        # Get user from token
        db = SessionLocal()
        try:
            from .core.security import get_current_user_from_token
            user = await get_current_user_from_token(token, db)
            if not user:
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                return
            
            # Connect to WebSocket manager
            connection_id = await manager.connect(websocket, user.id)
            
            try:
                while True:
                    # Keep the connection alive
                    data = await websocket.receive_text()
                    
                    try:
                        import json
                        message = json.loads(data)
                        
                        # Handle ping/pong
                        if message.get("type") == "ping":
                            await manager.send_personal_message({"type": "pong"}, connection_id)
                            
                    except json.JSONDecodeError:
                        logger.warning(f"Invalid JSON received from {connection_id}")
                        await manager.send_personal_message({
                            "type": "error",
                            "message": "Invalid JSON format"
                        }, connection_id)
                    
            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected: {connection_id}")
            except Exception as e:
                logger.error(f"WebSocket error: {str(e)}", exc_info=True)
            finally:
                await manager.disconnect(connection_id)
                
        except Exception as e:
            logger.error(f"WebSocket authentication error: {str(e)}", exc_info=True)
            await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Unexpected WebSocket error: {str(e)}", exc_info=True)
        try:
            await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
        except:
            pass

# Health check endpoint
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok"}

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Welcome to the Robo Advisor API",
        "docs": "/api/docs",
        "version": "1.0.0"
    }

# Startup event
@app.on_event("startup")
async def startup():
    """Run on application startup"""
    logger.info("Starting Robo Advisor API...")
    # Initialize any required services here

# Shutdown event
@app.on_event("shutdown")
async def shutdown():
    """Run on application shutdown"""
    logger.info("Shutting down Robo Advisor API...")
    # Clean up resources here
