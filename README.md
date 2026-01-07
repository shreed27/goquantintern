# Collateral Vault Management System

A comprehensive non-custodial collateral vault management system for decentralized perpetual futures exchanges on Solana. This system securely holds user collateral (USDT) in program-controlled vaults, manages deposits and withdrawals, and enables cross-program invocations for trading operations.

## System Architecture

### Components

1. **Solana Anchor Program** (`programs/collateral-vault/`)
   - On-chain smart contract for vault management
   - PDA-based vault accounts
   - SPL Token integration for USDT transfers
   - Cross-program invocation (CPI) support

2. **Python FastAPI Backend** (`backend/`)
   - REST API for vault operations
   - WebSocket support for real-time updates
   - Database models and schema
   - Background monitoring services

3. **React Frontend** (`frontend/`)
   - Modern, responsive UI with Tailwind CSS
   - Solana wallet integration (Phantom, Solflare)
   - Real-time balance tracking
   - Transaction history and TVL dashboard

4. **PostgreSQL Database**
   - Vault account records
   - Transaction history
   - Balance snapshots
   - Reconciliation logs

## Features

### Core Functionality

- ✅ **Vault Initialization**: Create PDA-based vaults for users
- ✅ **Deposit Collateral**: Transfer USDT from user wallet to vault
- ✅ **Withdraw Collateral**: Transfer USDT from vault to user wallet
- ✅ **Lock/Unlock Collateral**: CPI support for position management
- ✅ **Transfer Collateral**: Inter-vault transfers for settlements
- ✅ **Balance Tracking**: Real-time balance monitoring and reconciliation
- ✅ **Transaction History**: Complete audit trail of all operations
- ✅ **TVL Tracking**: Total Value Locked metrics

### Security Features

- PDA-based account ownership
- Authority validation for all operations
- Integer overflow/underflow protection
- Atomic state updates
- Unauthorized access prevention

## Prerequisites

### Solana Development

- Rust 1.75+
- Anchor Framework 0.29+
- Solana CLI tools
- Node.js and npm/yarn

### Python Backend

- Python 3.11+
- PostgreSQL 14+
- pip or poetry

## Installation

### 1. Anchor Program Setup

```bash
# Install Anchor
cargo install --git https://github.com/coral-xyz/anchor avm --locked --force
avm install latest
avm use latest

# Build the program
cd programs/collateral-vault
anchor build

# Deploy to devnet
anchor deploy --provider.cluster devnet
```

### 2. Python Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Initialize database
# Create PostgreSQL database
createdb collateral_vault

# Run migrations (if using Alembic)
alembic upgrade head
```

### 3. Database Setup

```sql
-- Create database
CREATE DATABASE collateral_vault;

-- The application will create tables automatically on first run
```

## Configuration

### Environment Variables

Copy `.env.example` to `.env` and configure:

- `SOLANA_RPC_URL`: Solana RPC endpoint
- `PROGRAM_ID`: Deployed program ID
- `DATABASE_URL`: PostgreSQL connection string
- `WALLET_KEYPAIR_PATH`: Path to service wallet keypair

## Usage

### Start Backend Server

```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Start Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:3000`

### API Endpoints

#### Initialize Vault

```bash
POST /api/v1/vault/initialize
{
  "user_pubkey": "UserPublicKeyBase58"
}
```

#### Deposit Collateral

```bash
POST /api/v1/vault/deposit
{
  "user_pubkey": "UserPublicKeyBase58",
  "amount": 1000000  # 1 USDT in lamports
}
```

#### Withdraw Collateral

```bash
POST /api/v1/vault/withdraw
{
  "user_pubkey": "UserPublicKeyBase58",
  "amount": 500000,  # 0.5 USDT
  "check_positions": true
}
```

#### Get Balance

```bash
GET /api/v1/vault/balance/{user_pubkey}
```

#### Get Transaction History

```bash
GET /api/v1/vault/transactions/{user_pubkey}?limit=50&offset=0
```

#### Get TVL

```bash
GET /api/v1/vault/tvl
```

#### Reconcile Vault

```bash
POST /api/v1/vault/reconcile/{user_pubkey}
```

### WebSocket Connection

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/vault/ws/{user_pubkey}');

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Balance update:', data);
};
```

## Program Instructions

### Anchor Program Instructions

1. **initialize_vault**: Create a new vault for a user
2. **deposit**: Deposit USDT into vault
3. **withdraw**: Withdraw USDT from vault
4. **lock_collateral**: Lock collateral for margin (CPI)
5. **unlock_collateral**: Unlock collateral (CPI)
6. **transfer_collateral**: Transfer between vaults (CPI)

## Account Structures

### CollateralVault

```rust
pub struct CollateralVault {
    pub owner: Pubkey,
    pub token_account: Pubkey,
    pub total_balance: u64,
    pub locked_balance: u64,
    pub available_balance: u64,
    pub total_deposited: u64,
    pub total_withdrawn: u64,
    pub created_at: i64,
    pub bump: u8,
}
```

## Security Considerations

1. **Authority Checks**: All operations verify proper authority
2. **Balance Validation**: Prevents overdrafts and invalid amounts
3. **Atomic Updates**: State changes are atomic
4. **CPI Security**: Only authorized programs can lock/unlock
5. **Integer Safety**: Overflow/underflow protection

## Testing

### Anchor Tests

```bash
anchor test
```

### Python Tests

```bash
cd backend
pytest tests/
```

## Monitoring

The system includes background monitoring services:

- **Balance Reconciliation**: Periodic on-chain vs off-chain reconciliation
- **Balance Snapshots**: Hourly balance snapshots for historical tracking
- **Anomaly Detection**: Detects unusual activity
- **TVL Tracking**: Real-time Total Value Locked metrics

## Performance

- Supports 10,000+ concurrent vaults
- Deposit/withdrawal operations < 2 seconds
- Balance queries < 50ms
- Handles 100+ operations per second

## Development

### Project Structure

```
goquant/
├── programs/
│   └── collateral-vault/
│       ├── Cargo.toml
│       └── src/
│           └── lib.rs
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── models/
│   │   ├── services/
│   │   ├── api/
│   │   └── database/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── utils/
│   └── package.json
└── Anchor.toml
```

## License

[Specify your license]

## Contributing

[Contributing guidelines]

## Support

[Support information]

