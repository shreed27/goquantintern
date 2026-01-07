import { useState, useEffect } from 'react'
import { useWallet } from '@solana/wallet-adapter-react'
import { Wallet, TrendingUp, ArrowDown, ArrowUp, Activity } from 'lucide-react'
import { vaultAPI, VaultBalance, TVLData } from '../services/api'
import { formatLamports } from '../utils/format'

const Dashboard = () => {
  const { publicKey } = useWallet()
  const [balance, setBalance] = useState<VaultBalance | null>(null)
  const [tvl, setTVL] = useState<TVLData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (publicKey) {
      loadData()
    } else {
      setLoading(false)
    }
  }, [publicKey])

  const loadData = async () => {
    if (!publicKey) return
    
    setLoading(true)
    setError(null)
    
    try {
      const [balanceData, tvlData] = await Promise.all([
        vaultAPI.getBalance(publicKey.toString()),
        vaultAPI.getTVL(),
      ])
      setBalance(balanceData)
      setTVL(tvlData)
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to load data')
    } finally {
      setLoading(false)
    }
  }

  const handleInitialize = async () => {
    if (!publicKey) return
    
    try {
      await vaultAPI.initialize({ user_pubkey: publicKey.toString() })
      await loadData()
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to initialize vault')
    }
  }

  if (!publicKey) {
    return (
      <div className="card p-8 text-center">
        <Wallet className="w-16 h-16 mx-auto mb-4 text-white/50" />
        <h2 className="text-2xl font-bold text-white mb-2">Connect Your Wallet</h2>
        <p className="text-white/70">Please connect your Solana wallet to access your vault</p>
      </div>
    )
  }

  if (loading) {
    return (
      <div className="card p-8 text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-white mx-auto"></div>
        <p className="text-white/70 mt-4">Loading vault data...</p>
      </div>
    )
  }

  const hasVault = balance?.vault !== undefined && balance.success

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Dashboard</h1>
          <p className="text-white/70">Manage your collateral vault</p>
        </div>
        <button
          onClick={loadData}
          className="btn-secondary flex items-center space-x-2"
        >
          <Activity className="w-4 h-4" />
          <span>Refresh</span>
        </button>
      </div>

      {error && (
        <div className="card p-4 bg-red-500/20 border-red-500/50">
          <p className="text-red-200">{error}</p>
        </div>
      )}

      {!hasVault ? (
        <div className="card p-8 text-center">
          <Wallet className="w-16 h-16 mx-auto mb-4 text-white/50" />
          <h2 className="text-2xl font-bold text-white mb-2">No Vault Found</h2>
          <p className="text-white/70 mb-6">Initialize a new vault to start managing your collateral</p>
          <button onClick={handleInitialize} className="btn-primary">
            Initialize Vault
          </button>
        </div>
      ) : (
        <>
          {/* Balance Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-white/70 text-sm font-medium">Total Balance</h3>
                <Wallet className="w-5 h-5 text-blue-400" />
              </div>
              <p className="text-3xl font-bold text-white">
                {formatLamports(balance.vault?.total_balance || 0)}
              </p>
              <p className="text-white/50 text-sm mt-1">USDT</p>
            </div>

            <div className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-white/70 text-sm font-medium">Available</h3>
                <ArrowDown className="w-5 h-5 text-green-400" />
              </div>
              <p className="text-3xl font-bold text-white">
                {formatLamports(balance.vault?.available_balance || 0)}
              </p>
              <p className="text-white/50 text-sm mt-1">USDT</p>
            </div>

            <div className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-white/70 text-sm font-medium">Locked</h3>
                <ArrowUp className="w-5 h-5 text-yellow-400" />
              </div>
              <p className="text-3xl font-bold text-white">
                {formatLamports(balance.vault?.locked_balance || 0)}
              </p>
              <p className="text-white/50 text-sm mt-1">USDT</p>
            </div>

            <div className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-white/70 text-sm font-medium">Total Deposited</h3>
                <TrendingUp className="w-5 h-5 text-purple-400" />
              </div>
              <p className="text-3xl font-bold text-white">
                {formatLamports(balance.vault?.total_deposited || 0)}
              </p>
              <p className="text-white/50 text-sm mt-1">USDT</p>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="card p-6">
            <h2 className="text-xl font-bold text-white mb-4">Quick Actions</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <button
                onClick={() => window.location.href = '/vault?action=deposit'}
                className="btn-primary w-full"
              >
                Deposit Collateral
              </button>
              <button
                onClick={() => window.location.href = '/vault?action=withdraw'}
                className="btn-secondary w-full"
              >
                Withdraw Collateral
              </button>
            </div>
          </div>

          {/* TVL Overview */}
          {tvl && (
            <div className="card p-6">
              <h2 className="text-xl font-bold text-white mb-4">System Overview</h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <p className="text-white/70 text-sm mb-1">Total Value Locked</p>
                  <p className="text-2xl font-bold text-white">{formatLamports(tvl.tvl)} USDT</p>
                </div>
                <div>
                  <p className="text-white/70 text-sm mb-1">Active Vaults</p>
                  <p className="text-2xl font-bold text-white">{tvl.vault_count}</p>
                </div>
                <div>
                  <p className="text-white/70 text-sm mb-1">Your Share</p>
                  <p className="text-2xl font-bold text-white">
                    {tvl.tvl > 0
                      ? ((balance.vault?.total_balance || 0) / tvl.tvl * 100).toFixed(2)
                      : 0}%
                  </p>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}

export default Dashboard

