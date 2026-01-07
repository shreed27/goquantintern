import { useState, useEffect } from 'react'
import { TrendingUp, Wallet, Users } from 'lucide-react'
import { vaultAPI, TVLData } from '../services/api'
import { formatLamports } from '../utils/format'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

const TVL = () => {
  const [tvl, setTVL] = useState<TVLData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [history, setHistory] = useState<any[]>([])

  useEffect(() => {
    loadTVL()
    const interval = setInterval(loadTVL, 30000) // Update every 30 seconds
    return () => clearInterval(interval)
  }, [])

  const loadTVL = async () => {
    setLoading(true)
    setError(null)
    
    try {
      const data = await vaultAPI.getTVL()
      setTVL(data)
      
      // Add to history (in production, fetch from API)
      setHistory(prev => [
        ...prev.slice(-23), // Keep last 24 data points
        {
          time: new Date().toLocaleTimeString(),
          tvl: data.tvl_usdt,
        }
      ])
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to load TVL')
    } finally {
      setLoading(false)
    }
  }

  if (loading && !tvl) {
    return (
      <div className="card p-8 text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-white mx-auto"></div>
        <p className="text-white/70 mt-4">Loading TVL data...</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Total Value Locked</h1>
          <p className="text-white/70">System-wide collateral metrics</p>
        </div>
        <button onClick={loadTVL} className="btn-secondary">
          Refresh
        </button>
      </div>

      {error && (
        <div className="card p-4 bg-red-500/20 border-red-500/50">
          <p className="text-red-200">{error}</p>
        </div>
      )}

      {/* TVL Stats */}
      {tvl && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-white/70 text-sm font-medium">Total Value Locked</h3>
                <TrendingUp className="w-8 h-8 text-blue-400" />
              </div>
              <p className="text-4xl font-bold text-white mb-1">
                {tvl.tvl_usdt.toLocaleString(undefined, { maximumFractionDigits: 2 })}
              </p>
              <p className="text-white/50 text-sm">USDT</p>
            </div>

            <div className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-white/70 text-sm font-medium">Active Vaults</h3>
                <Users className="w-8 h-8 text-purple-400" />
              </div>
              <p className="text-4xl font-bold text-white mb-1">
                {tvl.vault_count}
              </p>
              <p className="text-white/50 text-sm">Vaults</p>
            </div>

            <div className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-white/70 text-sm font-medium">Average per Vault</h3>
                <Wallet className="w-8 h-8 text-green-400" />
              </div>
              <p className="text-4xl font-bold text-white mb-1">
                {tvl.vault_count > 0
                  ? (tvl.tvl_usdt / tvl.vault_count).toLocaleString(undefined, { maximumFractionDigits: 2 })
                  : 0}
              </p>
              <p className="text-white/50 text-sm">USDT</p>
            </div>
          </div>

          {/* TVL Chart */}
          {history.length > 0 && (
            <div className="card p-6">
              <h2 className="text-xl font-bold text-white mb-4">TVL Trend</h2>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={history}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#ffffff20" />
                  <XAxis dataKey="time" stroke="#ffffff70" />
                  <YAxis stroke="#ffffff70" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgba(0, 0, 0, 0.8)',
                      border: '1px solid rgba(255, 255, 255, 0.2)',
                      borderRadius: '8px',
                      color: '#fff',
                    }}
                  />
                  <Line
                    type="monotone"
                    dataKey="tvl"
                    stroke="#0ea5e9"
                    strokeWidth={2}
                    dot={{ fill: '#0ea5e9', r: 4 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </>
      )}
    </div>
  )
}

export default TVL

