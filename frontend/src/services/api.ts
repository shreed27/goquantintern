import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export interface InitializeVaultRequest {
  user_pubkey: string
}

export interface DepositRequest {
  user_pubkey: string
  amount: number
}

export interface WithdrawRequest {
  user_pubkey: string
  amount: number
  check_positions?: boolean
}

export interface VaultBalance {
  success: boolean
  vault?: {
    id: number
    owner_pubkey: string
    vault_pubkey: string
    total_balance: number
    locked_balance: number
    available_balance: number
    total_deposited: number
    total_withdrawn: number
    status: string
  }
  on_chain_balance?: {
    success: boolean
    total_balance?: number
    locked_balance?: number
    available_balance?: number
  }
  error?: string
}

export interface Transaction {
  id: number
  vault_id: number
  owner_pubkey: string
  transaction_type: string
  amount: number
  signature: string | null
  created_at: string
}

export interface TVLData {
  success: boolean
  tvl: number
  tvl_usdt: number
  vault_count: number
}

export const vaultAPI = {
  initialize: async (data: InitializeVaultRequest) => {
    const response = await api.post('/vault/initialize', data)
    return response.data
  },

  deposit: async (data: DepositRequest) => {
    const response = await api.post('/vault/deposit', data)
    return response.data
  },

  withdraw: async (data: WithdrawRequest) => {
    const response = await api.post('/vault/withdraw', data)
    return response.data
  },

  getBalance: async (userPubkey: string): Promise<VaultBalance> => {
    const response = await api.get(`/vault/balance/${userPubkey}`)
    return response.data
  },

  getTransactions: async (userPubkey: string, limit = 50, offset = 0) => {
    const response = await api.get(`/vault/transactions/${userPubkey}`, {
      params: { limit, offset },
    })
    return response.data
  },

  reconcile: async (userPubkey: string) => {
    const response = await api.post(`/vault/reconcile/${userPubkey}`)
    return response.data
  },

  getTVL: async (): Promise<TVLData> => {
    const response = await api.get('/vault/tvl')
    return response.data
  },
}

export default api

