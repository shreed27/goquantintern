import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import { WalletProvider } from './contexts/WalletContext'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Vault from './pages/Vault'
import Transactions from './pages/Transactions'
import TVL from './pages/TVL'

function App() {
  return (
    <WalletProvider>
      <Router>
        <Layout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/vault" element={<Vault />} />
            <Route path="/transactions" element={<Transactions />} />
            <Route path="/tvl" element={<TVL />} />
          </Routes>
        </Layout>
      </Router>
    </WalletProvider>
  )
}

export default App

