"""
Transaction Builder Service
Builds Solana transactions for vault operations
"""
from typing import Optional, List
from solders.pubkey import Pubkey
from solders.keypair import Keypair
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed
from solana.transaction import Transaction
from solana.system_program import create_account
from spl.token.instructions import transfer, TransferParams
from spl.token.constants import TOKEN_PROGRAM_ID
import os
import base58


class TransactionBuilder:
    """Builds Solana transactions for vault operations"""

    def __init__(self, rpc_url: Optional[str] = None):
        self.rpc_url = rpc_url or os.getenv(
            "SOLANA_RPC_URL", "https://api.devnet.solana.com"
        )
        self.client = AsyncClient(self.rpc_url, commitment=Confirmed)
        self.program_id = Pubkey.from_string(
            os.getenv("PROGRAM_ID", "YourProgramIdHere")
        )
        self.usdt_mint = Pubkey.from_string(
            os.getenv("USDT_MINT", "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB")
        )  # Default to devnet USDT

    def _derive_vault_pda(self, user_pubkey: Pubkey) -> tuple[Pubkey, int]:
        """Derive vault PDA from user pubkey"""
        seeds = [b"vault", bytes(user_pubkey)]
        vault_pubkey, bump = Pubkey.find_program_address(seeds, self.program_id)
        return vault_pubkey, bump

    def _get_associated_token_address(
        self, wallet: Pubkey, mint: Pubkey
    ) -> Pubkey:
        """Get associated token account address"""
        # This is a simplified version - in production, use spl-token's get_associated_token_address
        # For now, we'll assume the token account is derived or provided
        seeds = [
            bytes(wallet),
            bytes(TOKEN_PROGRAM_ID),
            bytes(mint),
        ]
        # This is not the actual ATA derivation - use proper ATA library
        # For production, use: from spl.token.associated_token import get_associated_token_address
        raise NotImplementedError(
            "Use spl.token.associated_token.get_associated_token_address in production"
        )

    async def build_initialize_vault_tx(
        self, user_pubkey: Pubkey
    ) -> Transaction:
        """
        Build transaction to initialize vault
        
        Args:
            user_pubkey: User's public key
        
        Returns:
            Transaction object
        """
        # Get recent blockhash
        recent_blockhash = await self.client.get_latest_blockhash(commitment=Confirmed)
        blockhash = recent_blockhash.value.blockhash

        # Derive vault PDA
        vault_pubkey, bump = self._derive_vault_pda(user_pubkey)

        # Build instruction data for initialize_vault
        # This is a simplified version - in production, use Anchor's IDL to build instructions
        # Instruction format: [discriminator(8), ...]
        # For Anchor programs, use anchorpy or build manually from IDL

        # Create transaction
        tx = Transaction()
        tx.recent_blockhash = blockhash
        tx.fee_payer = user_pubkey

        # Add initialize_vault instruction
        # In production, use anchorpy or manually construct from IDL
        # For now, this is a placeholder structure
        # tx.add(initialize_vault_instruction(...))

        return tx

    async def build_deposit_tx(
        self, user_pubkey: Pubkey, amount: int
    ) -> Transaction:
        """
        Build transaction to deposit collateral
        
        Args:
            user_pubkey: User's public key
            amount: Amount in lamports
        
        Returns:
            Transaction object
        """
        # Get recent blockhash
        recent_blockhash = await self.client.get_latest_blockhash(commitment=Confirmed)
        blockhash = recent_blockhash.value.blockhash

        # Derive vault PDA
        vault_pubkey, bump = self._derive_vault_pda(user_pubkey)

        # Get token accounts (simplified - in production, derive ATAs properly)
        # user_token_account = get_associated_token_address(user_pubkey, self.usdt_mint)
        # vault_token_account = get_associated_token_address(vault_pubkey, self.usdt_mint)

        # Create transaction
        tx = Transaction()
        tx.recent_blockhash = blockhash
        tx.fee_payer = user_pubkey

        # Add deposit instruction
        # In production, use anchorpy to build from IDL:
        # from anchorpy import Program
        # program = Program(idl, self.program_id, self.client)
        # deposit_ix = program.instruction["deposit"](amount, ctx=...)
        # tx.add(deposit_ix)

        return tx

    async def build_withdraw_tx(
        self, user_pubkey: Pubkey, amount: int
    ) -> Transaction:
        """
        Build transaction to withdraw collateral
        
        Args:
            user_pubkey: User's public key
            amount: Amount in lamports
        
        Returns:
            Transaction object
        """
        # Get recent blockhash
        recent_blockhash = await self.client.get_latest_blockhash(commitment=Confirmed)
        blockhash = recent_blockhash.value.blockhash

        # Derive vault PDA
        vault_pubkey, bump = self._derive_vault_pda(user_pubkey)

        # Create transaction
        tx = Transaction()
        tx.recent_blockhash = blockhash
        tx.fee_payer = user_pubkey

        # Add withdraw instruction
        # In production, use anchorpy to build from IDL

        return tx

    async def build_lock_collateral_tx(
        self, vault_pubkey: Pubkey, amount: int, caller_program: Pubkey
    ) -> Transaction:
        """
        Build transaction to lock collateral (for CPI from position manager)
        
        Args:
            vault_pubkey: Vault PDA pubkey
            amount: Amount to lock
            caller_program: Program making the CPI call
        
        Returns:
            Transaction object
        """
        # Get recent blockhash
        recent_blockhash = await self.client.get_latest_blockhash(commitment=Confirmed)
        blockhash = recent_blockhash.value.blockhash

        # Create transaction
        tx = Transaction()
        tx.recent_blockhash = blockhash
        tx.fee_payer = caller_program

        # Add lock_collateral instruction
        # In production, this would be called via CPI from position manager

        return tx

    async def build_unlock_collateral_tx(
        self, vault_pubkey: Pubkey, amount: int, caller_program: Pubkey
    ) -> Transaction:
        """
        Build transaction to unlock collateral (for CPI from position manager)
        
        Args:
            vault_pubkey: Vault PDA pubkey
            amount: Amount to unlock
            caller_program: Program making the CPI call
        
        Returns:
            Transaction object
        """
        # Get recent blockhash
        recent_blockhash = await self.client.get_latest_blockhash(commitment=Confirmed)
        blockhash = recent_blockhash.value.blockhash

        # Create transaction
        tx = Transaction()
        tx.recent_blockhash = blockhash
        tx.fee_payer = caller_program

        # Add unlock_collateral instruction

        return tx

    async def close(self):
        """Close RPC connection"""
        await self.client.close()

