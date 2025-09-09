import React, { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { toast } from 'react-hot-toast'
import { 
  CheckCircle, 
  XCircle, 
  Clock, 
  Loader2, 
  ExternalLink,
  RefreshCw
} from 'lucide-react'

import { promptApi, sessionApi } from '@/services/api'
import { websocketService } from '@/services/websocket'
import { Prompt, Session, ProgressStage, WebSocketMessage } from '@/types'
import { Card, CardHeader, CardBody } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'

const ProgressView: React.FC = () => {
  const { promptId } = useParams<{ promptId: string }>()
  const navigate = useNavigate()
  const [progressStages, setProgressStages] = useState<ProgressStage[]>([
    {
      stage: 'warmup',
      status: 'pending',
      progress: 0,
      message: 'Aguardando início...',
      logs: []
    },
    {
      stage: 'scraping',
      status: 'pending',
      progress: 0,
      message: 'Aguardando...',
      logs: []
    },
    {
      stage: 'validation',
      status: 'pending',
      progress: 0,
      message: 'Aguardando...',
      logs: []
    }
  ])

  // Fetch prompt data
  const { data: prompt, isLoading: promptLoading } = useQuery({
    queryKey: ['prompt', promptId],
    queryFn: () => promptApi.get(promptId!),
    enabled: !!promptId,
    refetchInterval: (data: any) => data?.status === 'pending' ? 5000 : false,
  })

  // Fetch sessions data
  const { data: sessions, isLoading: sessionsLoading } = useQuery({
    queryKey: ['sessions', promptId],
    queryFn: () => sessionApi.getByPrompt(promptId!),
    enabled: !!promptId,
    refetchInterval: 3000,
  })

  // WebSocket connection
  useEffect(() => {
    if (!promptId) return

    const connectWebSocket = async () => {
      try {
        // Wait a bit for the prompt to be created and task to start
        await new Promise(resolve => setTimeout(resolve, 2000))
        
        await websocketService.connect(promptId)
        
        websocketService.onMessage((message: WebSocketMessage) => {
          handleWebSocketMessage(message)
        })

        websocketService.onError((error: string) => {
          toast.error(`Erro WebSocket: ${error}`)
        })

      } catch (error) {
        console.error('Failed to connect WebSocket:', error)
        toast.error('Falha na conexão em tempo real')
      }
    }

    connectWebSocket()

    return () => {
      websocketService.disconnect()
    }
  }, [promptId])

  // Update progress based on sessions
  useEffect(() => {
    if (!sessions) return

    console.log('Sessions data:', sessions)
    console.log('Sessions type:', typeof sessions)
    console.log('Is array:', Array.isArray(sessions))

    const newStages = [...progressStages]
    
    // Handle both array and object with sessions property
    const sessionsArray =  sessions || []
    
    console.log('Sessions array:', sessionsArray)
    console.log('Sessions array length:', sessionsArray.length)

    sessionsArray.forEach((session: Session) => {
      const stageIndex = newStages.findIndex(s => s.stage === session.stage)
      if (stageIndex !== -1) {
        // Ensure logs is always an array
        const logs = Array.isArray(session.log) ? session.log : []
        
        newStages[stageIndex] = {
          ...newStages[stageIndex],
          status: session.status as 'pending' | 'completed' | 'failed',
          logs: logs,
          message: getStageMessage(session.stage, session.status, logs),
          progress: session.status === 'completed' ? 100 : session.status === 'failed' ? 0 : 50
        }
      }
    })

    setProgressStages(newStages)
  }, [sessions])

  const handleWebSocketMessage = (message: WebSocketMessage) => {
    if (message.type === 'progress_update' && message.stage && message.message) {
      setProgressStages(prev => prev.map(stage => {
        if (stage.stage === message.stage) {
          return {
            ...stage,
            message: message.message!,
            status: (message.status as 'pending' | 'completed' | 'failed') || stage.status,
            progress: message.status === 'completed' ? 100 : 
                     message.status === 'failed' ? 0 : 
                     Math.min(stage.progress + 10, 90)
          }
        }
        return stage
      }))
    }
  }

  const getStageMessage = (stage: string, status: string, logs: string[]): string => {
    if (status === 'completed') {
      switch (stage) {
        case 'warmup': return 'Warm-up concluído com sucesso'
        case 'scraping': return 'Scraping concluído'
        case 'validation': return 'Validação concluída'
        default: return 'Concluído'
      }
    }
    
    if (status === 'failed') {
      return 'Falha na execução'
    }

    if (logs.length > 0) {
      return logs[logs.length - 1].replace(/^\[\d{2}:\d{2}:\d{2}\] /, '')
    }

    switch (stage) {
      case 'warmup': return 'Executando warm-up do Pinterest...'
      case 'scraping': return 'Coletando imagens do Pinterest...'
      case 'validation': return 'Validando imagens com IA...'
      default: return 'Executando...'
    }
  }

  const getStageIcon = (stage: ProgressStage) => {
    switch (stage.status) {
      case 'completed':
        return <CheckCircle className="h-5 w-5 text-success-600" />
      case 'failed':
        return <XCircle className="h-5 w-5 text-error-600" />
      case 'pending':
        return <Clock className="h-5 w-5 text-gray-400" />
      default:
        return <Loader2 className="h-5 w-5 text-primary-600 animate-spin" />
    }
  }

  const getStageColor = (stage: ProgressStage) => {
    switch (stage.status) {
      case 'completed': return 'success'
      case 'failed': return 'error'
      case 'pending': return 'info'
      default: return 'warning'
    }
  }

  const handleViewResults = () => {
    navigate(`/results/${promptId}`)
  }

  const handleRetry = () => {
    // Implement retry logic
    toast('Funcionalidade de retry em desenvolvimento', { icon: 'ℹ️' })
  }

  if (promptLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="h-8 w-8 animate-spin text-primary-600" />
      </div>
    )
  }

  if (!prompt) {
    return (
      <div className="max-w-2xl mx-auto p-6">
        <Card>
          <CardBody>
            <div className="text-center">
              <XCircle className="h-12 w-12 text-error-600 mx-auto mb-4" />
              <h2 className="text-xl font-semibold text-gray-900 mb-2">
                Prompt não encontrado
              </h2>
              <p className="text-gray-600 mb-4">
                O prompt que você está procurando não existe ou foi removido.
              </p>
              <Button onClick={() => navigate('/')}>
                Voltar ao Início
              </Button>
            </div>
          </CardBody>
        </Card>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto p-6">
      {/* Header */}
      <Card className="mb-6">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">
                Progresso do Pipeline
              </h1>
              <p className="text-gray-600 mt-1">
                {prompt.text}
              </p>
            </div>
            <div className="flex items-center space-x-2">
              <Badge variant={prompt.status === 'completed' ? 'success' : prompt.status === 'error' ? 'error' : 'warning'}>
                {prompt.status === 'completed' ? 'Concluído' : 
                 prompt.status === 'error' ? 'Erro' : 'Em andamento'}
              </Badge>
              {prompt.status === 'completed' && (
                <Button onClick={handleViewResults} size="sm">
                  <ExternalLink className="h-4 w-4 mr-2" />
                  Ver Resultados
                </Button>
              )}
            </div>
          </div>
        </CardHeader>
      </Card>

      {/* Progress Stages */}
      <div className="space-y-4">
        {progressStages.map((stage, index) => (
          <Card key={stage.stage}>
            <CardBody>
              <div className="flex items-start space-x-4">
                <div className="flex-shrink-0">
                  {getStageIcon(stage)}
                </div>
                
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="text-lg font-medium text-gray-900 capitalize">
                      {stage.stage === 'warmup' ? 'Warm-up do Pinterest' :
                       stage.stage === 'scraping' ? 'Coleta de Imagens' :
                       'Validação por IA'}
                    </h3>
                    <Badge variant={getStageColor(stage)}>
                      {stage.status === 'completed' ? 'Concluído' :
                       stage.status === 'failed' ? 'Falhou' :
                       stage.status === 'pending' ? 'Aguardando' : 'Executando'}
                    </Badge>
                  </div>
                  
                  <p className="text-gray-600 mb-3">
                    {stage.message}
                  </p>
                  
                  {/* Progress Bar */}
                  <div className="w-full bg-gray-200 rounded-full h-2 mb-3">
                    <div 
                      className={`h-2 rounded-full transition-all duration-500 ${
                        stage.status === 'completed' ? 'bg-success-600' :
                        stage.status === 'failed' ? 'bg-error-600' :
                        'bg-primary-600'
                      }`}
                      style={{ width: `${stage.progress}%` }}
                    />
                  </div>
                  
                  {/* Logs */}
                  {stage.logs.length > 0 && (
                    <div className="mt-4">
                      <details className="group">
                        <summary className="cursor-pointer text-sm font-medium text-gray-700 hover:text-gray-900">
                          Ver logs ({stage.logs.length})
                        </summary>
                        <div className="mt-2 p-3 bg-gray-50 rounded-md max-h-32 overflow-y-auto">
                          {stage.logs.map((log: string, logIndex: number) => (
                            <div key={logIndex} className="text-xs text-gray-600 font-mono">
                              {log}
                            </div>
                          ))}
                        </div>
                      </details>
                    </div>
                  )}
                </div>
              </div>
            </CardBody>
          </Card>
        ))}
      </div>

      {/* Actions */}
      {prompt.status === 'error' && (
        <Card className="mt-6">
          <CardBody>
            <div className="text-center">
              <XCircle className="h-12 w-12 text-error-600 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                Pipeline falhou
              </h3>
              <p className="text-gray-600 mb-4">
                Ocorreu um erro durante a execução do pipeline. Você pode tentar novamente.
              </p>
              <div className="flex justify-center space-x-3">
                <Button onClick={handleRetry} variant="primary">
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Tentar Novamente
                </Button>
                <Button onClick={() => navigate('/')} variant="secondary">
                  Novo Prompt
                </Button>
              </div>
            </div>
          </CardBody>
        </Card>
      )}
    </div>
  )
}

export default ProgressView
