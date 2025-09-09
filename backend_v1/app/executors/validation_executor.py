import asyncio
import aiohttp
import io
from typing import Dict, Any, List, Optional
from PIL import Image
import torch
import clip
from transformers import BlipProcessor, BlipForConditionalGeneration
import google.generativeai as genai
from app.executors.base import StageExecutor
from app.core.config import settings
from app.core.ai_models import initialize_ai_models, get_global_models
import structlog

logger = structlog.get_logger(__name__)

class ValidationExecutor(StageExecutor):
    """Executor para validação de imagens com IA em camadas"""
    
    def __init__(self, prompt_id: str, correlation_id: str):
        super().__init__(prompt_id, correlation_id)
        # Models are now global, no need to store them in instance
        
    def get_stage_name(self) -> str:
        return "validation"
    
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        prompt_text = context.get("prompt_text", "")
        scraped_pins = context.get("scraped_pins", [])
        
        if not scraped_pins:
            self.add_log("No pins to validate", level="warning")
            return context
        
        self.add_log(f"Starting validation of {len(scraped_pins)} pins", level="info")
        
        # Initialize AI models
        await self._initialize_models()
        
        # Validate each pin
        validated_pins = []
        for i, pin in enumerate(scraped_pins):
            try:
                self.add_log(f"Validating pin {i+1}/{len(scraped_pins)}", level="info")
                
                validation_result = await self._validate_pin(pin, prompt_text)
                validated_pins.append(validation_result)
                
                # Rate limiting between validations
                await asyncio.sleep(1)
                
            except Exception as e:
                self.add_log(f"Error validating pin {i+1}: {str(e)}", level="error")
                # Add pin with error status
                validated_pins.append({
                    **pin,
                    "match_score": 0.0,
                    "status": "disqualified",
                    "ai_explanation": f"Error during validation: {str(e)}"
                })
        
        # Store results in context
        context["validated_pins"] = validated_pins
        context["validation_complete"] = True
        
        self.add_log(f"Validation completed for {len(validated_pins)} pins", level="info")
        
        return context
    
    async def _initialize_models(self):
        """Inicializa os modelos de IA globalmente (apenas uma vez)"""
        self.add_log("Initializing AI models", level="info")
        
        # Use the global AI models manager
        success = await initialize_ai_models()
        
        if success:
            self.add_log("AI models initialized successfully", level="info")
        else:
            self.add_log("Failed to initialize AI models", level="error")
            raise Exception("Failed to initialize AI models")
    
    async def _validate_pin(self, pin: Dict[str, Any], prompt_text: str) -> Dict[str, Any]:
        """Valida um pin individual usando sistema em camadas"""
        
        # Tier 1: CLIP for initial scoring
        clip_score = await self._validate_with_clip(pin["image_url"], prompt_text)
        
        # Get global models
        models = get_global_models()
        
        # Tier 1: BLIP for caption (optional)
        blip_caption = ""
        if settings.ENABLE_BLIP_CAPTION and models["blip_model"]:
            blip_caption = await self._generate_blip_caption(pin["image_url"])
        
        # Determine if we need Tier 2 (Gemini)
        needs_gemini = self._needs_gemini_validation(clip_score, blip_caption, prompt_text)
        
        if needs_gemini and models["gemini_model"]:
            # Tier 2: Gemini for detailed analysis
            gemini_result = await self._validate_with_gemini(pin["image_url"], prompt_text, blip_caption)
            final_score = gemini_result["score"]
            explanation = gemini_result["explanation"]
        else:
            # Use CLIP score with basic explanation
            final_score = clip_score
            explanation = f"CLIP similarity score: {clip_score:.3f}"
            if blip_caption:
                explanation += f". Image caption: {blip_caption}"
        
        # Determine status
        status = "approved" if final_score >= 0.5 else "disqualified"
        
        return {
            **pin,
            "match_score": final_score,
            "status": status,
            "ai_explanation": explanation,
            "metadata": {
                **pin.get("metadata", {}),
                "clip_score": clip_score,
                "blip_caption": blip_caption,
                "used_gemini": needs_gemini and models["gemini_model"] is not None,
                "validated_at": asyncio.get_event_loop().time()
            }
        }
    
    async def _validate_with_clip(self, image_url: str, prompt_text: str) -> float:
        """Valida imagem usando CLIP (Tier 1)"""
        try:
            # Download and preprocess image
            image = await self._download_image(image_url)
            if not image:
                return 0.0
            
            # Get global models
            models = get_global_models()
            
            # Preprocess for CLIP
            image_input = models["clip_preprocess"](image).unsqueeze(0)
            text_input = clip.tokenize([prompt_text])
            
            # Get embeddings
            with torch.no_grad():
                image_features = models["clip_model"].encode_image(image_input)
                text_features = models["clip_model"].encode_text(text_input)
                
                # Normalize features
                image_features = image_features / image_features.norm(dim=-1, keepdim=True)
                text_features = text_features / text_features.norm(dim=-1, keepdim=True)
                
                # Calculate similarity
                similarity = (image_features @ text_features.T).item()
                
                # Convert to 0-1 range
                score = (similarity + 1) / 2
                
                return max(0.0, min(1.0, score))
                
        except Exception as e:
            self.add_log(f"CLIP validation error: {str(e)}", level="warning")
            return 0.0
    
    async def _generate_blip_caption(self, image_url: str) -> str:
        """Gera caption da imagem usando BLIP (Tier 1)"""
        try:
            # Download image
            image = await self._download_image(image_url)
            if not image:
                return ""
            
            # Get global models
            models = get_global_models()
            
            # Generate caption
            inputs = models["blip_processor"](image, return_tensors="pt")
            out = models["blip_model"].generate(**inputs, max_length=50)
            caption = models["blip_processor"].decode(out[0], skip_special_tokens=True)
            
            return caption
            
        except Exception as e:
            self.add_log(f"BLIP caption error: {str(e)}", level="warning")
            return ""
    
    def _needs_gemini_validation(self, clip_score: float, blip_caption: str, prompt_text: str) -> bool:
        """Determina se precisa usar Gemini para validação detalhada"""
        # Use Gemini for ambiguous cases
        if 0.45 <= clip_score <= 0.65:
            return True
        
        # Use Gemini if CLIP score is low but BLIP caption suggests relevance
        if clip_score < 0.5 and blip_caption:
            prompt_words = set(prompt_text.lower().split())
            caption_words = set(blip_caption.lower().split())
            word_overlap = len(prompt_words.intersection(caption_words))
            
            if word_overlap >= 2:  # At least 2 words overlap
                return True
        
        return False
    
    async def _validate_with_gemini(self, image_url: str, prompt_text: str, blip_caption: str) -> Dict[str, Any]:
        """Valida imagem usando Gemini (Tier 2)"""
        try:
            # Download image
            image = await self._download_image(image_url)
            if not image:
                return {"score": 0.0, "explanation": "Failed to download image"}
            
            # Prepare prompt for Gemini
            prompt = f"""
            Analyze this image and determine how well it matches the visual prompt: "{prompt_text}"
            
            Image caption (if available): {blip_caption}
            
            Please provide:
            1. A match score between 0.0 and 1.0 (where 1.0 is perfect match)
            2. A brief explanation of your reasoning
            
            Focus on visual elements, style, mood, and overall aesthetic alignment.
            """
            
            # Convert PIL image to bytes for Gemini
            img_byte_arr = io.BytesIO()
            image.save(img_byte_arr, format='JPEG')
            img_byte_arr = img_byte_arr.getvalue()
            
            # Get global models
            models = get_global_models()
            
            # Call Gemini
            response = await models["gemini_model"].generate_content([prompt, img_byte_arr])
            
            # Parse response
            response_text = response.text
            
            # Extract score (look for number between 0 and 1)
            import re
            score_match = re.search(r'(\d+\.?\d*)', response_text)
            score = float(score_match.group(1)) if score_match else 0.5
            
            # Ensure score is in valid range
            score = max(0.0, min(1.0, score))
            
            return {
                "score": score,
                "explanation": response_text
            }
            
        except Exception as e:
            self.add_log(f"Gemini validation error: {str(e)}", level="warning")
            return {"score": 0.0, "explanation": f"Gemini validation failed: {str(e)}"}
    
    async def _download_image(self, image_url: str) -> Optional[Image.Image]:
        """Download e carrega imagem"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(image_url, timeout=30) as response:
                    if response.status == 200:
                        image_data = await response.read()
                        image = Image.open(io.BytesIO(image_data))
                        return image
                    else:
                        self.add_log(f"Failed to download image: {response.status}", level="warning")
                        return None
        except Exception as e:
            self.add_log(f"Error downloading image: {str(e)}", level="warning")
            return None
