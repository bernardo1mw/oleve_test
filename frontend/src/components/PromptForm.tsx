import React, { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { toast } from 'react-hot-toast'
import { Sparkles, Loader2 } from 'lucide-react'

import { promptApi } from '@/services/api'
import { PromptCreate } from '@/types'
import Button from '@/components/ui/Button'
import { Card, CardHeader, CardBody } from '@/components/ui/Card'

const PromptForm: React.FC = () => {
  const navigate = useNavigate()
  const [formData, setFormData] = useState<PromptCreate>({
    text: '',
    warmup_mode: 'full',
  })

  const createPromptMutation = useMutation({
    mutationFn: promptApi.create,
    onSuccess: (data: any) => {
      toast.success('Prompt criado com sucesso! Iniciando pipeline...')
      navigate(`/progress/${data.data.id}`)
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.message || 'Erro ao criar prompt')
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!formData.text.trim()) {
      toast.error('Por favor, insira um prompt')
      return
    }

    createPromptMutation.mutate(formData)
  }

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target
    setFormData((prev: PromptCreate) => ({
      ...prev,
      [name]: value
    }))
  }

  const examplePrompts = [
    'boho minimalist bedroom',
    'cozy industrial home office',
    'modern Scandinavian living room',
    'vintage farmhouse kitchen',
    'luxury spa bathroom design',
  ]

  const handleExampleClick = (example: string) => {
    setFormData((prev: PromptCreate) => ({
      ...prev,
      text: example
    }))
  }

  return (
    <div className="max-w-2xl mx-auto p-6">
      <Card>
        <CardHeader>
          <div className="flex items-center space-x-2">
            <Sparkles className="h-6 w-6 text-primary-600" />
            <h1 className="text-2xl font-bold text-gray-900">
              Oleve AI System
            </h1>
          </div>
          <p className="text-gray-600 mt-2">
            Descreva o estilo visual que você está procurando e deixe nossa IA encontrar as melhores imagens do Pinterest.
          </p>
        </CardHeader>

        <CardBody>
          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Prompt Visual
              </label>
              <textarea
                name="text"
                value={formData.text}
                onChange={handleInputChange}
                placeholder="Ex: boho minimalist bedroom with neutral colors and natural textures"
                className="input min-h-[100px] resize-none"
                required
              />
              <p className="text-sm text-gray-500 mt-1">
                Seja específico sobre o estilo, cores, ambiente e elementos que você deseja.
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Modo de Warm-up
              </label>
              <select
                name="warmup_mode"
                value={formData.warmup_mode}
                onChange={handleInputChange}
                className="input"
              >
                <option value="full">Completo - Melhor qualidade (recomendado)</option>
                <option value="light">Leve - Mais rápido, qualidade moderada</option>
                <option value="off">Desabilitado - Sem warm-up</option>
              </select>
              <p className="text-sm text-gray-500 mt-1">
                O warm-up melhora a qualidade dos resultados, mas aumenta o tempo de processamento.
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Exemplos de Prompts
              </label>
              <div className="flex flex-wrap gap-2">
                {examplePrompts.map((example, index) => (
                  <button
                    key={index}
                    type="button"
                    onClick={() => handleExampleClick(example)}
                    className="px-3 py-1 text-sm bg-gray-100 text-gray-700 rounded-full hover:bg-gray-200 transition-colors"
                  >
                    {example}
                  </button>
                ))}
              </div>
            </div>

            <Button
              type="submit"
              loading={createPromptMutation.isPending}
              disabled={!formData.text.trim()}
              className="w-full"
              size="lg"
            >
              {createPromptMutation.isPending ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Iniciando Pipeline...
                </>
              ) : (
                <>
                  <Sparkles className="mr-2 h-4 w-4" />
                  Iniciar Busca
                </>
              )}
            </Button>
          </form>
        </CardBody>
      </Card>

      {/* Info Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-8">
        <Card>
          <CardBody>
            <div className="text-center">
              <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center mx-auto mb-2">
                <Sparkles className="h-4 w-4 text-primary-600" />
              </div>
              <h3 className="font-medium text-gray-900">Warm-up Inteligente</h3>
              <p className="text-sm text-gray-600 mt-1">
                Sistema de aquecimento que melhora a relevância dos resultados
              </p>
            </div>
          </CardBody>
        </Card>

        <Card>
          <CardBody>
            <div className="text-center">
              <div className="w-8 h-8 bg-success-100 rounded-full flex items-center justify-center mx-auto mb-2">
                <Sparkles className="h-4 w-4 text-success-600" />
              </div>
              <h3 className="font-medium text-gray-900">Validação por IA</h3>
              <p className="text-sm text-gray-600 mt-1">
                Cada imagem é validada por modelos de IA para garantir qualidade
              </p>
            </div>
          </CardBody>
        </Card>

        <Card>
          <CardBody>
            <div className="text-center">
              <div className="w-8 h-8 bg-warning-100 rounded-full flex items-center justify-center mx-auto mb-2">
                <Sparkles className="h-4 w-4 text-warning-600" />
              </div>
              <h3 className="font-medium text-gray-900">Tempo Real</h3>
              <p className="text-sm text-gray-600 mt-1">
                Acompanhe o progresso em tempo real com atualizações instantâneas
              </p>
            </div>
          </CardBody>
        </Card>
      </div>
    </div>
  )
}

export default PromptForm
