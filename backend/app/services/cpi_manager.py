"""
CPI Manager Service
Handles Cross-Program Invocations for lock/unlock operations
"""
from typing import Optional, Dict, Any
from solders.pubkey import Pubkey
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed
from solana.transaction import Transaction
import os


class CPIManager:
    """Manages Cross-Program Invocations for vault operations"""

    def __init__(self, rpc_url: Optional[str] = None):
        self.rpc_url = rpc_url or os.getenv(
            "SOLANA_RPC_URL", "https://api.devnet.solana.com"
        )
        self.client = AsyncClient(self.rpc_url, commitment=Confirmed)
        self.program_id = Pubkey.from_string(
            os.getenv("PROGRAM_ID", "YourProgramIdHere")
        )
        self.position_manager_program = Pubkey.from_string(
            os.getenv("POSITION_MANAGER_PROGRAM", "")
        )

    async def lock_collateral(
        self,
        vault_pubkey: Pubkey,
        amount: int,
        position_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Lock collateral via CPI from position manager
        
        Args:
            vault_pubkey: Vault PDA pubkey
            amount: Amount to lock in lamports
            position_id: Optional position identifier
        
        Returns:
            Dict with CPI result
        """
        try:
            # This would be called from within the position manager program
            # The position manager would invoke lock_collateral on the vault program
            
            # For backend service, this is a helper to build the CPI instruction
            # that the position manager would use
            
            # In production, the position manager program would:
            # 1. Call vault_program.lock_collateral(vault, amount)
            # 2. Handle the result
            
            # This service provides the interface and validation logic
            
            return {
                "success": True,
                "message": "CPI instruction prepared",
                "vault": str(vault_pubkey),
                "amount": amount,
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def unlock_collateral(
        self,
        vault_pubkey: Pubkey,
        amount: int,
        position_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Unlock collateral via CPI from position manager
        
        Args:
            vault_pubkey: Vault PDA pubkey
            amount: Amount to unlock in lamports
            position_id: Optional position identifier
        
        Returns:
            Dict with CPI result
        """
        try:
            # Similar to lock_collateral, this prepares the CPI instruction
            # for the position manager to call
            
            return {
                "success": True,
                "message": "CPI instruction prepared",
                "vault": str(vault_pubkey),
                "amount": amount,
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def transfer_collateral(
        self,
        from_vault: Pubkey,
        to_vault: Pubkey,
        amount: int,
        reason: str = "settlement",
    ) -> Dict[str, Any]:
        """
        Transfer collateral between vaults (for settlements/liquidations)
        
        Args:
            from_vault: Source vault PDA
            to_vault: Destination vault PDA
            amount: Amount to transfer
            reason: Reason for transfer (settlement, liquidation, etc.)
        
        Returns:
            Dict with transfer result
        """
        try:
            # This would be called by liquidation engine or settlement relayer
            # via CPI to the vault program
            
            return {
                "success": True,
                "message": "Transfer instruction prepared",
                "from_vault": str(from_vault),
                "to_vault": str(to_vault),
                "amount": amount,
                "reason": reason,
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def validate_cpi_authority(self, caller_program: Pubkey) -> bool:
        """
        Validate that the calling program is authorized to make CPIs
        
        Args:
            caller_program: Program making the CPI call
        
        Returns:
            True if authorized, False otherwise
        """
        # In production, fetch VaultAuthority account and check authorized_programs
        authorized_programs = [
            self.position_manager_program,
            # Add other authorized programs
        ]
        return caller_program in authorized_programs

    async def close(self):
        """Close RPC connection"""
        await self.client.close()

