import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { toast } from 'react-hot-toast'
import { 
  ArrowLeft, 
  Filter, 
  Download, 
  ExternalLink,
  CheckCircle,
  XCircle,
  Star,
  Calendar,
  BarChart3,
  Grid,
  List,
  Search,
  SlidersHorizontal
} from 'lucide-react'

import { promptApi, pinApi } from '@/services/api'
import { Prompt, Pin, PinStats, FilterOptions } from '@/types'
import { Card, CardHeader, CardBody } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import Input from '@/components/ui/Input'

const ResultsView: React.FC = () => {
  const { promptId } = useParams<{ promptId: string }>()
  const navigate = useNavigate()
  
  // State
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid')
  const [showFilters, setShowFilters] = useState(false)
  const [filters, setFilters] = useState<FilterOptions>({
    status: undefined,
    min_score: undefined,
    max_score: undefined,
    sort_by: 'match_score',
    sort_order: 'desc'
  })
  const [searchTerm, setSearchTerm] = useState('')
  const [currentPage, setCurrentPage] = useState(1)
  const [pageSize] = useState(20)

  // Fetch prompt data
  const { data: prompt, isLoading: promptLoading } = useQuery({
    queryKey: ['prompt', promptId],
    queryFn: () => promptApi.get(promptId!),
    enabled: !!promptId,
  })

  // Fetch pin statistics
  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['pin-stats', promptId],
    queryFn: () => pinApi.getStats(promptId!),
    enabled: !!promptId,
  })

  // Fetch pins with filters
  const { data: pins, isLoading: pinsLoading, refetch: refetchPins } = useQuery({
    queryKey: ['pins', promptId, filters, currentPage, pageSize],
    queryFn: () => pinApi.getByPrompt(promptId!, filters, {
      page: currentPage,
      limit: pageSize,
      total: 0 // Will be updated by the API response
    }),
    enabled: !!promptId,
  })

  // Filter pins by search term
  const filteredPins = pins?.filter((pin: Pin) => 
    pin.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
    pin.description.toLowerCase().includes(searchTerm.toLowerCase())
  ) || []

  // Handle filter changes
  const handleFilterChange = (key: keyof FilterOptions, value: any) => {
    setFilters(prev => ({ ...prev, [key]: value }))
    setCurrentPage(1) // Reset to first page when filters change
  }

  // Clear all filters
  const clearFilters = () => {
    setFilters({
      status: undefined,
      min_score: undefined,
      max_score: undefined,
      sort_by: 'match_score',
      sort_order: 'desc'
    })
    setSearchTerm('')
    setCurrentPage(1)
  }

  // Export results
  const handleExport = () => {
    if (!pins) return
    
    const csvContent = [
      ['Title', 'Description', 'Match Score', 'Status', 'AI Explanation', 'Pin URL'].join(','),
      ...pins.map((pin: Pin) => [
        `"${pin.title}"`,
        `"${pin.description}"`,
        pin.match_score,
        pin.status,
        `"${pin.ai_explanation}"`,
        pin.pin_url
      ].join(','))
    ].join('\n')

    const blob = new Blob([csvContent], { type: 'text/csv' })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `pins-${promptId}-${new Date().toISOString().split('T')[0]}.csv`
    a.click()
    window.URL.revokeObjectURL(url)
    
    toast.success('Resultados exportados com sucesso!')
  }

  if (promptLoading || statsLoading) {
    return (
      <div className="flex items-center justify-center min-h-96">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Carregando resultados...</p>
        </div>
      </div>
    )
  }

  if (!prompt || !stats) {
    return (
      <div className="text-center py-12">
        <XCircle className="h-16 w-16 text-red-500 mx-auto mb-4" />
        <h2 className="text-2xl font-bold text-gray-900 mb-2">Erro ao carregar resultados</h2>
        <p className="text-gray-600 mb-4">Não foi possível carregar os dados do prompt.</p>
        <Button onClick={() => navigate('/')}>
          <ArrowLeft className="h-4 w-4 mr-2" />
          Voltar ao Início
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <Button 
            variant="secondary" 
            onClick={() => navigate('/')}
            className="flex items-center"
          >
            <ArrowLeft className="h-4 w-4 mr-2" />
            Voltar
          </Button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Resultados</h1>
            <p className="text-gray-600">Prompt: "{prompt.text}"</p>
          </div>
        </div>
        
        <div className="flex items-center space-x-2">
          <Button 
            variant="secondary" 
            onClick={() => setShowFilters(!showFilters)}
            className="flex items-center"
          >
            <SlidersHorizontal className="h-4 w-4 mr-2" />
            Filtros
          </Button>
          
          <Button 
            variant="secondary" 
            onClick={handleExport}
            className="flex items-center"
          >
            <Download className="h-4 w-4 mr-2" />
            Exportar
          </Button>
        </div>
      </div>

      {/* Statistics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardBody className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Total de Pins</p>
                <p className="text-2xl font-bold text-gray-900">{stats.total_pins}</p>
              </div>
              <BarChart3 className="h-8 w-8 text-blue-600" />
            </div>
          </CardBody>
        </Card>

        <Card>
          <CardBody className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Aprovados</p>
                <p className="text-2xl font-bold text-green-600">{stats.approved_pins}</p>
              </div>
              <CheckCircle className="h-8 w-8 text-green-600" />
            </div>
          </CardBody>
        </Card>

        <Card>
          <CardBody className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Desqualificados</p>
                <p className="text-2xl font-bold text-red-600">{stats.disqualified_pins}</p>
              </div>
              <XCircle className="h-8 w-8 text-red-600" />
            </div>
          </CardBody>
        </Card>

        <Card>
          <CardBody className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Score Médio</p>
                <p className="text-2xl font-bold text-purple-600">
                  {(stats.average_score * 100).toFixed(1)}%
                </p>
              </div>
              <Star className="h-8 w-8 text-purple-600" />
            </div>
          </CardBody>
        </Card>
      </div>

      {/* Filters */}
      {showFilters && (
        <Card>
          <CardHeader>
            <h3 className="text-lg font-semibold">Filtros</h3>
          </CardHeader>
          <CardBody>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              {/* Search */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Buscar
                </label>
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <Input
                    placeholder="Título ou descrição..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="pl-10"
                  />
                </div>
              </div>

              {/* Status Filter */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Status
                </label>
                <select
                  value={filters.status || ''}
                  onChange={(e) => handleFilterChange('status', e.target.value || undefined)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">Todos</option>
                  <option value="approved">Aprovados</option>
                  <option value="disqualified">Desqualificados</option>
                </select>
              </div>

              {/* Min Score */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Score Mínimo
                </label>
                <Input
                  type="number"
                  min="0"
                  max="1"
                  step="0.1"
                  placeholder="0.0"
                  value={filters.min_score || ''}
                  onChange={(e) => handleFilterChange('min_score', e.target.value ? parseFloat(e.target.value) : undefined)}
                />
              </div>

              {/* Max Score */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Score Máximo
                </label>
                <Input
                  type="number"
                  min="0"
                  max="1"
                  step="0.1"
                  placeholder="1.0"
                  value={filters.max_score || ''}
                  onChange={(e) => handleFilterChange('max_score', e.target.value ? parseFloat(e.target.value) : undefined)}
                />
              </div>
            </div>

            <div className="flex items-center justify-between mt-4">
              <div className="flex items-center space-x-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Ordenar por
                  </label>
                  <select
                    value={filters.sort_by}
                    onChange={(e) => handleFilterChange('sort_by', e.target.value)}
                    className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="match_score">Score de Match</option>
                    <option value="created_at">Data de Criação</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Ordem
                  </label>
                  <select
                    value={filters.sort_order}
                    onChange={(e) => handleFilterChange('sort_order', e.target.value)}
                    className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="desc">Decrescente</option>
                    <option value="asc">Crescente</option>
                  </select>
                </div>
              </div>

              <Button variant="secondary" onClick={clearFilters}>
                Limpar Filtros
              </Button>
            </div>
          </CardBody>
        </Card>
      )}

      {/* View Mode Toggle */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <span className="text-sm text-gray-600">
            {filteredPins.length} de {stats.total_pins} pins
          </span>
        </div>
        
        <div className="flex items-center space-x-2">
          <Button
            variant={viewMode === 'grid' ? 'primary' : 'secondary'}
            size="sm"
            onClick={() => setViewMode('grid')}
          >
            <Grid className="h-4 w-4" />
          </Button>
          <Button
            variant={viewMode === 'list' ? 'primary' : 'secondary'}
            size="sm"
            onClick={() => setViewMode('list')}
          >
            <List className="h-4 w-4" />
          </Button>
        </div>
      </div>

      {/* Pins Grid/List */}
      {pinsLoading ? (
        <div className="flex items-center justify-center py-12">
          <div className="text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
            <p className="text-gray-600">Carregando pins...</p>
          </div>
        </div>
      ) : filteredPins.length === 0 ? (
        <Card>
          <CardBody className="text-center py-12">
            <BarChart3 className="h-16 w-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Nenhum pin encontrado</h3>
            <p className="text-gray-600">Tente ajustar os filtros para ver mais resultados.</p>
          </CardBody>
        </Card>
      ) : (
        <div className={viewMode === 'grid' 
          ? 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6'
          : 'space-y-4'
        }>
          {filteredPins.map((pin: Pin) => (
            <PinCard key={pin.id} pin={pin} viewMode={viewMode} />
          ))}
        </div>
      )}
    </div>
  )
}

// Pin Card Component
interface PinCardProps {
  pin: Pin
  viewMode: 'grid' | 'list'
}

const PinCard: React.FC<PinCardProps> = ({ pin, viewMode }) => {
  const [imageLoaded, setImageLoaded] = useState(false)
  const [imageError, setImageError] = useState(false)

  const handleImageError = () => {
    setImageError(true)
  }

  const handleImageLoad = () => {
    setImageLoaded(true)
  }

  if (viewMode === 'list') {
    return (
      <Card className="hover:shadow-md transition-shadow">
        <CardBody className="p-4">
          <div className="flex space-x-4">
            {/* Image */}
            <div className="flex-shrink-0">
              <div className="w-24 h-24 bg-gray-200 rounded-lg overflow-hidden">
                {!imageError ? (
                  <img
                    src={pin.image_url}
                    alt={pin.title}
                    className={`w-full h-full object-cover ${imageLoaded ? 'opacity-100' : 'opacity-0'} transition-opacity`}
                    onLoad={handleImageLoad}
                    onError={handleImageError}
                  />
                ) : (
                  <div className="w-full h-full flex items-center justify-center bg-gray-100">
                    <XCircle className="h-8 w-8 text-gray-400" />
                  </div>
                )}
              </div>
            </div>

            {/* Content */}
            <div className="flex-1 min-w-0">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <h3 className="text-lg font-semibold text-gray-900 truncate">
                    {pin.title}
                  </h3>
                  <p className="text-sm text-gray-600 mt-1 line-clamp-2">
                    {pin.description}
                  </p>
                </div>
                
                <div className="flex items-center space-x-2 ml-4">
                  <Badge 
                    variant={pin.status === 'approved' ? 'success' : 'error'}
                  >
                    {pin.status === 'approved' ? 'Aprovado' : 'Desqualificado'}
                  </Badge>
                  
                  <div className="text-right">
                    <div className="text-sm font-medium text-gray-900">
                      {(pin.match_score * 100).toFixed(1)}%
                    </div>
                    <div className="text-xs text-gray-500">Match Score</div>
                  </div>
                </div>
              </div>

              <div className="mt-3">
                <p className="text-sm text-gray-700">
                  <strong>Explicação da IA:</strong> {pin.ai_explanation}
                </p>
              </div>

              <div className="mt-3 flex items-center justify-between">
                <div className="flex items-center space-x-4 text-xs text-gray-500">
                  <span>ID: {pin.id}</span>
                </div>
                
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => window.open(pin.pin_url, '_blank')}
                >
                  <ExternalLink className="h-3 w-3 mr-1" />
                  Ver Pin
                </Button>
              </div>
            </div>
          </div>
        </CardBody>
      </Card>
    )
  }

  // Grid view
  return (
    <Card className="hover:shadow-md transition-shadow">
      <div className="aspect-square bg-gray-200 rounded-t-lg overflow-hidden">
        {!imageError ? (
          <img
            src={pin.image_url}
            alt={pin.title}
            className={`w-full h-full object-cover ${imageLoaded ? 'opacity-100' : 'opacity-0'} transition-opacity`}
            onLoad={handleImageLoad}
            onError={handleImageError}
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center bg-gray-100">
            <XCircle className="h-12 w-12 text-gray-400" />
          </div>
        )}
      </div>
      
      <CardBody className="p-4">
        <div className="flex items-start justify-between mb-2">
          <h3 className="text-sm font-semibold text-gray-900 line-clamp-2 flex-1">
            {pin.title}
          </h3>
          
          <Badge 
            variant={pin.status === 'approved' ? 'success' : 'error'}
            className="ml-2 flex-shrink-0"
          >
            {pin.status === 'approved' ? 'Aprovado' : 'Desqualificado'}
          </Badge>
        </div>

        <p className="text-xs text-gray-600 mb-3 line-clamp-3">
          {pin.description}
        </p>

        <div className="flex items-center justify-between mb-3">
          <div className="text-sm font-medium text-gray-900">
            Score: {(pin.match_score * 100).toFixed(1)}%
          </div>
          
          <Button
            variant="secondary"
            size="sm"
            onClick={() => window.open(pin.pin_url, '_blank')}
          >
            <ExternalLink className="h-3 w-3" />
          </Button>
        </div>

        <div className="text-xs text-gray-500">
          <p className="line-clamp-2">
            <strong>IA:</strong> {pin.ai_explanation}
          </p>
        </div>
      </CardBody>
    </Card>
  )
}

export default ResultsView
