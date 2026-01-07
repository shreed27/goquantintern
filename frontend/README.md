# Collateral Vault Frontend

Beautiful, modern React frontend for the Collateral Vault Management System.

## Features

- 🎨 Modern, responsive UI with Tailwind CSS
- 🔐 Solana wallet integration (Phantom, Solflare)
- 💰 Deposit and withdraw collateral
- 📊 Real-time balance tracking
- 📈 TVL dashboard with charts
- 📜 Complete transaction history
- ⚡ WebSocket support for real-time updates

## Tech Stack

- **React 18** with TypeScript
- **Vite** for fast development
- **Tailwind CSS** for styling
- **Solana Wallet Adapter** for wallet integration
- **Recharts** for data visualization
- **React Router** for navigation
- **Axios** for API calls

## Getting Started

### Prerequisites

- Node.js 18+
- npm or yarn

### Installation

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

### Configuration

Copy `.env.example` to `.env` and configure:

```env
VITE_API_URL=http://localhost:8000/api/v1
```

## Usage

1. **Connect Wallet**: Click the wallet button in the header to connect your Solana wallet
2. **Initialize Vault**: If you don't have a vault, initialize one from the dashboard
3. **Deposit**: Navigate to Vault page and deposit USDT collateral
4. **Withdraw**: Withdraw collateral when needed
5. **View Transactions**: Check your transaction history
6. **Monitor TVL**: View system-wide Total Value Locked metrics

## Project Structure

```
frontend/
├── src/
│   ├── components/     # Reusable components
│   ├── contexts/        # React contexts
│   ├── pages/          # Page components
│   ├── services/       # API services
│   ├── utils/          # Utility functions
│   └── App.tsx         # Main app component
├── public/             # Static assets
└── package.json
```

## Development

The app runs on `http://localhost:3000` by default.

API requests are proxied to `http://localhost:8000` during development (configured in `vite.config.ts`).

## Building for Production

```bash
npm run build
```

The built files will be in the `dist/` directory, ready to be served by any static file server.

## License

[Your License]

