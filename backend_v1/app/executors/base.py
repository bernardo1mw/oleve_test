from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime
import structlog
from app.core.logging import get_logger

logger = get_logger(__name__)

class StageExecutor(ABC):
    """Interface base para executores de estágio"""
    
    def __init__(self, prompt_id: str, correlation_id: str):
        self.prompt_id = prompt_id
        self.correlation_id = correlation_id
        self.logger = logger.bind(
            correlation_id=correlation_id,
            prompt_id=prompt_id,
            stage=self.get_stage_name()
        )
        self.start_time = None
        self.end_time = None
    
    @abstractmethod
    def get_stage_name(self) -> str:
        """Retorna o nome do estágio"""
        pass
    
    @abstractmethod
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Executa o estágio e retorna o contexto atualizado"""
        pass
    
    async def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Executa o estágio com logging e tratamento de erros"""
        self.start_time = datetime.utcnow()
        
        try:
            self.logger.info(
                "Starting stage execution",
                stage=self.get_stage_name(),
                context_keys=list(context.keys())
            )
            
            # Execute the stage
            result = await self.execute(context)
            
            self.end_time = datetime.utcnow()
            duration = (self.end_time - self.start_time).total_seconds()
            
            self.logger.info(
                "Stage completed successfully",
                stage=self.get_stage_name(),
                duration=duration,
                result_keys=list(result.keys())
            )
            
            return result
            
        except Exception as e:
            self.end_time = datetime.utcnow()
            duration = (self.end_time - self.start_time).total_seconds()
            
            self.logger.error(
                "Stage failed",
                stage=self.get_stage_name(),
                error=str(e),
                duration=duration
            )
            
            # Re-raise the exception
            raise
    
    def add_log(self, message: str, level: str = "info", **kwargs):
        """Adiciona log estruturado"""
        log_data = {
            "stage": self.get_stage_name(),
            "timestamp": datetime.utcnow().isoformat(),
            **kwargs
        }
        
        if level == "info":
            self.logger.info(message, **log_data)
        elif level == "warning":
            self.logger.warning(message, **log_data)
        elif level == "error":
            self.logger.error(message, **log_data)
        elif level == "debug":
            self.logger.debug(message, **log_data)
    
    def get_execution_time(self) -> Optional[float]:
        """Retorna o tempo de execução em segundos"""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None
