"""
Database models for vault management
"""
from sqlalchemy import Column, String, BigInteger, Integer, DateTime, Enum, Text, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
import enum
from datetime import datetime

Base = declarative_base()


class TransactionType(enum.Enum):
    """Transaction type enumeration"""
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    LOCK = "lock"
    UNLOCK = "unlock"
    TRANSFER = "transfer"


class Vault(Base):
    """Vault account model"""
    __tablename__ = "vaults"

    id = Column(Integer, primary_key=True, index=True)
    owner_pubkey = Column(String(44), unique=True, index=True, nullable=False)
    vault_pubkey = Column(String(44), unique=True, index=True, nullable=False)
    token_account_pubkey = Column(String(44), nullable=False)
    
    # Balance fields (stored in lamports, 1 USDT = 1,000,000 lamports)
    total_balance = Column(BigInteger, default=0, nullable=False)
    locked_balance = Column(BigInteger, default=0, nullable=False)
    available_balance = Column(BigInteger, default=0, nullable=False)
    total_deposited = Column(BigInteger, default=0, nullable=False)
    total_withdrawn = Column(BigInteger, default=0, nullable=False)
    
    # Status
    status = Column(String(20), default="active", nullable=False)  # active, frozen, closed
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    last_reconciled_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("idx_owner_status", "owner_pubkey", "status"),
        Index("idx_created_at", "created_at"),
    )

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": self.id,
            "owner_pubkey": self.owner_pubkey,
            "vault_pubkey": self.vault_pubkey,
            "token_account_pubkey": self.token_account_pubkey,
            "total_balance": self.total_balance,
            "locked_balance": self.locked_balance,
            "available_balance": self.available_balance,
            "total_deposited": self.total_deposited,
            "total_withdrawn": self.total_withdrawn,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_reconciled_at": self.last_reconciled_at.isoformat() if self.last_reconciled_at else None,
        }


class Transaction(Base):
    """Transaction history model"""
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    vault_id = Column(Integer, nullable=False, index=True)
    owner_pubkey = Column(String(44), nullable=False, index=True)
    transaction_type = Column(Enum(TransactionType), nullable=False)
    amount = Column(BigInteger, nullable=False)
    
    # Solana transaction info
    signature = Column(String(88), unique=True, index=True, nullable=True)
    slot = Column(BigInteger, nullable=True)
    
    # Additional metadata
    from_vault = Column(String(44), nullable=True)  # For transfers
    to_vault = Column(String(44), nullable=True)  # For transfers
    metadata = Column(Text, nullable=True)  # JSON string for additional data
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    on_chain_timestamp = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("idx_vault_created", "vault_id", "created_at"),
        Index("idx_owner_type", "owner_pubkey", "transaction_type"),
        Index("idx_signature", "signature"),
    )

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": self.id,
            "vault_id": self.vault_id,
            "owner_pubkey": self.owner_pubkey,
            "transaction_type": self.transaction_type.value if self.transaction_type else None,
            "amount": self.amount,
            "signature": self.signature,
            "slot": self.slot,
            "from_vault": self.from_vault,
            "to_vault": self.to_vault,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "on_chain_timestamp": self.on_chain_timestamp.isoformat() if self.on_chain_timestamp else None,
        }


class BalanceSnapshot(Base):
    """Balance snapshot for historical tracking"""
    __tablename__ = "balance_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    vault_id = Column(Integer, nullable=False, index=True)
    owner_pubkey = Column(String(44), nullable=False, index=True)
    
    # Snapshot balances
    total_balance = Column(BigInteger, nullable=False)
    locked_balance = Column(BigInteger, nullable=False)
    available_balance = Column(BigInteger, nullable=False)
    
    # Snapshot timestamp
    snapshot_at = Column(DateTime, default=func.now(), nullable=False, index=True)

    __table_args__ = (
        Index("idx_vault_snapshot", "vault_id", "snapshot_at"),
    )

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": self.id,
            "vault_id": self.vault_id,
            "owner_pubkey": self.owner_pubkey,
            "total_balance": self.total_balance,
            "locked_balance": self.locked_balance,
            "available_balance": self.available_balance,
            "snapshot_at": self.snapshot_at.isoformat() if self.snapshot_at else None,
        }


class ReconciliationLog(Base):
    """Reconciliation log for on-chain vs off-chain state"""
    __tablename__ = "reconciliation_logs"

    id = Column(Integer, primary_key=True, index=True)
    vault_id = Column(Integer, nullable=False, index=True)
    owner_pubkey = Column(String(44), nullable=False, index=True)
    
    # On-chain values
    on_chain_total = Column(BigInteger, nullable=False)
    on_chain_locked = Column(BigInteger, nullable=False)
    on_chain_available = Column(BigInteger, nullable=False)
    
    # Off-chain values
    off_chain_total = Column(BigInteger, nullable=False)
    off_chain_locked = Column(BigInteger, nullable=False)
    off_chain_available = Column(BigInteger, nullable=False)
    
    # Discrepancies
    total_diff = Column(BigInteger, nullable=False)
    locked_diff = Column(BigInteger, nullable=False)
    available_diff = Column(BigInteger, nullable=False)
    
    # Status
    resolved = Column(Integer, default=0, nullable=False)  # 0 = unresolved, 1 = resolved
    resolution_note = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("idx_vault_resolved", "vault_id", "resolved"),
        Index("idx_created_at", "created_at"),
    )

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": self.id,
            "vault_id": self.vault_id,
            "owner_pubkey": self.owner_pubkey,
            "on_chain_total": self.on_chain_total,
            "on_chain_locked": self.on_chain_locked,
            "on_chain_available": self.on_chain_available,
            "off_chain_total": self.off_chain_total,
            "off_chain_locked": self.off_chain_locked,
            "off_chain_available": self.off_chain_available,
            "total_diff": self.total_diff,
            "locked_diff": self.locked_diff,
            "available_diff": self.available_diff,
            "resolved": bool(self.resolved),
            "resolution_note": self.resolution_note,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }

