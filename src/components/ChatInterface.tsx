import { useState, useRef, useEffect } from 'react'
import { Send, Bot, User, FileText, Loader2, AlertCircle } from 'lucide-react'

interface ChatInterfaceProps {
  documentId: string
  documentName: string
}

interface Message {
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  sources?: Array<{
    section: string
    pages: string
    score: number
  }>
}

const API_BASE_URL = 'http://localhost:8000/api'

export default function ChatInterface({ documentId, documentName }: ChatInterfaceProps) {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content: `Hello! I've analyzed "${documentName}". Ask me anything about this document - I can help you find specific information, summarize sections, or answer compliance-related questions.`,
      timestamp: new Date().toISOString()
    }
  ])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  // Load chat history on mount
  useEffect(() => {
    loadChatHistory()
  }, [documentId])

  const loadChatHistory = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/chat/history/${documentId}`)
      if (response.ok) {
        const history = await response.json()
        if (history.length > 0) {
          setMessages(history)
        }
      }
    } catch (err) {
      console.error('Failed to load chat history:', err)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!input.trim() || isLoading) return

    const userMessage: Message = {
      role: 'user',
      content: input.trim(),
      timestamp: new Date().toISOString()
    }

    setMessages(prev => [...prev, userMessage])
    setInput('')
    setIsLoading(true)
    setError(null)

    try {
      const response = await fetch(`${API_BASE_URL}/chat/ask`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          document_id: documentId,
          question: userMessage.content
        })
      })

      if (!response.ok) {
        throw new Error('Failed to get response')
      }

      const data = await response.json()

      const assistantMessage: Message = {
        role: 'assistant',
        content: data.answer,
        timestamp: new Date().toISOString(),
        sources: data.sources
      }

      setMessages(prev => [...prev, assistantMessage])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to get response')
      
      // Add error message
      const errorMessage: Message = {
        role: 'assistant',
        content: 'Sorry, I encountered an error while processing your question. Please try again.',
        timestamp: new Date().toISOString()
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  const formatTime = (timestamp: string) => {
    return new Date(timestamp).toLocaleTimeString([], { 
      hour: '2-digit', 
      minute: '2-digit' 
    })
  }

  const clearChat = async () => {
    try {
      await fetch(`${API_BASE_URL}/chat/history/${documentId}`, {
        method: 'DELETE'
      })
      
      setMessages([{
        role: 'assistant',
        content: `Chat cleared. Ask me anything about "${documentName}".`,
        timestamp: new Date().toISOString()
      }])
    } catch (err) {
      console.error('Failed to clear chat:', err)
    }
  }

  return (
    <div className="flex flex-col h-[calc(100vh-200px)] max-h-[800px]">
      {/* Chat Header */}
      <div className="bg-white rounded-t-xl border border-gray-200 border-b-0 p-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-theme-primary/10 rounded-lg flex items-center justify-center">
            <Bot className="w-5 h-5 text-theme-primary" />
          </div>
          <div>
            <h3 className="font-semibold text-theme-text">Document Assistant</h3>
            <p className="text-sm text-theme-text-secondary flex items-center gap-1">
              <FileText className="w-3 h-3" />
              {documentName}
            </p>
          </div>
        </div>
        <button
          onClick={clearChat}
          className="text-sm text-theme-text-secondary hover:text-theme-accent transition-colors"
        >
          Clear Chat
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 bg-white border-x border-gray-200 overflow-y-auto p-4 space-y-4">
        {messages.map((message, index) => (
          <div
            key={index}
            className={`flex gap-3 ${message.role === 'user' ? 'flex-row-reverse' : ''}`}
          >
            {/* Avatar */}
            <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
              message.role === 'user' 
                ? 'bg-theme-primary' 
                : 'bg-theme-secondary'
            }`}>
              {message.role === 'user' ? (
                <User className="w-4 h-4 text-white" />
              ) : (
                <Bot className="w-4 h-4 text-theme-text" />
              )}
            </div>

            {/* Message Content */}
            <div className={`max-w-[80%] ${message.role === 'user' ? 'items-end' : 'items-start'}`}>
              <div className={`rounded-2xl px-4 py-3 ${
                message.role === 'user'
                  ? 'bg-theme-primary text-white'
                  : 'bg-gray-100 text-theme-text'
              }`}>
                <p className="whitespace-pre-wrap">{message.content}</p>
              </div>

              {/* Sources (for assistant messages) */}
              {message.role === 'assistant' && message.sources && message.sources.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-2">
                  {message.sources.map((source, idx) => (
                    <span
                      key={idx}
                      className="inline-flex items-center gap-1 px-2 py-1 bg-theme-secondary/30 text-xs text-theme-text rounded-full"
                    >
                      <FileText className="w-3 h-3" />
                      {source.section} (p.{source.pages})
                    </span>
                  ))}
                </div>
              )}

              {/* Timestamp */}
              <span className="text-xs text-theme-text-secondary mt-1 block">
                {formatTime(message.timestamp)}
              </span>
            </div>
          </div>
        ))}

        {/* Loading Indicator */}
        {isLoading && (
          <div className="flex gap-3">
            <div className="w-8 h-8 rounded-full bg-theme-secondary flex items-center justify-center">
              <Bot className="w-4 h-4 text-theme-text" />
            </div>
            <div className="bg-gray-100 rounded-2xl px-4 py-3 flex items-center gap-2">
              <Loader2 className="w-4 h-4 text-theme-primary animate-spin" />
              <span className="text-sm text-theme-text-secondary">Thinking...</span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Error Message */}
      {error && (
        <div className="bg-theme-accent/10 border-x border-theme-accent/20 px-4 py-2 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-theme-accent" />
          <span className="text-sm text-theme-accent">{error}</span>
        </div>
      )}

      {/* Input Area */}
      <form 
        onSubmit={handleSubmit}
        className="bg-white border border-gray-200 rounded-b-xl p-4"
      >
        <div className="flex gap-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question about the document..."
            disabled={isLoading}
            className="flex-1 px-4 py-3 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-theme-primary focus:border-transparent disabled:bg-gray-50 disabled:text-gray-400"
          />
          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            className="px-6 py-3 bg-theme-primary text-white rounded-lg hover:bg-theme-primary/90 disabled:bg-gray-300 disabled:cursor-not-allowed flex items-center gap-2 transition-colors"
          >
            {isLoading ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              <>
                <Send className="w-5 h-5" />
                <span className="hidden sm:inline">Send</span>
              </>
            )}
          </button>
        </div>
        
        <p className="text-xs text-theme-text-secondary mt-2 text-center">
          Answers are based solely on the uploaded document content.
        </p>
      </form>
    </div>
  )
}
