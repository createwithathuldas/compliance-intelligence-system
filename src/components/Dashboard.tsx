import { useState, useEffect } from 'react'
import { 
  FileText, 
  MessageSquare, 
  AlertTriangle,
  ArrowRight,
  Loader2,
  AlertCircle
} from 'lucide-react'

interface DashboardProps {
  documentId: string
  documentName: string
  onNavigateToChat: () => void
}

interface DocumentStats {
  total_pages: number
  total_words: number
  total_chunks: number
  total_sections: number
  processing_time_seconds: number
}

interface TopicInfo {
  topic: string
  mentions: number
  risk_level: string
  relevant_sections: string[]
}

interface SectionInfo {
  name: string
  page_start: number
  page_end: number
  word_count: number
}

interface ChartData {
  topic_distribution: {
    labels: string[]
    datasets: Array<{
      label: string
      data: number[]
      backgroundColor: string[]
    }>
  }
  section_word_count: {
    labels: string[]
    datasets: Array<{
      label: string
      data: number[]
      backgroundColor: string
    }>
  }
  risk_distribution: {
    labels: string[]
    datasets: Array<{
      label: string
      data: number[]
      backgroundColor: string[]
    }>
  }
}

interface DocumentOverview {
  document_id: string
  filename: string
  stats: DocumentStats
  topics: TopicInfo[]
  sections: SectionInfo[]
  chart_data: ChartData
}

const API_BASE_URL = 'http://localhost:8000/api'

// Simple Bar Chart Component
function SimpleBarChart({ data, labels, color }: { data: number[], labels: string[], color: string }) {
  const maxValue = Math.max(...data, 1)
  
  return (
    <div className="space-y-3">
      {data.map((value, index) => (
        <div key={index} className="flex items-center gap-3">
          <div className="w-24 text-xs text-theme-text-secondary truncate" title={labels[index]}>
            {labels[index]}
          </div>
          <div className="flex-1 h-6 bg-gray-100 rounded-full overflow-hidden">
            <div
              className="h-full rounded-full transition-all duration-500"
              style={{ 
                width: `${(value / maxValue) * 100}%`,
                backgroundColor: color
              }}
            />
          </div>
          <div className="w-10 text-xs font-medium text-theme-text text-right">
            {value}
          </div>
        </div>
      ))}
    </div>
  )
}

