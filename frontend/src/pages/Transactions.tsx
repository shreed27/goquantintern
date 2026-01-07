import { useState, useEffect } from 'react'
import { useWallet } from '@solana/wallet-adapter-react'
import { ArrowDown, ArrowUp, Lock, Unlock, ArrowRightLeft, ExternalLink } from 'lucide-react'
import { vaultAPI, Transaction } from '../services/api'
import { formatLamports } from '../utils/format'
import { format } from 'date-fns'

const Transactions = () => {
  const { publicKey } = useWallet()
  const [transactions, setTransactions] = useState<Transaction[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (publicKey) {
      loadTransactions()
    }
  }, [publicKey])

  const loadTransactions = async () => {
    if (!publicKey) return
    
    setLoading(true)
    setError(null)
    
    try {
      const data = await vaultAPI.getTransactions(publicKey.toString(), 100, 0)
      if (data.success) {
        setTransactions(data.transactions)
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to load transactions')
    } finally {
      setLoading(false)
    }
  }

  const getTransactionIcon = (type: string) => {
    switch (type) {
      case 'deposit':
        return <ArrowDown className="w-5 h-5 text-green-400" />
      case 'withdrawal':
        return <ArrowUp className="w-5 h-5 text-red-400" />
      case 'lock':
        return <Lock className="w-5 h-5 text-yellow-400" />
      case 'unlock':
        return <Unlock className="w-5 h-5 text-blue-400" />
      case 'transfer':
        return <ArrowRightLeft className="w-5 h-5 text-purple-400" />
      default:
        return <ArrowDown className="w-5 h-5 text-gray-400" />
    }
  }

  const getTransactionColor = (type: string) => {
    switch (type) {
      case 'deposit':
        return 'bg-green-500/20 border-green-500/50'
      case 'withdrawal':
        return 'bg-red-500/20 border-red-500/50'
      case 'lock':
        return 'bg-yellow-500/20 border-yellow-500/50'
      case 'unlock':
        return 'bg-blue-500/20 border-blue-500/50'
      case 'transfer':
        return 'bg-purple-500/20 border-purple-500/50'
      default:
        return 'bg-gray-500/20 border-gray-500/50'
    }
  }

  if (!publicKey) {
    return (
      <div className="card p-8 text-center">
        <p className="text-white/70">Please connect your wallet to view transactions</p>
      </div>
    )
  }

  if (loading) {
    return (
      <div className="card p-8 text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-white mx-auto"></div>
        <p className="text-white/70 mt-4">Loading transactions...</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Transaction History</h1>
          <p className="text-white/70">View all your vault transactions</p>
        </div>
        <button onClick={loadTransactions} className="btn-secondary">
          Refresh
        </button>
      </div>

      {error && (
        <div className="card p-4 bg-red-500/20 border-red-500/50">
          <p className="text-red-200">{error}</p>
        </div>
      )}

      {transactions.length === 0 ? (
        <div className="card p-8 text-center">
          <p className="text-white/70">No transactions found</p>
        </div>
      ) : (
        <div className="card p-6">
          <div className="space-y-4">
            {transactions.map((tx) => (
              <div
                key={tx.id}
                className={`p-4 rounded-lg border ${getTransactionColor(tx.transaction_type)}`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-4">
                    {getTransactionIcon(tx.transaction_type)}
                    <div>
                      <p className="text-white font-semibold capitalize">
                        {tx.transaction_type}
                      </p>
                      <p className="text-white/50 text-sm">
                        {format(new Date(tx.created_at), 'MMM dd, yyyy HH:mm:ss')}
                      </p>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className={`text-lg font-bold ${
                      tx.transaction_type === 'deposit' || tx.transaction_type === 'unlock'
                        ? 'text-green-400'
                        : 'text-red-400'
                    }`}>
                      {tx.transaction_type === 'deposit' || tx.transaction_type === 'unlock' ? '+' : '-'}
                      {formatLamports(tx.amount)} USDT
                    </p>
                    {tx.signature && (
                      <a
                        href={`https://solscan.io/tx/${tx.signature}?cluster=devnet`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-blue-400 text-sm hover:text-blue-300 flex items-center space-x-1 mt-1"
                      >
                        <span>{tx.signature.slice(0, 8)}...{tx.signature.slice(-8)}</span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default Transactions

