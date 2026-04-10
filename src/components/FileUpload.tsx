import { useState, useCallback } from 'react'
import { Upload, FileText, CheckCircle, AlertCircle, Loader2 } from 'lucide-react'

interface FileUploadProps {
  onUploadComplete: (documentId: string, documentName: string) => void
}

interface UploadStatus {
  status: 'idle' | 'uploading' | 'processing' | 'completed' | 'error'
  progress: number
  message: string
  documentId?: string
}

const API_BASE_URL = 'http://localhost:8000/api'

export default function FileUpload({ onUploadComplete }: FileUploadProps) {
  const [isDragging, setIsDragging] = useState(false)
  const [uploadStatus, setUploadStatus] = useState<UploadStatus>({
    status: 'idle',
    progress: 0,
    message: ''
  })

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }, [])

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
  }, [])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
    
    const files = e.dataTransfer.files
    if (files.length > 0) {
      handleFile(files[0])
    }
  }, [])

  const handleFileInput = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files
    if (files && files.length > 0) {
      handleFile(files[0])
    }
  }, [])

  const handleFile = async (file: File) => {
    // Validate file type
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setUploadStatus({
        status: 'error',
        progress: 0,
        message: 'Only PDF files are allowed'
      })
      return
    }

    // Validate file size (max 50MB)
    if (file.size > 50 * 1024 * 1024) {
      setUploadStatus({
        status: 'error',
        progress: 0,
        message: 'File size must be less than 50MB'
      })
      return
    }

    setUploadStatus({
      status: 'uploading',
      progress: 0,
      message: 'Uploading file...'
    })

    try {
      const formData = new FormData()
      formData.append('file', file)

      // Upload file
      const response = await fetch(`${API_BASE_URL}/documents/upload`, {
        method: 'POST',
        body: formData
      })

      if (!response.ok) {
        throw new Error('Upload failed')
      }

      const data = await response.json()
      const documentId = data.document_id

      setUploadStatus({
        status: 'processing',
        progress: 10,
        message: 'Starting document processing...',
        documentId
      })

      // Poll for processing status
      pollProcessingStatus(documentId, file.name)

    } catch (error) {
      setUploadStatus({
        status: 'error',
        progress: 0,
        message: error instanceof Error ? error.message : 'Upload failed'
      })
    }
  }

  const pollProcessingStatus = async (documentId: string, fileName: string) => {
    const pollInterval = setInterval(async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/documents/${documentId}/status`)
        
        if (!response.ok) {
          clearInterval(pollInterval)
          setUploadStatus({
            status: 'error',
            progress: 0,
            message: 'Failed to get processing status'
          })
          return
        }

        const status = await response.json()

        setUploadStatus({
          status: status.status === 'completed' ? 'completed' : 'processing',
          progress: status.progress_percent,
          message: status.message,
          documentId
        })

        if (status.status === 'completed') {
          clearInterval(pollInterval)
          setTimeout(() => {
            onUploadComplete(documentId, fileName)
          }, 1000)
        } else if (status.status === 'failed') {
          clearInterval(pollInterval)
          setUploadStatus({
            status: 'error',
            progress: 0,
            message: status.message || 'Processing failed'
          })
        }

      } catch (error) {
        clearInterval(pollInterval)
        setUploadStatus({
          status: 'error',
          progress: 0,
          message: 'Failed to check processing status'
        })
      }
    }, 2000) // Poll every 2 seconds
  }

  const getStatusIcon = () => {
    switch (uploadStatus.status) {
      case 'uploading':
      case 'processing':
        return <Loader2 className="w-12 h-12 text-theme-primary animate-spin" />
      case 'completed':
        return <CheckCircle className="w-12 h-12 text-green-500" />
      case 'error':
        return <AlertCircle className="w-12 h-12 text-theme-accent" />
      default:
        return <Upload className="w-12 h-12 text-theme-primary" />
    }
  }

  return (
    <div className="max-w-2xl mx-auto">
      {/* Header */}
      <div className="text-center mb-8">
        <h2 className="text-3xl font-bold text-theme-text mb-3">
          Upload Compliance Document
        </h2>
        <p className="text-theme-text-secondary">
          Upload a PDF document to analyze its contents, extract key insights, and chat with it.
        </p>
      </div>

      {/* Upload Zone */}
      {uploadStatus.status === 'idle' || uploadStatus.status === 'error' ? (
        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={`relative border-2 border-dashed rounded-2xl p-12 text-center transition-all ${
            isDragging
              ? 'border-theme-primary bg-theme-primary/5'
              : 'border-gray-300 hover:border-theme-primary hover:bg-gray-50'
          }`}
        >
          <input
            type="file"
            accept=".pdf"
            onChange={handleFileInput}
            className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
          />
          
          <div className="flex flex-col items-center">
            <div className="w-20 h-20 bg-theme-secondary/30 rounded-full flex items-center justify-center mb-4">
              <FileText className="w-10 h-10 text-theme-primary" />
            </div>
            
            <h3 className="text-lg font-semibold text-theme-text mb-2">
              Drag & drop your PDF here
            </h3>
            <p className="text-theme-text-secondary mb-4">
              or click to browse files
            </p>
            
            <div className="flex items-center gap-2 text-sm text-theme-text-secondary">
              <span className="px-3 py-1 bg-theme-secondary/30 rounded-full">
                PDF only
              </span>
              <span className="px-3 py-1 bg-theme-secondary/30 rounded-full">
                Max 50MB
              </span>
            </div>
          </div>
        </div>
      ) : (
        /* Processing Status */
        <div className="bg-white rounded-2xl shadow-lg p-8">
          <div className="flex flex-col items-center">
            {getStatusIcon()}
            
            <h3 className="text-lg font-semibold text-theme-text mt-4 mb-2">
              {uploadStatus.status === 'completed' 
                ? 'Processing Complete!' 
                : uploadStatus.status === 'uploading'
                ? 'Uploading...'
                : 'Processing Document...'}
            </h3>
            
            <p className="text-theme-text-secondary text-center mb-6">
              {uploadStatus.message}
            </p>
            
            {/* Progress Bar */}
            <div className="w-full max-w-md">
              <div className="flex justify-between text-sm text-theme-text-secondary mb-2">
                <span>Progress</span>
                <span>{uploadStatus.progress}%</span>
              </div>
              <div className="w-full h-3 bg-gray-200 rounded-full overflow-hidden">
                <div
                  className="h-full bg-theme-primary transition-all duration-500 ease-out"
                  style={{ width: `${uploadStatus.progress}%` }}
                />
              </div>
            </div>
            
            {/* Processing Steps */}
            {uploadStatus.status === 'processing' && (
              <div className="mt-6 grid grid-cols-2 gap-4 text-sm">
                <div className={`flex items-center gap-2 ${uploadStatus.progress >= 10 ? 'text-green-600' : 'text-gray-400'}`}>
                  <CheckCircle className="w-4 h-4" />
                  <span>Extracting text</span>
                </div>
                <div className={`flex items-center gap-2 ${uploadStatus.progress >= 30 ? 'text-green-600' : 'text-gray-400'}`}>
                  <CheckCircle className="w-4 h-4" />
                  <span>Chunking document</span>
                </div>
                <div className={`flex items-center gap-2 ${uploadStatus.progress >= 50 ? 'text-green-600' : 'text-gray-400'}`}>
                  <CheckCircle className="w-4 h-4" />
                  <span>Generating embeddings</span>
                </div>
                <div className={`flex items-center gap-2 ${uploadStatus.progress >= 80 ? 'text-green-600' : 'text-gray-400'}`}>
                  <CheckCircle className="w-4 h-4" />
                  <span>Storing in database</span>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Error Message */}
      {uploadStatus.status === 'error' && (
        <div className="mt-4 p-4 bg-theme-accent/10 border border-theme-accent/20 rounded-lg flex items-center gap-3">
          <AlertCircle className="w-5 h-5 text-theme-accent flex-shrink-0" />
          <p className="text-theme-accent">{uploadStatus.message}</p>
        </div>
      )}

      {/* Features */}
      <div className="mt-12 grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="w-10 h-10 bg-theme-primary/10 rounded-lg flex items-center justify-center mb-4">
            <FileText className="w-5 h-5 text-theme-primary" />
          </div>
          <h4 className="font-semibold text-theme-text mb-2">Smart Extraction</h4>
          <p className="text-sm text-theme-text-secondary">
            Automatically extracts text, tables, and document structure from PDFs.
          </p>
        </div>
        
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="w-10 h-10 bg-theme-secondary/50 rounded-lg flex items-center justify-center mb-4">
            <svg className="w-5 h-5 text-theme-text" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
          </div>
          <h4 className="font-semibold text-theme-text mb-2">Visual Insights</h4>
          <p className="text-sm text-theme-text-secondary">
            Get charts and analytics showing key topics, sections, and risk levels.
          </p>
        </div>
        
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="w-10 h-10 bg-theme-primary/10 rounded-lg flex items-center justify-center mb-4">
            <svg className="w-5 h-5 text-theme-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
            </svg>
          </div>
          <h4 className="font-semibold text-theme-text mb-2">Interactive Chat</h4>
          <p className="text-sm text-theme-text-secondary">
            Ask questions about the document and get accurate, sourced answers.
          </p>
        </div>
      </div>
    </div>
  )
}
