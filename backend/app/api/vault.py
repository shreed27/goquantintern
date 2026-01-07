"""
Vault API Endpoints
REST API for vault management operations
"""
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import json
import asyncio

from app.database.schema import get_db
from app.services.vault_manager import VaultManager
from app.services.balance_tracker import BalanceTracker
from app.models.vault import Vault, Transaction as TransactionModel, TransactionType

router = APIRouter()

# Initialize services
vault_manager = VaultManager()
balance_tracker = BalanceTracker()


# Request/Response Models

class InitializeVaultRequest(BaseModel):
    user_pubkey: str = Field(..., description="User's Solana public key (base58)")


class InitializeVaultResponse(BaseModel):
    success: bool
    vault: Optional[Dict[str, Any]] = None
    signature: Optional[str] = None
    message: Optional[str] = None
    error: Optional[str] = None


class DepositRequest(BaseModel):
    user_pubkey: str = Field(..., description="User's Solana public key")
    amount: int = Field(..., gt=0, description="Amount in lamports (1 USDT = 1,000,000 lamports)")


class DepositResponse(BaseModel):
    success: bool
    signature: Optional[str] = None
    new_balance: Optional[int] = None
    error: Optional[str] = None


class WithdrawRequest(BaseModel):
    user_pubkey: str = Field(..., description="User's Solana public key")
    amount: int = Field(..., gt=0, description="Amount in lamports")
    check_positions: bool = Field(True, description="Check for open positions before withdrawal")


class WithdrawResponse(BaseModel):
    success: bool
    signature: Optional[str] = None
    new_balance: Optional[int] = None
    error: Optional[str] = None


class BalanceResponse(BaseModel):
    success: bool
    vault: Optional[Dict[str, Any]] = None
    on_chain_balance: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class TransactionHistoryResponse(BaseModel):
    success: bool
    transactions: List[Dict[str, Any]] = []
    total: int = 0
    error: Optional[str] = None


class TVLResponse(BaseModel):
    success: bool
    tvl: int = 0
    tvl_usdt: float = 0.0
    vault_count: int = 0
    error: Optional[str] = None


# API Endpoints

@router.post("/vault/initialize", response_model=InitializeVaultResponse)
async def initialize_vault(
    request: InitializeVaultRequest,
    db: Session = Depends(get_db),
):
    """
    Initialize a new collateral vault for a user
    
    Creates a PDA-based vault account on-chain and records it in the database.
    """
    try:
        result = await vault_manager.initialize_vault(db, request.user_pubkey)
        return InitializeVaultResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vault/deposit", response_model=DepositResponse)
async def deposit(
    request: DepositRequest,
    db: Session = Depends(get_db),
):
    """
    Deposit USDT collateral into vault
    
    Transfers USDT from user's wallet to their vault account.
    """
    try:
        result = await vault_manager.deposit(
            db, request.user_pubkey, request.amount
        )
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error", "Deposit failed"))
        return DepositResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vault/withdraw", response_model=WithdrawResponse)
async def withdraw(
    request: WithdrawRequest,
    db: Session = Depends(get_db),
):
    """
    Withdraw collateral from vault
    
    Transfers USDT from vault back to user's wallet.
    Requires sufficient available balance.
    """
    try:
        result = await vault_manager.withdraw(
            db,
            request.user_pubkey,
            request.amount,
            check_positions=request.check_positions,
        )
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error", "Withdrawal failed"))
        return WithdrawResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/vault/balance/{user_pubkey}", response_model=BalanceResponse)
async def get_balance(
    user_pubkey: str,
    db: Session = Depends(get_db),
):
    """
    Get vault balance information
    
    Returns both off-chain (database) and on-chain balance information.
    """
    try:
        result = await vault_manager.get_vault_balance(db, user_pubkey)
        if not result.get("success"):
            raise HTTPException(status_code=404, detail=result.get("error", "Vault not found"))
        return BalanceResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/vault/transactions/{user_pubkey}", response_model=TransactionHistoryResponse)
async def get_transactions(
    user_pubkey: str,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """
    Get transaction history for a vault
    
    Returns paginated list of all transactions for the user's vault.
    """
    try:
        vault = db.query(Vault).filter(Vault.owner_pubkey == user_pubkey).first()
        if not vault:
            raise HTTPException(status_code=404, detail="Vault not found")

        transactions = (
            db.query(TransactionModel)
            .filter(TransactionModel.vault_id == vault.id)
            .order_by(TransactionModel.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

        total = (
            db.query(TransactionModel)
            .filter(TransactionModel.vault_id == vault.id)
            .count()
        )

        return TransactionHistoryResponse(
            success=True,
            transactions=[tx.to_dict() for tx in transactions],
            total=total,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vault/reconcile/{user_pubkey}")
async def reconcile_vault(
    user_pubkey: str,
    db: Session = Depends(get_db),
):
    """
    Manually trigger vault balance reconciliation
    
    Compares on-chain and off-chain balances and updates database.
    """
    try:
        result = await balance_tracker.reconcile_vault(db, user_pubkey)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error", "Reconciliation failed"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/vault/tvl", response_model=TVLResponse)
async def get_tvl(db: Session = Depends(get_db)):
    """
    Get Total Value Locked (TVL) across all vaults
    
    Returns total collateral locked in the system.
    """
    try:
        from app.services.vault_monitor import VaultMonitor
        
        monitor = VaultMonitor()
        tvl = await monitor.calculate_tvl(db)
        vault_count = db.query(Vault).filter(Vault.status == "active").count()
        
        # Convert lamports to USDT (1 USDT = 1,000,000 lamports)
        tvl_usdt = tvl / 1_000_000.0
        
        return TVLResponse(
            success=True,
            tvl=tvl,
            tvl_usdt=tvl_usdt,
            vault_count=vault_count,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/vault/metrics/{user_pubkey}")
async def get_vault_metrics(
    user_pubkey: str,
    db: Session = Depends(get_db),
):
    """
    Get detailed metrics for a vault
    
    Returns vault information and recent balance snapshots.
    """
    try:
        from app.services.vault_monitor import VaultMonitor
        
        monitor = VaultMonitor()
        result = await monitor.get_vault_metrics(db, user_pubkey)
        if not result.get("success"):
            raise HTTPException(status_code=404, detail=result.get("error", "Vault not found"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# WebSocket endpoint for real-time updates

class ConnectionManager:
    """Manages WebSocket connections"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass


manager = ConnectionManager()


@router.websocket("/vault/ws/{user_pubkey}")
async def websocket_endpoint(websocket: WebSocket, user_pubkey: str):
    """
    WebSocket endpoint for real-time vault updates
    
    Sends balance updates, deposit/withdrawal notifications, and lock/unlock events.
    """
    await manager.connect(websocket)
    try:
        while True:
            # Send periodic balance updates
            db = next(get_db())
            result = await vault_manager.get_vault_balance(db, user_pubkey)
            if result.get("success"):
                await websocket.send_json({
                    "type": "balance_update",
                    "data": result,
                })
            
            # Wait for client messages or timeout
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                # Handle client messages if needed
            except asyncio.TimeoutError:
                # Send periodic update
                continue
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        manager.disconnect(websocket)
        await websocket.close()

