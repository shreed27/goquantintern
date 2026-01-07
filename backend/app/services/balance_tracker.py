"""
Balance Tracker Service
Monitors and reconciles vault balances between on-chain and off-chain state
"""
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from solders.pubkey import Pubkey
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed
import struct

from app.models.vault import Vault, BalanceSnapshot, ReconciliationLog
from app.services.transaction_builder import TransactionBuilder


class BalanceTracker:
    """Tracks and reconciles vault balances"""

    def __init__(self, rpc_url: Optional[str] = None):
        import os

        self.rpc_url = rpc_url or os.getenv(
            "SOLANA_RPC_URL", "https://api.devnet.solana.com"
        )
        self.client = AsyncClient(self.rpc_url, commitment=Confirmed)
        self.program_id = Pubkey.from_string(
            os.getenv("PROGRAM_ID", "YourProgramIdHere")
        )

    async def get_on_chain_balance(self, vault_pubkey: Pubkey) -> Dict[str, Any]:
        """
        Fetch vault balance from on-chain account data
        
        Args:
            vault_pubkey: Vault PDA pubkey
        
        Returns:
            Dict with on-chain balance information
        """
        try:
            account_info = await self.client.get_account_info(vault_pubkey)
            
            if not account_info.value or not account_info.value.data:
                return {
                    "success": False,
                    "error": "Vault account not found",
                }

            # Parse account data according to CollateralVault structure
            # Structure: owner(32) + token_account(32) + total_balance(8) + 
            #           locked_balance(8) + available_balance(8) + 
            #           total_deposited(8) + total_withdrawn(8) + created_at(8) + bump(1)
            data = account_info.value.data
            
            if len(data) < 113:  # Minimum expected size
                return {
                    "success": False,
                    "error": "Invalid account data",
                }

            # Skip discriminator (8 bytes) and owner (32 bytes), token_account (32 bytes)
            offset = 8 + 32 + 32
            total_balance = struct.unpack("<Q", data[offset : offset + 8])[0]
            offset += 8
            locked_balance = struct.unpack("<Q", data[offset : offset + 8])[0]
            offset += 8
            available_balance = struct.unpack("<Q", data[offset : offset + 8])[0]
            offset += 8
            total_deposited = struct.unpack("<Q", data[offset : offset + 8])[0]
            offset += 8
            total_withdrawn = struct.unpack("<Q", data[offset : offset + 8])[0]

            return {
                "success": True,
                "total_balance": total_balance,
                "locked_balance": locked_balance,
                "available_balance": available_balance,
                "total_deposited": total_deposited,
                "total_withdrawn": total_withdrawn,
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def reconcile_vault(
        self, db: Session, user_pubkey: str
    ) -> Dict[str, Any]:
        """
        Reconcile on-chain and off-chain vault balances
        
        Args:
            db: Database session
            user_pubkey: User's public key
        
        Returns:
            Dict with reconciliation result
        """
        try:
            vault = db.query(Vault).filter(Vault.owner_pubkey == user_pubkey).first()
            if not vault:
                return {"success": False, "error": "Vault not found"}

            # Get on-chain balance
            vault_pubkey = Pubkey.from_string(vault.vault_pubkey)
            on_chain = await self.get_on_chain_balance(vault_pubkey)

            if not on_chain.get("success"):
                return on_chain

            # Calculate discrepancies
            total_diff = on_chain["total_balance"] - vault.total_balance
            locked_diff = on_chain["locked_balance"] - vault.locked_balance
            available_diff = on_chain["available_balance"] - vault.available_balance

            # Update off-chain state to match on-chain
            vault.total_balance = on_chain["total_balance"]
            vault.locked_balance = on_chain["locked_balance"]
            vault.available_balance = on_chain["available_balance"]
            vault.total_deposited = on_chain["total_deposited"]
            vault.total_withdrawn = on_chain["total_withdrawn"]

            # Create reconciliation log if there are discrepancies
            if total_diff != 0 or locked_diff != 0 or available_diff != 0:
                log = ReconciliationLog(
                    vault_id=vault.id,
                    owner_pubkey=user_pubkey,
                    on_chain_total=on_chain["total_balance"],
                    on_chain_locked=on_chain["locked_balance"],
                    on_chain_available=on_chain["available_balance"],
                    off_chain_total=vault.total_balance,
                    off_chain_locked=vault.locked_balance,
                    off_chain_available=vault.available_balance,
                    total_diff=total_diff,
                    locked_diff=locked_diff,
                    available_diff=available_diff,
                    resolved=0,
                )
                db.add(log)

            db.commit()

            return {
                "success": True,
                "reconciled": True,
                "discrepancies": {
                    "total_diff": total_diff,
                    "locked_diff": locked_diff,
                    "available_diff": available_diff,
                },
                "on_chain": on_chain,
                "off_chain": {
                    "total_balance": vault.total_balance,
                    "locked_balance": vault.locked_balance,
                    "available_balance": vault.available_balance,
                },
            }

        except Exception as e:
            db.rollback()
            return {"success": False, "error": str(e)}

    async def create_balance_snapshot(
        self, db: Session, user_pubkey: str
    ) -> Dict[str, Any]:
        """
        Create a balance snapshot for historical tracking
        
        Args:
            db: Database session
            user_pubkey: User's public key
        
        Returns:
            Dict with snapshot result
        """
        try:
            vault = db.query(Vault).filter(Vault.owner_pubkey == user_pubkey).first()
            if not vault:
                return {"success": False, "error": "Vault not found"}

            snapshot = BalanceSnapshot(
                vault_id=vault.id,
                owner_pubkey=user_pubkey,
                total_balance=vault.total_balance,
                locked_balance=vault.locked_balance,
                available_balance=vault.available_balance,
            )
            db.add(snapshot)
            db.commit()
            db.refresh(snapshot)

            return {"success": True, "snapshot": snapshot.to_dict()}

        except Exception as e:
            db.rollback()
            return {"success": False, "error": str(e)}

    async def calculate_available_balance(
        self, total_balance: int, locked_balance: int
    ) -> int:
        """
        Calculate available balance (total - locked)
        
        Args:
            total_balance: Total vault balance
            locked_balance: Locked balance
        
        Returns:
            Available balance
        """
        return max(0, total_balance - locked_balance)

    async def close(self):
        """Close RPC connection"""
        await self.client.close()

