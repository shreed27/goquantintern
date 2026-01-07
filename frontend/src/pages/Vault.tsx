import { useState, useEffect } from 'react'
import { useWallet } from '@solana/wallet-adapter-react'
import { useSearchParams } from 'react-router-dom'
import { ArrowDown, ArrowUp, RefreshCw, CheckCircle, XCircle } from 'lucide-react'
import { vaultAPI } from '../services/api'
import { formatLamports } from '../utils/format'

const Vault = () => {
  const { publicKey } = useWallet()
  const [searchParams] = useSearchParams()
  const action = searchParams.get('action') || 'deposit'
  
  const [amount, setAmount] = useState('')
  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [balance, setBalance] = useState<any>(null)

  useEffect(() => {
    if (publicKey) {
      loadBalance()
    }
  }, [publicKey])

  const loadBalance = async () => {
    if (!publicKey) return
    try {
      const data = await vaultAPI.getBalance(publicKey.toString())
      setBalance(data)
    } catch (err) {
      console.error('Failed to load balance:', err)
    }
  }

  const handleDeposit = async () => {
    if (!publicKey || !amount) return
    
    setLoading(true)
    setError(null)
    setSuccess(null)
    
    try {
      const lamports = parseFloat(amount) * 1_000_000 // Convert USDT to lamports
      const result = await vaultAPI.deposit({
        user_pubkey: publicKey.toString(),
        amount: lamports,
      })
      
      if (result.success) {
        setSuccess(`Deposit successful! Transaction: ${result.signature?.slice(0, 8)}...`)
        setAmount('')
        await loadBalance()
      } else {
        setError(result.error || 'Deposit failed')
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Deposit failed')
    } finally {
      setLoading(false)
    }
  }

  const handleWithdraw = async () => {
    if (!publicKey || !amount) return
    
    setLoading(true)
    setError(null)
    setSuccess(null)
    
    try {
      const lamports = parseFloat(amount) * 1_000_000 // Convert USDT to lamports
      const result = await vaultAPI.withdraw({
        user_pubkey: publicKey.toString(),
        amount: lamports,
        check_positions: true,
      })
      
      if (result.success) {
        setSuccess(`Withdrawal successful! Transaction: ${result.signature?.slice(0, 8)}...`)
        setAmount('')
        await loadBalance()
      } else {
        setError(result.error || 'Withdrawal failed')
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Withdrawal failed')
    } finally {
      setLoading(false)
    }
  }

  const handleReconcile = async () => {
    if (!publicKey) return
    
    setLoading(true)
    setError(null)
    
    try {
      await vaultAPI.reconcile(publicKey.toString())
      setSuccess('Vault reconciled successfully!')
      await loadBalance()
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Reconciliation failed')
    } finally {
      setLoading(false)
    }
  }

  if (!publicKey) {
    return (
      <div className="card p-8 text-center">
        <p className="text-white/70">Please connect your wallet</p>
      </div>
    )
  }

  const availableBalance = balance?.vault?.available_balance || 0
  const maxWithdraw = availableBalance / 1_000_000

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Vault Operations</h1>
          <p className="text-white/70">Deposit or withdraw collateral from your vault</p>
        </div>
        <button
          onClick={handleReconcile}
          disabled={loading}
          className="btn-secondary flex items-center space-x-2"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          <span>Reconcile</span>
        </button>
      </div>

      {/* Balance Display */}
      {balance?.vault && (
        <div className="card p-6">
          <h2 className="text-xl font-bold text-white mb-4">Current Balance</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <p className="text-white/70 text-sm mb-1">Total Balance</p>
              <p className="text-2xl font-bold text-white">
                {formatLamports(balance.vault.total_balance)} USDT
              </p>
            </div>
            <div>
              <p className="text-white/70 text-sm mb-1">Available</p>
              <p className="text-2xl font-bold text-green-400">
                {formatLamports(balance.vault.available_balance)} USDT
              </p>
            </div>
            <div>
              <p className="text-white/70 text-sm mb-1">Locked</p>
              <p className="text-2xl font-bold text-yellow-400">
                {formatLamports(balance.vault.locked_balance)} USDT
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Action Tabs */}
      <div className="flex space-x-4 mb-6">
        <button
          onClick={() => window.location.href = '/vault?action=deposit'}
          className={`px-6 py-3 rounded-lg font-semibold transition-all ${
            action === 'deposit'
              ? 'bg-gradient-to-r from-blue-500 to-purple-600 text-white'
              : 'bg-white/10 text-white/70 hover:bg-white/20'
          }`}
        >
          <ArrowDown className="w-5 h-5 inline mr-2" />
          Deposit
        </button>
        <button
          onClick={() => window.location.href = '/vault?action=withdraw'}
          className={`px-6 py-3 rounded-lg font-semibold transition-all ${
            action === 'withdraw'
              ? 'bg-gradient-to-r from-blue-500 to-purple-600 text-white'
              : 'bg-white/10 text-white/70 hover:bg-white/20'
          }`}
        >
          <ArrowUp className="w-5 h-5 inline mr-2" />
          Withdraw
        </button>
      </div>

      {/* Deposit Form */}
      {action === 'deposit' && (
        <div className="card p-8">
          <div className="max-w-md mx-auto">
            <h2 className="text-2xl font-bold text-white mb-6 text-center">Deposit Collateral</h2>
            
            <div className="space-y-4">
              <div>
                <label className="block text-white/70 text-sm mb-2">Amount (USDT)</label>
                <input
                  type="number"
                  step="0.000001"
                  min="0"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  placeholder="0.00"
                  className="input-field"
                />
                <p className="text-white/50 text-xs mt-1">
                  Minimum: 0.000001 USDT
                </p>
              </div>

              {success && (
                <div className="p-4 bg-green-500/20 border border-green-500/50 rounded-lg flex items-center space-x-2">
                  <CheckCircle className="w-5 h-5 text-green-400" />
                  <p className="text-green-200">{success}</p>
                </div>
              )}

              {error && (
                <div className="p-4 bg-red-500/20 border border-red-500/50 rounded-lg flex items-center space-x-2">
                  <XCircle className="w-5 h-5 text-red-400" />
                  <p className="text-red-200">{error}</p>
                </div>
              )}

              <button
                onClick={handleDeposit}
                disabled={loading || !amount || parseFloat(amount) <= 0}
                className="btn-primary w-full"
              >
                {loading ? 'Processing...' : 'Deposit USDT'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Withdraw Form */}
      {action === 'withdraw' && (
        <div className="card p-8">
          <div className="max-w-md mx-auto">
            <h2 className="text-2xl font-bold text-white mb-6 text-center">Withdraw Collateral</h2>
            
            <div className="space-y-4">
              <div>
                <label className="block text-white/70 text-sm mb-2">Amount (USDT)</label>
                <input
                  type="number"
                  step="0.000001"
                  min="0"
                  max={maxWithdraw}
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  placeholder="0.00"
                  className="input-field"
                />
                <div className="flex justify-between mt-1">
                  <p className="text-white/50 text-xs">
                    Available: {formatLamports(availableBalance)} USDT
                  </p>
                  <button
                    onClick={() => setAmount(maxWithdraw.toString())}
                    className="text-blue-400 text-xs hover:text-blue-300"
                  >
                    Max
                  </button>
                </div>
              </div>

              {success && (
                <div className="p-4 bg-green-500/20 border border-green-500/50 rounded-lg flex items-center space-x-2">
                  <CheckCircle className="w-5 h-5 text-green-400" />
                  <p className="text-green-200">{success}</p>
                </div>
              )}

              {error && (
                <div className="p-4 bg-red-500/20 border border-red-500/50 rounded-lg flex items-center space-x-2">
                  <XCircle className="w-5 h-5 text-red-400" />
                  <p className="text-red-200">{error}</p>
                </div>
              )}

              <button
                onClick={handleWithdraw}
                disabled={loading || !amount || parseFloat(amount) <= 0 || parseFloat(amount) > maxWithdraw}
                className="btn-primary w-full"
              >
                {loading ? 'Processing...' : 'Withdraw USDT'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Vault