// Simple Pie Chart Component
function SimplePieChart({ data, labels, colors }: { data: number[], labels: string[], colors: string[] }) {
  const total = data.reduce((a, b) => a + b, 0)
  
  return (
    <div className="flex items-center gap-6">
      <div className="relative w-32 h-32">
        <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
          {data.map((value, index) => {
            const previousTotal = data.slice(0, index).reduce((a, b) => a + b, 0)
            const percentage = (value / total) * 100
            const previousPercentage = (previousTotal / total) * 100
            
            return (
              <circle
                key={index}
                cx="50"
                cy="50"
                r="40"
                fill="none"
                stroke={colors[index]}
                strokeWidth="20"
                strokeDasharray={`${percentage * 2.51} ${251 - percentage * 2.51}`}
                strokeDashoffset={-previousPercentage * 2.51}
                className="transition-all duration-500"
              />
            )
          })}
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-lg font-bold text-theme-text">{total}</span>
        </div>
      </div>
      
      <div className="space-y-2">
        {labels.map((label, index) => (
          <div key={index} className="flex items-center gap-2">
            <div 
              className="w-3 h-3 rounded-full" 
              style={{ backgroundColor: colors[index] }}
            />
            <span className="text-sm text-theme-text-secondary">
              {label}: {data[index]}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

export default function Dashboard({ documentId, documentName, onNavigateToChat }: DashboardProps) {
  const [overview, setOverview] = useState<DocumentOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchOverview()
  }, [documentId])

  const fetchOverview = async () => {
    try {
      setLoading(true)
      const response = await fetch(`${API_BASE_URL}/documents/${documentId}/overview`)
      
      if (!response.ok) {
        throw new Error('Failed to fetch document overview')
      }
      
      const data = await response.json()
      setOverview(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load overview')
    } finally {
      setLoading(false)
    }
  }

  const getRiskColor = (risk: string) => {
    switch (risk.toLowerCase()) {
      case 'high':
        return 'bg-theme-accent text-white'
      case 'medium':
        return 'bg-theme-secondary text-theme-text'
      default:
        return 'bg-theme-primary/20 text-theme-primary'
    }
  }

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <Loader2 className="w-12 h-12 text-theme-primary animate-spin mb-4" />
        <p className="text-theme-text-secondary">Loading document overview...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <AlertCircle className="w-12 h-12 text-theme-accent mb-4" />
        <p className="text-theme-accent mb-4">{error}</p>
        <button
          onClick={fetchOverview}
          className="px-4 py-2 bg-theme-primary text-white rounded-lg hover:bg-theme-primary/90"
        >
          Retry
        </button>
      </div>
    )
  }

  if (!overview) return null

  const { stats, topics, sections, chart_data } = overview

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-theme-text">Document Overview</h2>
          <p className="text-theme-text-secondary flex items-center gap-2 mt-1">
            <FileText className="w-4 h-4" />
            {documentName}
          </p>
        </div>
        <button
          onClick={onNavigateToChat}
          className="flex items-center gap-2 px-6 py-3 bg-theme-primary text-white rounded-lg hover:bg-theme-primary/90 transition-colors"
        >
          <MessageSquare className="w-5 h-5" />
          Start Chat
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-10 h-10 bg-theme-primary/10 rounded-lg flex items-center justify-center">
              <svg className="w-5 h-5 text-theme-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
            <span className="text-sm text-theme-text-secondary">Pages</span>
          </div>
          <p className="text-3xl font-bold text-theme-text">{stats.total_pages}</p>
        </div>

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-10 h-10 bg-theme-secondary/50 rounded-lg flex items-center justify-center">
              <svg className="w-5 h-5 text-theme-text" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 8h10M7 12h4m1 8l-4-4H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-3l-4 4z" />
              </svg>
            </div>
            <span className="text-sm text-theme-text-secondary">Words</span>
          </div>
          <p className="text-3xl font-bold text-theme-text">{stats.total_words.toLocaleString()}</p>
        </div>

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-10 h-10 bg-theme-primary/10 rounded-lg flex items-center justify-center">
              <svg className="w-5 h-5 text-theme-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 10h16M4 14h16M4 18h16" />
              </svg>
            </div>
            <span className="text-sm text-theme-text-secondary">Chunks</span>
          </div>
          <p className="text-3xl font-bold text-theme-text">{stats.total_chunks}</p>
        </div>

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-10 h-10 bg-theme-secondary/50 rounded-lg flex items-center justify-center">
              <svg className="w-5 h-5 text-theme-text" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
              </svg>
            </div>
            <span className="text-sm text-theme-text-secondary">Sections</span>
          </div>
          <p className="text-3xl font-bold text-theme-text">{stats.total_sections}</p>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Topic Distribution */}
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h3 className="text-lg font-semibold text-theme-text mb-4">
            Key Topics Distribution
          </h3>
          <SimpleBarChart 
            data={chart_data.topic_distribution.datasets[0].data}
            labels={chart_data.topic_distribution.labels}
            color="#7DAACB"
          />
        </div>

        {/* Risk Distribution */}
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h3 className="text-lg font-semibold text-theme-text mb-4">
            Risk Level Distribution
          </h3>
          <SimplePieChart 
            data={chart_data.risk_distribution.datasets[0].data}
            labels={chart_data.risk_distribution.labels}
            colors={chart_data.risk_distribution.datasets[0].backgroundColor}
          />
        </div>
      </div>

      {/* Topics Table */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="p-6 border-b border-gray-100">
          <h3 className="text-lg font-semibold text-theme-text flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-theme-accent" />
            Key Compliance Topics
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-theme-text-secondary uppercase tracking-wider">
                  Topic
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-theme-text-secondary uppercase tracking-wider">
                  Mentions
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-theme-text-secondary uppercase tracking-wider">
                  Risk Level
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-theme-text-secondary uppercase tracking-wider">
                  Relevant Sections
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {topics.map((topic, index) => (
                <tr key={index} className="hover:bg-gray-50">
                  <td className="px-6 py-4 text-sm font-medium text-theme-text">
                    {topic.topic}
                  </td>
                  <td className="px-6 py-4 text-sm text-theme-text-secondary">
                    {topic.mentions}
                  </td>
                  <td className="px-6 py-4">
                    <span className={`px-3 py-1 text-xs font-medium rounded-full ${getRiskColor(topic.risk_level)}`}>
                      {topic.risk_level}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-sm text-theme-text-secondary">
                    {topic.relevant_sections.slice(0, 3).join(', ')}
                    {topic.relevant_sections.length > 3 && ` +${topic.relevant_sections.length - 3} more`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Sections Table */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="p-6 border-b border-gray-100">
          <h3 className="text-lg font-semibold text-theme-text">
            Document Sections
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-theme-text-secondary uppercase tracking-wider">
                  Section Name
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-theme-text-secondary uppercase tracking-wider">
                  Page Range
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-theme-text-secondary uppercase tracking-wider">
                  Word Count
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {sections.map((section, index) => (
                <tr key={index} className="hover:bg-gray-50">
                  <td className="px-6 py-4 text-sm font-medium text-theme-text">
                    {section.name}
                  </td>
                  <td className="px-6 py-4 text-sm text-theme-text-secondary">
                    Pages {section.page_start} - {section.page_end}
                  </td>
                  <td className="px-6 py-4 text-sm text-theme-text-secondary">
                    {section.word_count.toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
