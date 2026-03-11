import { Routes, Route } from 'react-router-dom'
import { Layout } from '@/components/Layout'
import { DashboardPage } from '@/pages/DashboardPage'
import { TestPage } from '@/pages/TestPage'
import { ComparePage } from '@/pages/ComparePage'
import { DataPage } from '@/pages/DataPage'
import { BatchPage } from '@/pages/BatchPage'
import { LearnPage } from '@/pages/LearnPage'
import { StrategyArticlePage } from '@/pages/StrategyArticlePage'

function App() {
  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={<DashboardPage />} />
        <Route path="test" element={<TestPage />} />
        <Route path="compare" element={<ComparePage />} />
        <Route path="batch" element={<BatchPage />} />
        <Route path="data" element={<DataPage />} />
        <Route path="learn" element={<LearnPage />} />
        <Route path="learn/:strategyId" element={<StrategyArticlePage />} />
      </Route>
    </Routes>
  )
}

export default App
