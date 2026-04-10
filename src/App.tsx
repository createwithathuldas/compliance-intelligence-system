import { useState } from 'react'
import './App.css'
import FileUpload from './components/FileUpload'
import Dashboard from './components/Dashboard'
import ChatInterface from './components/ChatInterface'
import { FileText, BarChart3, MessageSquare, Shield } from 'lucide-react'

type ViewState = 'upload' | 'dashboard' | 'chat'

function App() {
  const [currentView, setCurrentView] = useState<ViewState>('upload')
  const [documentId, setDocumentId] = useState<string | null>(null)
  const [documentName, setDocumentName] = useState<string>('')

  const handleUploadComplete = (id: string, name: string) => {
    setDocumentId(id)
    setDocumentName(name)
    setCurrentView('dashboard')
  }

  const handleNavigate = (view: ViewState) => {
    setCurrentView(view)
  }

  return (
    <div className="min-h-screen bg-theme-bg">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            {/* Logo */}
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-theme-primary rounded-lg flex items-center justify-center">
                <Shield className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-theme-text">
                  Compliance Intelligence
                </h1>
                <p className="text-xs text-theme-text-secondary">
                  AI-Powered Document Analysis
                </p>
              </div>
            </div>

            {/* Navigation */}
            {documentId && (
              <nav className="flex items-center gap-2">
                <button
                  onClick={() => handleNavigate('upload')}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg transition-colors ${
                    currentView === 'upload'
                      ? 'bg-theme-primary text-white'
                      : 'text-theme-text-secondary hover:bg-gray-100'
                  }`}
                >
                  <FileText className="w-4 h-4" />
                  <span className="hidden sm:inline">Upload</span>
                </button>
                <button
                  onClick={() => handleNavigate('dashboard')}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg transition-colors ${
                    currentView === 'dashboard'
                      ? 'bg-theme-primary text-white'
                      : 'text-theme-text-secondary hover:bg-gray-100'
                  }`}
                >
                  <BarChart3 className="w-4 h-4" />
                  <span className="hidden sm:inline">Overview</span>
                </button>
                <button
                  onClick={() => handleNavigate('chat')}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg transition-colors ${
                    currentView === 'chat'
                      ? 'bg-theme-primary text-white'
                      : 'text-theme-text-secondary hover:bg-gray-100'
                  }`}
                >
                  <MessageSquare className="w-4 h-4" />
                  <span className="hidden sm:inline">Chat</span>
                </button>
              </nav>
            )}
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {currentView === 'upload' && (
          <FileUpload onUploadComplete={handleUploadComplete} />
        )}
        {currentView === 'dashboard' && documentId && (
          <Dashboard 
            documentId={documentId} 
            documentName={documentName}
            onNavigateToChat={() => handleNavigate('chat')}
          />
        )}
        {currentView === 'chat' && documentId && (
          <ChatInterface 
            documentId={documentId}
            documentName={documentName}
          />
        )}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 mt-auto">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <p className="text-center text-sm text-theme-text-secondary">
            Compliance Intelligence System - Local AI Document Analysis
          </p>
        </div>
      </footer>
    </div>
  )
}

export default App
