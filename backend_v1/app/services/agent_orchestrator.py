import asyncio
import uuid
from typing import Dict, Any
from datetime import datetime
import structlog

from app.core.logging import get_logger
from app.executors.warmup_executor import WarmupExecutor
from app.executors.scraping_executor import ScrapingExecutor
from app.executors.validation_executor import ValidationExecutor
from app.models.session import SessionStage, SessionStatus
from app.models.prompt import PromptStatus
from app.services.prompt_service import PromptService
from app.services.pin_service import PinService
from app.services.websocket_manager import websocket_manager
from app.models.prompt import PromptUpdate

logger = get_logger(__name__)

class AgentOrchestrator:
    """Orquestrador principal para coordenação dos estágios com persistência"""
    
    def __init__(self):
        self.prompt_service = PromptService()
        self.pin_service = PinService()
        self.websocket_manager = websocket_manager
    
    async def start_orchestrated_pipeline(
        self, 
        prompt_id: str, 
        prompt_text: str, 
        warmup_mode: str = "full",
        task_id: str = None
    ) -> str:
        """Inicia o pipeline completo para um prompt com persistência e WebSocket"""
        correlation_id = str(uuid.uuid4())
        
        logger.info(
            "Starting orchestrated agent pipeline",
            prompt_id=prompt_id,
            correlation_id=correlation_id,
            prompt_text=prompt_text,
            warmup_mode=warmup_mode,
            task_id=task_id
        )
        
        try:
            # Initialize context
            context = {
                "prompt_id": prompt_id,
                "prompt_text": prompt_text,
                "warmup_mode": warmup_mode,
                "correlation_id": correlation_id,
                "task_id": task_id,
                "session_id": str(uuid.uuid4()),
                "results": {
                    "warmup": None,
                    "scraping": None,
                    "validation": None
                }
            }
            
            # Execute stages with persistence and WebSocket updates
            context = await self._execute_warmup_stage_with_persistence(context)
            context = await self._execute_scraping_stage_with_persistence(context)
            context = await self._execute_validation_stage_with_persistence(context)
            
            # Update final status
            await self.prompt_service.update_prompt_status(prompt_id, PromptStatus.COMPLETED)
            await self.prompt_service.update_prompt(prompt_id, PromptUpdate(
                progress={
                    "completed_at": datetime.utcnow().isoformat(),
                    "total_pins": len(context["results"]["validation"].get("validated_pins", [])),
                    "approved_pins": len([p for p in context["results"]["validation"].get("validated_pins", []) if p.get("status") == "approved"])
                }
            ))
            
            # Send completion event
            await self.websocket_manager.send_progress_update(
                prompt_id=prompt_id,
                stage="completed",
                message="Pipeline completed successfully",
                progress=100,
                data=context["results"]["validation"]
            )
            
            logger.info(
                "Orchestrated pipeline completed successfully",
                prompt_id=prompt_id,
                correlation_id=correlation_id,
                results_summary=self._get_results_summary(context)
            )
            
            return correlation_id
            
        except Exception as e:
            # Update error status
            await self.prompt_service.update_prompt_status(prompt_id, PromptStatus.ERROR)
            
            # Send error event
            await self.websocket_manager.send_progress_update(
                prompt_id=prompt_id,
                stage="error",
                message=f"Pipeline failed: {str(e)}",
                progress=0,
                data={"error": str(e)}
            )
            
            logger.error(
                "Orchestrated pipeline failed",
                prompt_id=prompt_id,
                correlation_id=correlation_id,
                error=str(e)
            )
            raise
    
    async def _execute_warmup_stage_with_persistence(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Executa o estágio de warm-up com persistência e WebSocket"""
        logger.info("Starting warmup stage with persistence", correlation_id=context["correlation_id"])
        
        try:
            # Update prompt status
            await self.prompt_service.update_prompt_status(context["prompt_id"], PromptStatus.WARMUP_IN_PROGRESS)
            
            # Send progress event
            await self.websocket_manager.send_progress_update(
                prompt_id=context["prompt_id"],
                stage="warmup",
                message="Starting warm-up stage",
                progress=10
            )
            
            # Create and execute warmup executor
            executor = WarmupExecutor(context["prompt_id"], context["correlation_id"])
            result = await executor.run(context)
            
            context["results"]["warmup"] = result
            context["current_stage"] = SessionStage.SCRAPING
            
            # Update prompt status and progress
            await self.prompt_service.update_prompt_status(context["prompt_id"], PromptStatus.WARMUP_COMPLETED)
            await self.prompt_service.update_prompt(context["prompt_id"], PromptUpdate(
                progress={
                    "warmup_completed_at": datetime.utcnow().isoformat(),
                    "warmup_duration": result.get("execution_time", 0)
                }
            ))
            
            # Send completion event
            await self.websocket_manager.send_progress_update(
                prompt_id=context["prompt_id"],
                stage="warmup",
                message="Warm-up completed successfully",
                progress=25,
                data=result
            )
            
            logger.info("Warmup stage completed with persistence", correlation_id=context["correlation_id"])
            return context
            
        except Exception as e:
            logger.error("Warmup stage failed", correlation_id=context["correlation_id"], error=str(e))
            raise
    
    async def _execute_scraping_stage_with_persistence(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Executa o estágio de scraping com persistência e WebSocket"""
        logger.info("Starting scraping stage with persistence", correlation_id=context["correlation_id"])
        
        try:
            # Update prompt status
            await self.prompt_service.update_prompt_status(context["prompt_id"], PromptStatus.SCRAPING_IN_PROGRESS)
            
            # Send progress event
            await self.websocket_manager.send_progress_update(
                prompt_id=context["prompt_id"],
                stage="scraping",
                message="Starting scraping stage",
                progress=35
            )
            
            # Create and execute scraping executor
            executor = ScrapingExecutor(context["prompt_id"], context["correlation_id"])
            result = await executor.execute(context)
            
            context["results"]["scraping"] = result
            context["current_stage"] = SessionStage.VALIDATION
            
            # Update prompt status and progress
            await self.prompt_service.update_prompt_status(context["prompt_id"], PromptStatus.SCRAPING_COMPLETED)
            await self.prompt_service.update_prompt(context["prompt_id"], PromptUpdate(
                progress={
                    "scraping_completed_at": datetime.utcnow().isoformat(),
                    "scraping_duration": result.get("execution_time", 0),
                    "pins_found": len(result.get("pins", []))
                }
            ))
            
            # Send completion event
            await self.websocket_manager.send_progress_update(
                prompt_id=context["prompt_id"],
                stage="scraping",
                message=f"Scraping completed - found {len(result.get('pins', []))} pins",
                progress=60,
                data=result
            )
            
            logger.info("Scraping stage completed with persistence", correlation_id=context["correlation_id"])
            return context
            
        except Exception as e:
            logger.error("Scraping stage failed", correlation_id=context["correlation_id"], error=str(e))
            raise
    
    async def _execute_validation_stage_with_persistence(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Executa o estágio de validação com persistência e WebSocket"""
        logger.info("Starting validation stage with persistence", correlation_id=context["correlation_id"])
        
        try:
            # Update prompt status
            await self.prompt_service.update_prompt_status(context["prompt_id"], PromptStatus.VALIDATION_IN_PROGRESS)
            
            # Send progress event
            await self.websocket_manager.send_progress_update(
                prompt_id=context["prompt_id"],
                stage="validation",
                message="Starting validation stage",
                progress=65
            )
            
            # Create and execute validation executor
            executor = ValidationExecutor(context["prompt_id"], context["correlation_id"])
            result = await executor.execute(context)
            
            context["results"]["validation"] = result
            context["current_stage"] = SessionStage.COMPLETED
            
            # Save validated pins to database
            validated_pins = result.get("validated_pins", [])
            saved_pins = []
            
            for pin_data in validated_pins:
                try:
                    # Map executor result to PinCreate model
                    from app.models.pin import PinCreate
                    
                    pin_create = PinCreate(
                        prompt_id=context["prompt_id"],
                        image_url=pin_data.get("image_url", ""),
                        pin_url=pin_data.get("pin_url", ""),
                        title=pin_data.get("title", ""),
                        description=pin_data.get("description", ""),
                        match_score=pin_data.get("match_score", 0.0),
                        status=pin_data.get("status", "disqualified"),
                        ai_explanation=pin_data.get("ai_explanation", ""),
                        metadata={
                            **pin_data.get("metadata", {}),
                            "correlation_id": context["correlation_id"],
                            "task_id": context.get("task_id"),
                            "validated_at": datetime.utcnow().isoformat()
                        }
                    )
                    
                    saved_pin = await self.pin_service.create_pin(pin_create)
                    saved_pins.append(saved_pin)
                    
                    # Send individual pin validation progress
                    await self.websocket_manager.send_progress_update(
                        prompt_id=context["prompt_id"],
                        stage="validation",
                        message=f"Validated pin {len(saved_pins)}/{len(validated_pins)}",
                        progress=65 + (len(saved_pins) / len(validated_pins)) * 30,
                        data={"current_pin": saved_pin.model_dump()}
                    )
                    
                except Exception as pin_error:
                    logger.error(f"Failed to save pin: {str(pin_error)}", pin_data=pin_data)
                    continue
            
            # Update prompt status and progress
            await self.prompt_service.update_prompt_status(context["prompt_id"], PromptStatus.VALIDATION_COMPLETED)
            await self.prompt_service.update_prompt(context["prompt_id"], PromptUpdate(
                progress={
                    "validation_completed_at": datetime.utcnow().isoformat(),
                    "validation_duration": result.get("execution_time", 0),
                    "pins_validated": len(saved_pins),
                    "pins_saved": len(saved_pins)
                }
            ))
            
            # Send completion event
            await self.websocket_manager.send_progress_update(
                prompt_id=context["prompt_id"],
                stage="validation",
                message=f"Validation completed - {len(saved_pins)} pins saved",
                progress=95,
                data={"saved_pins": len(saved_pins), "total_validated": len(validated_pins)}
            )
            
            logger.info("Validation stage completed with persistence", correlation_id=context["correlation_id"])
            return context
            
        except Exception as e:
            logger.error("Validation stage failed", correlation_id=context["correlation_id"], error=str(e))
            raise
    
    def _get_results_summary(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Gera um resumo dos resultados para logging"""
        summary = {
            "stages_completed": 3,
            "current_stage": context.get("current_stage", "unknown")
        }
        
        # Add stage-specific summaries
        if context["results"]["warmup"]:
            summary["warmup"] = {
                "status": "completed",
                "duration": context["results"]["warmup"].get("execution_time", 0)
            }
        
        if context["results"]["scraping"]:
            summary["scraping"] = {
                "status": "completed",
                "pins_found": len(context["results"]["scraping"].get("pins", [])),
                "duration": context["results"]["scraping"].get("execution_time", 0)
            }
        
        if context["results"]["validation"]:
            summary["validation"] = {
                "status": "completed",
                "pins_validated": len(context["results"]["validation"].get("validated_pins", [])),
                "duration": context["results"]["validation"].get("execution_time", 0)
            }
        
        return summary
    
    async def get_pipeline_status(self, prompt_id: str) -> Dict[str, Any]:
        """Retorna o status atual do pipeline - versão FASE 2"""
        # Para FASE 2, retornamos um status mock
        # Na FASE 3, isso será implementado com persistência real
        return {
            "prompt_id": prompt_id,
            "status": "mock_status_for_phase_2",
            "message": "Pipeline status not persisted in FASE 2"
        }
