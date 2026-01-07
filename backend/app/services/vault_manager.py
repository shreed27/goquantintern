"""
Vault Manager Service
Handles vault lifecycle, deposits, withdrawals, and state queries
"""
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed
from solana.transaction import Transaction
import base58
import os

from app.models.vault import Vault, Transaction as TransactionModel, TransactionType
from app.services.transaction_builder import TransactionBuilder
from app.services.balance_tracker import BalanceTracker


class VaultManager:
    """Manages vault operations and state"""

    def __init__(self, rpc_url: Optional[str] = None):
        self.rpc_url = rpc_url or os.getenv(
            "SOLANA_RPC_URL", "https://api.devnet.solana.com"
        )
        self.client = AsyncClient(self.rpc_url, commitment=Confirmed)
        self.transaction_builder = TransactionBuilder(self.rpc_url)
        self.balance_tracker = BalanceTracker(self.rpc_url)
        self.program_id = Pubkey.from_string(
            os.getenv("PROGRAM_ID", "YourProgramIdHere")
        )

    async def initialize_vault(
        self, db: Session, user_pubkey: str, user_keypair: Optional[Keypair] = None
    ) -> Dict[str, Any]:
        """
        Initialize a new vault for a user
        
        Args:
            db: Database session
            user_pubkey: User's public key (base58 string)
            user_keypair: Optional keypair for signing (if not provided, fetches from env)
        
        Returns:
            Dict with vault info and transaction signature
        """
        try:
            user_pubkey_obj = Pubkey.from_string(user_pubkey)

            # Check if vault already exists
            existing_vault = (
                db.query(Vault).filter(Vault.owner_pubkey == user_pubkey).first()
            )
            if existing_vault:
                return {
                    "success": True,
                    "vault": existing_vault.to_dict(),
                    "message": "Vault already exists",
                }

            # Build initialize vault transaction
            tx_builder = await self.transaction_builder.build_initialize_vault_tx(
                user_pubkey_obj
            )

            # Sign and send transaction
            if user_keypair is None:
                # Load from environment or keypair file
                keypair_path = os.getenv("WALLET_KEYPAIR_PATH")
                if keypair_path:
                    with open(keypair_path, "r") as f:
                        keypair = Keypair.from_base58_string(f.read().strip())
                else:
                    raise ValueError("Keypair required for transaction signing")
            else:
                keypair = user_keypair

            tx_builder.sign(keypair)
            signature = await self.client.send_transaction(
                tx_builder, keypair, commitment=Confirmed
            )

            # Derive vault PDA
            vault_pubkey = self._derive_vault_pda(user_pubkey_obj)

            # Create vault record in database
            vault = Vault(
                owner_pubkey=user_pubkey,
                vault_pubkey=str(vault_pubkey),
                token_account_pubkey="",  # Will be updated after confirmation
                status="active",
            )
            db.add(vault)
            db.commit()
            db.refresh(vault)

            # Record transaction
            tx_record = TransactionModel(
                vault_id=vault.id,
                owner_pubkey=user_pubkey,
                transaction_type=TransactionType.DEPOSIT,
                amount=0,
                signature=str(signature.value) if hasattr(signature, "value") else None,
            )
            db.add(tx_record)
            db.commit()

            return {
                "success": True,
                "vault": vault.to_dict(),
                "signature": str(signature.value) if hasattr(signature, "value") else str(signature),
            }

        except Exception as e:
            db.rollback()
            return {"success": False, "error": str(e)}

    async def deposit(
        self,
        db: Session,
        user_pubkey: str,
        amount: int,
        user_keypair: Optional[Keypair] = None,
    ) -> Dict[str, Any]:
        """
        Deposit collateral into vault
        
        Args:
            db: Database session
            user_pubkey: User's public key
            amount: Amount in lamports (1 USDT = 1,000,000 lamports)
            user_keypair: User's keypair for signing
        
        Returns:
            Dict with transaction result
        """
        try:
            # Validate amount
            if amount <= 0:
                return {"success": False, "error": "Invalid amount"}

            # Get vault from database
            vault = db.query(Vault).filter(Vault.owner_pubkey == user_pubkey).first()
            if not vault:
                return {"success": False, "error": "Vault not found"}

            # Build deposit transaction
            user_pubkey_obj = Pubkey.from_string(user_pubkey)
            tx_builder = await self.transaction_builder.build_deposit_tx(
                user_pubkey_obj, amount
            )

            # Sign and send
            if user_keypair is None:
                keypair_path = os.getenv("WALLET_KEYPAIR_PATH")
                if keypair_path:
                    with open(keypair_path, "r") as f:
                        keypair = Keypair.from_base58_string(f.read().strip())
                else:
                    raise ValueError("Keypair required")
            else:
                keypair = user_keypair

            tx_builder.sign(keypair)
            signature = await self.client.send_transaction(
                tx_builder, keypair, commitment=Confirmed
            )

            # Wait for confirmation
            await self.client.confirm_transaction(
                signature.value if hasattr(signature, "value") else signature,
                commitment=Confirmed,
            )

            # Update vault balance (will be reconciled by balance tracker)
            vault.total_balance += amount
            vault.available_balance += amount
            vault.total_deposited += amount
            db.commit()

            # Record transaction
            tx_record = TransactionModel(
                vault_id=vault.id,
                owner_pubkey=user_pubkey,
                transaction_type=TransactionType.DEPOSIT,
                amount=amount,
                signature=str(signature.value) if hasattr(signature, "value") else None,
            )
            db.add(tx_record)
            db.commit()

            return {
                "success": True,
                "signature": str(signature.value) if hasattr(signature, "value") else str(signature),
                "new_balance": vault.total_balance,
            }

        except Exception as e:
            db.rollback()
            return {"success": False, "error": str(e)}

    async def withdraw(
        self,
        db: Session,
        user_pubkey: str,
        amount: int,
        user_keypair: Optional[Keypair] = None,
        check_positions: bool = True,
    ) -> Dict[str, Any]:
        """
        Withdraw collateral from vault
        
        Args:
            db: Database session
            user_pubkey: User's public key
            amount: Amount in lamports
            user_keypair: User's keypair for signing
            check_positions: Whether to check for open positions (should be done off-chain)
        
        Returns:
            Dict with transaction result
        """
        try:
            # Validate amount
            if amount <= 0:
                return {"success": False, "error": "Invalid amount"}

            # Get vault
            vault = db.query(Vault).filter(Vault.owner_pubkey == user_pubkey).first()
            if not vault:
                return {"success": False, "error": "Vault not found"}

            # Check available balance
            if vault.available_balance < amount:
                return {"success": False, "error": "Insufficient available balance"}

            # Note: Position check should be done by calling position manager service
            # This is a placeholder for that integration
            if check_positions:
                # TODO: Integrate with position manager to check open positions
                pass

            # Build withdraw transaction
            user_pubkey_obj = Pubkey.from_string(user_pubkey)
            tx_builder = await self.transaction_builder.build_withdraw_tx(
                user_pubkey_obj, amount
            )

            # Sign and send
            if user_keypair is None:
                keypair_path = os.getenv("WALLET_KEYPAIR_PATH")
                if keypair_path:
                    with open(keypair_path, "r") as f:
                        keypair = Keypair.from_base58_string(f.read().strip())
                else:
                    raise ValueError("Keypair required")
            else:
                keypair = user_keypair

            tx_builder.sign(keypair)
            signature = await self.client.send_transaction(
                tx_builder, keypair, commitment=Confirmed
            )

            # Wait for confirmation
            await self.client.confirm_transaction(
                signature.value if hasattr(signature, "value") else signature,
                commitment=Confirmed,
            )

            # Update vault balance
            vault.total_balance -= amount
            vault.available_balance -= amount
            vault.total_withdrawn += amount
            db.commit()

            # Record transaction
            tx_record = TransactionModel(
                vault_id=vault.id,
                owner_pubkey=user_pubkey,
                transaction_type=TransactionType.WITHDRAWAL,
                amount=amount,
                signature=str(signature.value) if hasattr(signature, "value") else None,
            )
            db.add(tx_record)
            db.commit()

            return {
                "success": True,
                "signature": str(signature.value) if hasattr(signature, "value") else str(signature),
                "new_balance": vault.total_balance,
            }

        except Exception as e:
            db.rollback()
            return {"success": False, "error": str(e)}

    async def get_vault_balance(
        self, db: Session, user_pubkey: str
    ) -> Dict[str, Any]:
        """
        Get vault balance information
        
        Args:
            db: Database session
            user_pubkey: User's public key
        
        Returns:
            Dict with balance information
        """
        try:
            vault = db.query(Vault).filter(Vault.owner_pubkey == user_pubkey).first()
            if not vault:
                return {"success": False, "error": "Vault not found"}

            # Optionally reconcile with on-chain state
            on_chain_balance = await self.balance_tracker.get_on_chain_balance(
                Pubkey.from_string(vault.vault_pubkey)
            )

            return {
                "success": True,
                "vault": vault.to_dict(),
                "on_chain_balance": on_chain_balance,
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _derive_vault_pda(self, user_pubkey: Pubkey) -> Pubkey:
        """Derive vault PDA from user pubkey"""
        # This should match the Anchor program's PDA derivation
        seeds = [b"vault", bytes(user_pubkey)]
        vault_pubkey, _ = Pubkey.find_program_address(seeds, self.program_id)
        return vault_pubkey

    async def close(self):
        """Close RPC connection"""
        await self.client.close()

