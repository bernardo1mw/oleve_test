import React from 'react'
import { Routes, Route } from 'react-router-dom'
import PromptForm from './components/PromptForm'
import ProgressView from './components/ProgressView'
import ResultsView from './components/ResultsView'

function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      <div className="container mx-auto px-4 py-8">
        <header className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">
            Oleve AI System
          </h1>
          <p className="text-lg text-gray-600">
            Sistema de validação de imagens do Pinterest com IA
          </p>
        </header>

        <Routes>
          <Route path="/" element={<PromptForm />} />
          <Route path="/progress/:promptId" element={<ProgressView />} />
          <Route path="/results/:promptId" element={<ResultsView />} />
        </Routes>
      </div>
    </div>
  )
}

export default App
