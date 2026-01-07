"""
Vault Monitor Service
Continuously monitors vaults, detects anomalies, and tracks TVL
"""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from solders.pubkey import Pubkey
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed
import asyncio
import os
from datetime import datetime, timedelta

from app.database.schema import SessionLocal
from app.models.vault import Vault, BalanceSnapshot
from app.services.balance_tracker import BalanceTracker


class VaultMonitor:
    """Monitors vaults and tracks system metrics"""

    def __init__(self, rpc_url: Optional[str] = None):
        self.rpc_url = rpc_url or os.getenv(
            "SOLANA_RPC_URL", "https://api.devnet.solana.com"
        )
        self.client = AsyncClient(self.rpc_url, commitment=Confirmed)
        self.balance_tracker = BalanceTracker(self.rpc_url)
        self.monitoring = False
        self.reconcile_interval = int(os.getenv("RECONCILE_INTERVAL_SECONDS", "300"))  # 5 minutes
        self.snapshot_interval = int(os.getenv("SNAPSHOT_INTERVAL_SECONDS", "3600"))  # 1 hour

    async def start_monitoring(self):
        """Start background monitoring tasks"""
        self.monitoring = True
        
        # Start reconciliation task
        asyncio.create_task(self._reconciliation_loop())
        
        # Start snapshot task
        asyncio.create_task(self._snapshot_loop())
        
        # Start anomaly detection task
        asyncio.create_task(self._anomaly_detection_loop())
        
        # Start TVL tracking task
        asyncio.create_task(self._tvl_tracking_loop())

    async def _reconciliation_loop(self):
        """Periodically reconcile all vaults"""
        while self.monitoring:
            try:
                db = SessionLocal()
                vaults = db.query(Vault).filter(Vault.status == "active").all()
                
                for vault in vaults:
                    try:
                        await self.balance_tracker.reconcile_vault(
                            db, vault.owner_pubkey
                        )
                    except Exception as e:
                        print(f"Error reconciling vault {vault.owner_pubkey}: {e}")
                
                db.close()
                
            except Exception as e:
                print(f"Error in reconciliation loop: {e}")
            
            await asyncio.sleep(self.reconcile_interval)

    async def _snapshot_loop(self):
        """Create periodic balance snapshots"""
        while self.monitoring:
            try:
                db = SessionLocal()
                vaults = db.query(Vault).filter(Vault.status == "active").all()
                
                for vault in vaults:
                    try:
                        await self.balance_tracker.create_balance_snapshot(
                            db, vault.owner_pubkey
                        )
                    except Exception as e:
                        print(f"Error creating snapshot for {vault.owner_pubkey}: {e}")
                
                db.close()
                
            except Exception as e:
                print(f"Error in snapshot loop: {e}")
            
            await asyncio.sleep(self.snapshot_interval)

    async def _anomaly_detection_loop(self):
        """Detect anomalies in vault activity"""
        while self.monitoring:
            try:
                db = SessionLocal()
                vaults = db.query(Vault).filter(Vault.status == "active").all()
                
                for vault in vaults:
                    # Check for unusual balance changes
                    # Check for unauthorized access attempts
                    # Alert on suspicious activity
                    pass
                
                db.close()
                
            except Exception as e:
                print(f"Error in anomaly detection loop: {e}")
            
            await asyncio.sleep(60)  # Check every minute

    async def _tvl_tracking_loop(self):
        """Track Total Value Locked (TVL)"""
        while self.monitoring:
            try:
                db = SessionLocal()
                tvl = await self.calculate_tvl(db)
                
                # Store TVL metric (could be in a separate metrics table)
                print(f"Current TVL: {tvl} lamports")
                
                db.close()
                
            except Exception as e:
                print(f"Error in TVL tracking loop: {e}")
            
            await asyncio.sleep(60)  # Update every minute

    async def calculate_tvl(self, db: Session) -> int:
        """
        Calculate Total Value Locked across all vaults
        
        Args:
            db: Database session
        
        Returns:
            Total value locked in lamports
        """
        vaults = db.query(Vault).filter(Vault.status == "active").all()
        total = sum(vault.total_balance for vault in vaults)
        return total

    async def get_vault_metrics(self, db: Session, user_pubkey: str) -> Dict[str, Any]:
        """
        Get metrics for a specific vault
        
        Args:
            db: Database session
            user_pubkey: User's public key
        
        Returns:
            Dict with vault metrics
        """
        vault = db.query(Vault).filter(Vault.owner_pubkey == user_pubkey).first()
        if not vault:
            return {"success": False, "error": "Vault not found"}

        # Get recent snapshots
        snapshots = (
            db.query(BalanceSnapshot)
            .filter(BalanceSnapshot.vault_id == vault.id)
            .order_by(BalanceSnapshot.snapshot_at.desc())
            .limit(24)  # Last 24 hours
            .all()
        )

        return {
            "success": True,
            "vault": vault.to_dict(),
            "recent_snapshots": [s.to_dict() for s in snapshots],
        }

    async def detect_anomalies(self, db: Session) -> List[Dict[str, Any]]:
        """
        Detect anomalies across all vaults
        
        Args:
            db: Database session
        
        Returns:
            List of detected anomalies
        """
        anomalies = []
        
        # Check for balance discrepancies
        vaults = db.query(Vault).filter(Vault.status == "active").all()
        
        for vault in vaults:
            # Reconcile and check for discrepancies
            result = await self.balance_tracker.reconcile_vault(
                db, vault.owner_pubkey
            )
            
            if result.get("success") and result.get("discrepancies"):
                discrepancies = result["discrepancies"]
                if any(
                    abs(diff) > 0
                    for diff in [
                        discrepancies["total_diff"],
                        discrepancies["locked_diff"],
                        discrepancies["available_diff"],
                    ]
                ):
                    anomalies.append(
                        {
                            "type": "balance_discrepancy",
                            "vault": vault.owner_pubkey,
                            "discrepancies": discrepancies,
                        }
                    )
        
        return anomalies

    async def close(self):
        """Stop monitoring and close connections"""
        self.monitoring = False
        await self.client.close()
        await self.balance_tracker.close()

