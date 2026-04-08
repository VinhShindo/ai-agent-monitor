"""
OpenRouter AI Service using DeepSeek R1T2 Chimera model
Compatible with OpenAI SDK for easy integration
"""
import asyncio
import logging
from typing import Optional, List, Dict, Union

import httpx

from app.config import settings
from app.services.rag_service import rag_service

logger = logging.getLogger(__name__)

# Retry configuration - Optimized for faster responses
MAX_RETRIES = 4  # Enough attempts to rotate through multiple API keys
RETRY_DELAY_BASE = 0.5  # Reduced from 1.0 for faster retry
RETRY_DELAY_MAX = 5.0  # Reduced from 10.0
REQUEST_TIMEOUT = 45.0  # Reduced from 90.0 to fail faster


class OpenRouterAIService:
    """AI Service using OpenRouter API – config loaded from DB with .env fallback"""
    
    # Default fallback model lists (used when DB has no config yet)
    DEFAULT_FAST_FALLBACKS = [
        "qwen/qwen3-4b:free",
        "meta-llama/llama-4-scout:free",
        "google/gemma-3-27b-it:free",
        "mistralai/mistral-small-3.1-24b-instruct:free",
        "nvidia/llama-3.1-nemotron-nano-8b-v1:free",
        "qwen/qwen3-30b-a3b:free",
        "openrouter/auto",
    ]
    DEFAULT_DEEP_FALLBACKS = [
        "deepseek/deepseek-r1-0528:free",
        "google/gemma-3-27b-it:free",
        "qwen/qwen3-30b-a3b:free",
        "meta-llama/llama-3.3-70b-instruct:free",
        "openrouter/auto",
    ]
    
    # Gemini model defaults
    GEMINI_FAST_MODEL = "gemini-flash-lite-latest"
    GEMINI_DEEP_MODEL = "gemini-flash-lite-latest"
    GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"

    def __init__(self):
        # Sensible defaults
        self.api_keys: list[str] = []
        self._key_index = 0
        self.base_url = "https://openrouter.ai/api/v1"
        self.models = {
            "fast": "meta-llama/llama-3.3-70b-instruct:free",
            "deep": "deepseek/deepseek-r1-0528:free",
        }
        self.fallback_models = {
            "fast": list(self.DEFAULT_FAST_FALLBACKS),
            "deep": list(self.DEFAULT_DEEP_FALLBACKS),
        }
        self.default_model = "fast"
        self.referer = getattr(settings, 'APP_REFERER', 'http://localhost:3000')
        self.app_name = getattr(settings, 'APP_NAME', 'Student Advisor System')
        self.active_platform = "openrouter"  # Default

        # Gemini
        self.gemini_api_key: str = ""
        self.gemini_models = {
            "fast": self.GEMINI_FAST_MODEL,
            "deep": self.GEMINI_DEEP_MODEL,
        }
        
        # Try loading from DB, fallback to .env
        self._load_initial_config()
    
    # ── Config loading ──────────────────────────
    
    def _load_initial_config(self):
        """Load config from DB on startup. If no DB row, seed from .env values."""
        try:
            from app.database import SessionLocal
            from app.models.ai_config import AIConfig
            
            db = SessionLocal()
            try:
                config = db.query(AIConfig).filter(AIConfig.id == 1).first()
                
                if config:
                    # Load from DB
                    self._apply_db_config(config)
                    logger.info(f"AI config loaded from DB: {len(self.api_keys)} keys, fast={self.models['fast']}")
                else:
                    # No DB config yet — seed from .env and create DB row
                    self._load_from_env()
                    self._seed_db_config(db)
                    logger.info(f"AI config seeded from .env: {len(self.api_keys)} keys")
            finally:
                db.close()
        except Exception as e:
            logger.warning(f"Cannot load AI config from DB ({e}), using .env fallback")
            self._load_from_env()
    
    def _load_from_env(self):
        """Load API keys from .env (fallback)"""
        keys_str = getattr(settings, 'OPENROUTER_API_KEYS', '') or ''
        single_key = settings.OPENROUTER_API_KEY or ''
        
        if keys_str:
            self.api_keys = [k.strip() for k in keys_str.split(',') if k.strip()]
        elif single_key:
            self.api_keys = [single_key]
        else:
            self.api_keys = []
        
        if not self.api_keys:
            logger.warning("No OpenRouter API keys configured!")
        else:
            logger.info(f"OpenRouter: {len(self.api_keys)} key(s) loaded from .env")

        # Load Gemini key from .env
        gemini_key = getattr(settings, 'GEMINI_API_KEY', '') or ''
        if gemini_key:
            self.gemini_api_key = gemini_key
            logger.info("Gemini API key loaded from .env")
    
    def _apply_db_config(self, config):
        """Apply config from AIConfig DB model to this service"""
        db_keys = config.get_api_keys()
        if db_keys:
            self.api_keys = db_keys
        
        # Set active platform and update base_url
        if config.active_platform:
            self.active_platform = config.active_platform
            if self.active_platform == "groq":
                self.base_url = "https://api.groq.com/openai/v1"
            elif self.active_platform == "gemini":
                self.base_url = self.GEMINI_BASE_URL
                # When platform=gemini, load gemini key into api_keys for rotation support
                gemini_key = getattr(settings, 'GEMINI_API_KEY', '') or ''
                if gemini_key and gemini_key not in self.api_keys:
                    self.api_keys = [gemini_key]
                    self.gemini_api_key = gemini_key
                # Use gemini model names
                self.models = dict(self.gemini_models)
            else:
                self.base_url = "https://openrouter.ai/api/v1"

        # Always keep gemini_api_key populated if available (for cross-platform fallback)
        gemini_key = getattr(settings, 'GEMINI_API_KEY', '') or ''
        if gemini_key:
            self.gemini_api_key = gemini_key

        if config.fast_model:
            self.models["fast"] = config.fast_model
        if config.deep_model:
            self.models["deep"] = config.deep_model
        
        fast_fb = config.get_fast_fallbacks()
        if fast_fb:
            self.fallback_models["fast"] = fast_fb
        deep_fb = config.get_deep_fallbacks()
        if deep_fb:
            self.fallback_models["deep"] = deep_fb
    
    def _seed_db_config(self, db):
        """Create initial DB config row from current values"""
        try:
            from app.models.ai_config import AIConfig
            config = AIConfig(id=1)
            config.active_platform = "openrouter"
            config.set_api_keys(self.api_keys)
            config.fast_model = self.models["fast"]
            config.deep_model = self.models["deep"]
            config.set_fast_fallbacks(self.fallback_models["fast"])
            config.set_deep_fallbacks(self.fallback_models["deep"])
            config.updated_by = "system-seed"
            db.add(config)
            db.commit()
            logger.info("AI config seeded to DB successfully")
        except Exception as e:
            db.rollback()
            logger.warning(f"Could not seed AI config to DB: {e}")
    
    def load_from_db(self):
        """Hot-reload config from DB (called after admin updates)"""
        try:
            from app.database import SessionLocal
            from app.models.ai_config import AIConfig
            
            db = SessionLocal()
            try:
                config = db.query(AIConfig).filter(AIConfig.id == 1).first()
                if config:
                    self._apply_db_config(config)
                    self._key_index = 0  # Reset rotation
                    logger.info(f"AI config hot-reloaded: {len(self.api_keys)} keys")
            finally:
                db.close()
        except Exception as e:
            logger.error(f"Failed to reload AI config from DB: {e}")
    
    def apply_config(self, data: dict):
        """Apply config dict and persist to DB"""
        try:
            from app.database import SessionLocal
            from app.models.ai_config import AIConfig
            
            db = SessionLocal()
            try:
                config = db.query(AIConfig).filter(AIConfig.id == 1).first()
                if not config:
                    config = AIConfig(id=1)
                    db.add(config)
                
                if "api_keys" in data and data["api_keys"]:
                    config.set_api_keys(data["api_keys"])
                    self.api_keys = data["api_keys"]
                    self._key_index = 0
                
                if "fast_model" in data and data["fast_model"]:
                    config.fast_model = data["fast_model"]
                    self.models["fast"] = data["fast_model"]
                
                if "deep_model" in data and data["deep_model"]:
                    config.deep_model = data["deep_model"]
                    self.models["deep"] = data["deep_model"]
                
                if "fast_fallbacks" in data:
                    config.set_fast_fallbacks(data["fast_fallbacks"])
                    self.fallback_models["fast"] = data["fast_fallbacks"]
                
                if "deep_fallbacks" in data:
                    config.set_deep_fallbacks(data["deep_fallbacks"])
                    self.fallback_models["deep"] = data["deep_fallbacks"]
                
                if "gemini_api_key" in data and data["gemini_api_key"]:
                    self.gemini_api_key = data["gemini_api_key"]

                if "active_platform" in data:
                    config.active_platform = data["active_platform"]
                    self.active_platform = data["active_platform"]
                    if self.active_platform == "groq":
                        self.base_url = "https://api.groq.com/openai/v1"
                    elif self.active_platform == "gemini":
                        self.base_url = self.GEMINI_BASE_URL
                        if self.gemini_api_key:
                            self.api_keys = [self.gemini_api_key]
                            self.models = dict(self.gemini_models)
                    else:
                        self.base_url = "https://openrouter.ai/api/v1"
                
                config.updated_by = data.get("updated_by", "admin")
                
                db.commit()
                logger.info(f"AI config saved to DB by {config.updated_by}")
                return True
            finally:
                db.close()
        except Exception as e:
            logger.error(f"Failed to save AI config to DB: {e}")
            return False
    
    # ── Key rotation ──────────────────────────
    
    def _get_next_key(self) -> str:
        """Get next API key using round-robin rotation"""
        if not self.api_keys:
            raise Exception("No API keys configured")
        key = self.api_keys[self._key_index % len(self.api_keys)]
        self._key_index += 1
        return key

    def _get_headers(self, api_key: str) -> dict:
        """Build request headers with the given API key"""
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        # Only OpenRouter needs these extras
        if self.active_platform == "openrouter" or api_key.startswith("sk-or-"):
            headers["HTTP-Referer"] = self.referer
            headers["X-Title"] = self.app_name
        return headers

    # ── Gemini native request ──────────────────────────

    async def _make_gemini_request(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2500,
        model_preference: str = "fast",
        tools: Optional[List[Dict]] = None,
        tool_choice: Optional[str] = None
    ) -> Union[str, dict]:
        """
        Call Gemini via its OpenAI-compatible endpoint.
        Docs: https://ai.google.dev/gemini-api/docs/openai
        """
        if not self.gemini_api_key:
            raise Exception("Gemini API key not configured (GEMINI_API_KEY)")

        model = self.gemini_models.get(model_preference, self.GEMINI_FAST_MODEL)
        url = f"{self.GEMINI_BASE_URL}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.gemini_api_key}",
            "Content-Type": "application/json",
        }
        payload = {k: v for k, v in {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": min(max_tokens, 8192),
            "tools": tools,
            "tool_choice": tool_choice
        }.items() if v is not None}

        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.post(url, headers=headers, json=payload)

        if response.status_code == 200:
            result = response.json()
            choices = result.get("choices", [])
            if choices:
                message = choices[0].get("message", {})
                content = message.get("content", "")
                tool_calls = message.get("tool_calls", [])
                
                if tools is not None:
                    return message
                
                if content and str(content).strip():
                    return str(content).strip()
                if tool_calls:
                    return message
            raise Exception(f"Empty Gemini response: {result}")

        error_body = response.text[:300]
        raise Exception(f"Gemini API error {response.status_code}: {error_body}")
        blocks: List[str] = []
        for idx, doc in enumerate(documents, 1):
            metadata = doc.get("metadata") or {}
            title = metadata.get("title") or f"Tài liệu {metadata.get('document_id')}"
            snippet = (doc.get("text") or "").strip()
            snippet = " ".join(snippet.split())
            if max_chars_per_doc:
                snippet = snippet[:max_chars_per_doc]
            blocks.append(
                f"[DOC-{idx} | document_id={metadata.get('document_id')} | chunk={metadata.get('chunk_id')} | {title} | similarity={doc.get('similarity', 0):.2f}]\n{snippet}"
            )
        return "\n\n".join(blocks)
    
    @staticmethod
    def _strict_rag_rules() -> str:
        """Return strict RAG rules for consistent citation behavior"""
        """Return strict RAG rules for consistent citation behavior"""
        return (
            "Quy tắc nghiêm ngặt:\n"
            "1. Chỉ sử dụng nội dung xuất hiện trong mục 'Nguồn tài liệu đã trích xuất'.\n"
            "2. Mỗi ý quan trọng phải dẫn nguồn theo dạng [DOC-x].\n"
            "3. Nếu câu hỏi vượt ngoài phạm vi tài liệu, trả lời: 'Thông tin này không có trong tài liệu đã cung cấp, tôi sẽ trả lời dựa trên kiến thức chung.' rồi tiếp tục trả lời.\n"
            "4. Ưu tiên thông tin từ tài liệu, chỉ bổ sung kiến thức chung khi cần thiết và phải nói rõ.\n"
            "5. Trả lời ngắn gọn, đúng trọng tâm, giữ nguyên thuật ngữ gốc trong tài liệu nếu có."
        )
    
    async def _make_request_with_retry(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 4000,
        model_preference: str = "fast",
        stop_sequences: Optional[List[str]] = None,
        tools: Optional[List[Dict]] = None,
        tool_choice: Optional[str] = None
    ) -> dict:
        """Make request to OpenRouter API with retry + model fallback + key rotation.
        
        Optimized for fast failure:
        - 502/503 (platform outage): max 2 retries per model, skip all after 3 consecutive fails
        - 404 (model missing): skip immediately
        - 429 (rate limit): rotate key, retry
        - 401 (bad key): rotate key, retry
        """
        last_error = None
        
        # Build ordered list: primary model first, then fallbacks
        primary = self.models.get(model_preference, self.models["fast"])
        fallbacks = self.fallback_models.get(model_preference, [])
        models_to_try = [primary] + fallbacks
        
        # Adjust max_tokens based on model tier
        if model_preference == "deep":
            max_tokens = min(max_tokens, 4000)
        else:
            max_tokens = min(max_tokens, 2500)
        
        consecutive_server_errors = 0  # Track platform-wide outages
        MAX_CONSECUTIVE_502 = 3  # If 3 models all 502, platform is down
        
        for model in models_to_try:
            # If platform seems totally down, stop trying more models
            if consecutive_server_errors >= MAX_CONSECUTIVE_502:
                logger.error(f"Platform appears down ({consecutive_server_errors} consecutive 502s), stopping")
                break
            
            # Fewer retries on server errors (502/503 = platform issue, retrying won't help)
            max_retries_for_model = MAX_RETRIES
            model_had_server_error = False
            
            for attempt in range(max_retries_for_model):
                try:
                    # Rotate API key for each attempt
                    api_key = self._get_next_key()
                    headers = self._get_headers(api_key)
                    key_hint = f"key ...{api_key[-6:]}" if len(api_key) > 6 else "key ?"
                    
                    # Dynamic base_url based on key prefix (Hybrid support)
                    request_url = f"{self.base_url}/chat/completions"
                    if api_key.startswith("gsk_"):
                        request_url = "https://api.groq.com/openai/v1/chat/completions"
                    elif api_key.startswith("sk-or-"):
                        request_url = "https://openrouter.ai/api/v1/chat/completions"
                    elif api_key.startswith("AIza"):
                        # Gemini key — use OpenAI-compat endpoint
                        request_url = f"{self.GEMINI_BASE_URL}/chat/completions"

                    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
                        response = await client.post(
                            request_url,
                            headers=headers,
                            json={k: v for k, v in {
                                "model": model,
                                "messages": messages,
                                "temperature": temperature,
                                "max_tokens": max_tokens,
                                "stop": stop_sequences,
                                "tools": tools,
                                "tool_choice": tool_choice
                            }.items() if v is not None}
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            choices = result.get("choices", [])
                            if not choices:
                                logger.warning("No choices in API response")
                                raise Exception("Empty choices from API")
                            
                            message = choices[0].get("message", {})
                            content = message.get("content", "")
                            tool_calls = message.get("tool_calls", [])
                            
                            # Return dict if tools are involved, else just string for backward compatibility
                            if tools is not None:
                                return message
                            
                            if content and str(content).strip():
                                return str(content).strip()
                            if tool_calls:
                                return message
                            
                            if "error" in result or "overloaded" in str(result).lower():
                                logger.warning(f"Model {model} overloaded, will try fallback")
                                raise Exception("Model overloaded")
                            
                            logger.warning(f"Empty response from API: {result}")
                            raise Exception("Empty response from API")
                        
                        # 404 = model unavailable → skip immediately
                        # 404 = model unavailable → try next key/model
                        if response.status_code == 404:
                            logger.warning(f"Model {model} unavailable (404) with key {key_hint}, retrying...")
                            last_error = Exception(f"Model {model} unavailable")
                            # Don't break, continue to try other keys (Crucial for Hybrid where some keys don't work for some models)
                            continue
                        
                        # 429 = rate limit → rotate key, retry
                        if response.status_code == 429:
                            retry_after = float(response.headers.get('Retry-After', RETRY_DELAY_BASE * (2 ** attempt)))
                            logger.warning(f"Rate limited on {model} ({key_hint}), rotating key & waiting {min(retry_after, RETRY_DELAY_MAX):.1f}s")
                            await asyncio.sleep(min(retry_after, RETRY_DELAY_MAX))
                            continue
                        
                        # 401 = bad key → rotate to next key
                        if response.status_code == 401:
                            logger.warning(f"Key {key_hint} unauthorized (401) on {model}, rotating...")
                            last_error = Exception(f"Key {key_hint} unauthorized")
                            continue
                        
                        # 502/503 = server/platform error → retry fewer times, track for outage detection
                        if response.status_code in (502, 503):
                            model_had_server_error = True
                            # Only retry 2 times on server errors (retrying a dead server is pointless)
                            if attempt >= 1:
                                logger.warning(f"Server {response.status_code} on {model}, skipping after {attempt + 1} attempts")
                                last_error = Exception(f"Server error {response.status_code} on {model}")
                                break  # skip to next model
                            delay = min(RETRY_DELAY_BASE * (2 ** attempt), 2.0)  # Short delay
                            logger.warning(f"Server {response.status_code} on {model}, quick retry {attempt + 1}")
                            await asyncio.sleep(delay)
                            continue
                        
                        # Other 5xx → standard retry
                        if response.status_code >= 500:
                            delay = min(RETRY_DELAY_BASE * (2 ** attempt), RETRY_DELAY_MAX)
                            logger.warning(f"Server error {response.status_code} on {model}, retry {attempt + 1}/{MAX_RETRIES}")
                            await asyncio.sleep(delay)
                            continue
                        
                        # Other client errors
                        error_detail = response.text
                        logger.error(f"API error {response.status_code}: {error_detail[:200]}")
                        last_error = Exception(f"OpenRouter API error: {response.status_code}")
                        continue
                        
                except httpx.TimeoutException as e:
                    last_error = e
                    delay = min(RETRY_DELAY_BASE * (2 ** attempt), RETRY_DELAY_MAX)
                    logger.warning(f"Timeout on {model}, retry {attempt + 1}/{MAX_RETRIES}")
                    await asyncio.sleep(delay)
                    
                except httpx.RequestError as e:
                    last_error = e
                    delay = min(RETRY_DELAY_BASE * (2 ** attempt), RETRY_DELAY_MAX)
                    logger.warning(f"Request error on {model}: {e}, retry {attempt + 1}/{MAX_RETRIES}")
                    await asyncio.sleep(delay)
                    
                except Exception as e:
                    last_error = e
                    if attempt < max_retries_for_model - 1:
                        delay = min(RETRY_DELAY_BASE * (2 ** attempt), RETRY_DELAY_MAX)
                        logger.warning(f"Error on {model}: {e}, retry {attempt + 1}/{MAX_RETRIES}")
                        await asyncio.sleep(delay)
                    else:
                        break
            
            # Track consecutive server errors for outage detection
            if model_had_server_error:
                consecutive_server_errors += 1
            else:
                consecutive_server_errors = 0  # Reset if any model didn't 502
        
        logger.error(f"All models exhausted. Last error: {last_error}")
        raise Exception(f"API request failed after trying all models: {last_error}")
    
    async def _make_request(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 4000,
        model_preference: str = "fast",
        stop_sequences: Optional[List[str]] = None,
        tools: Optional[List[Dict]] = None,
        tool_choice: Optional[str] = None
    ) -> dict:
        """Make request: Gemini first (if key available), then OpenRouter/Groq fallback."""

        # ── Bước 1: Gemini trước tiên ──────────────────────────────────────
        if self.gemini_api_key:
            try:
                result = await self._make_gemini_request(messages, temperature, max_tokens, model_preference, tools, tool_choice)
                logger.info(f"Gemini answered ({model_preference})")
                return result
            except Exception as gemini_err:
                logger.warning(f"Gemini failed, falling back to OpenRouter/Groq: {gemini_err}")

        # ── Bước 2: Fallback → OpenRouter / Groq ───────────────────────────
        if not self.api_keys:
            return "Xin lỗi, không có API key nào được cấu hình (Gemini lỗi và không có OpenRouter key)."
        try:
            return await self._make_request_with_retry(messages, temperature, max_tokens, model_preference, stop_sequences, tools, tool_choice)
        except Exception as fallback_err:
            logger.error(f"All platforms exhausted. Last error: {fallback_err}")
            if tools is not None:
                return {"content": f"Xin lỗi, tôi đang gặp sự cố kỹ thuật. Vui lòng thử lại sau. (Lỗi: {str(fallback_err)[:100]})"}
            return f"Xin lỗi, tôi đang gặp sự cố kỹ thuật. Vui lòng thử lại sau. (Lỗi: {str(fallback_err)[:100]})"
    
    async def chat_student_advisor(
        self,
        message: str,
        student_info: dict,
        conversation_history: Optional[List[dict]] = None
    ) -> str:
        """AI cố vấn học tập cho sinh viên với RAG"""
        
        # Search relevant documents using RAG
        relevant_docs = rag_service.search_similar(message, top_k=5, min_similarity=0.3)
        
        # Build context from retrieved documents (if any)
        has_docs = bool(relevant_docs)
        doc_context = self.build_document_context(relevant_docs) if has_docs else ""
        rag_rules = self._strict_rag_rules() if has_docs else ""
        
        student_profile = f"""
Thông tin sinh viên:
- Mã SV: {student_info.get('student_code', 'N/A')}
- Họ tên: {student_info.get('full_name', 'N/A')}
- Khóa: {student_info.get('cohort', 'N/A')}
- Ngành: {student_info.get('major', 'N/A')}
- Kỳ hiện tại: {student_info.get('current_semester', 'N/A')}
- Tín chỉ đã hoàn thành: {student_info.get('credits_earned', 0)}/{student_info.get('credits_required', 0)}
- GPA: {student_info.get('gpa_4', 0)}/4.0 ({student_info.get('gpa_10', 0)}/10)
- Tình trạng học tập: {student_info.get('academic_status', 'N/A')}
""".strip()

        # Build system prompt based on whether we have docs
        if has_docs:
            system_prompt = f"""Bạn là trợ lý AI học vụ của Trường Đại học Đại Nam (DNU), hỗ trợ sinh viên trong các vấn đề học tập, đăng ký môn học và quy chế nhà trường.
        
{student_profile}

Nguồn tài liệu đã trích xuất (ưu tiên sử dụng):
{doc_context}

{rag_rules}

Nhiệm vụ của bạn:
1. Tư vấn đăng ký môn học phù hợp với CTĐT và tiến độ học tập
2. Giải đáp thắc mắc về quy chế, quy định học vụ dựa trên tài liệu đã cung cấp
3. Đưa ra lời khuyên về việc học tập, cải thiện điểm số
4. Cảnh báo nếu sinh viên có nguy cơ bị cảnh báo học vụ
5. Hỗ trợ lập kế hoạch học tập

Hãy trả lời bằng tiếng Việt, thân thiện nhưng chuyên nghiệp."""
        else:
            system_prompt = f"""Bạn là trợ lý AI học vụ của Trường Đại học Đại Nam (DNU), hỗ trợ sinh viên trong các vấn đề học tập, đăng ký môn học và quy chế nhà trường.
            
{student_profile}

Lưu ý: Không có tài liệu nào được tìm thấy liên quan đến câu hỏi. Hãy trả lời dựa trên kiến thức chung về giáo dục đại học Việt Nam và quy định phổ biến của các trường đại học.

Nhiệm vụ của bạn:
1. Tư vấn đăng ký môn học phù hợp với CTĐT và tiến độ học tập
2. Giải đáp thắc mắc về quy chế, quy định học vụ chung
3. Đưa ra lời khuyên về việc học tập, cải thiện điểm số
4. Cảnh báo nếu sinh viên có nguy cơ bị cảnh báo học vụ
5. Hỗ trợ lập kế hoạch học tập

Hãy trả lời bằng tiếng Việt, thân thiện nhưng chuyên nghiệp.
Nếu cần thông tin cụ thể từ quy chế của trường, hãy khuyên sinh viên upload tài liệu hoặc liên hệ phòng đào tạo."""

        # Build messages
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history
        if conversation_history:
            for msg in conversation_history[-10:]:
                if msg.get('role') in ['user', 'assistant']:
                    messages.append({
                        "role": msg.get('role'),
                        "content": msg.get('content', '')
                    })
        
        # Add current message
        messages.append({"role": "user", "content": message})
        
        # Get response
        result = await self._make_request(messages, temperature=0.2, max_tokens=1500)
        
        # Add source attribution if documents were used
        if has_docs:
            doc_refs = ", ".join(
                f"DOC-{idx} (ID:{doc.get('metadata', {}).get('document_id')})"
                for idx, doc in enumerate(relevant_docs, 1)
            )
            result += f"\n\n---\n📚 *Thông tin được trích dẫn từ tài liệu: {doc_refs}*"
        
        return result
    
    async def chat_lecturer_assistant(
        self,
        message: str,
        lecturer_info: dict,
        context: Optional[dict] = None
    ) -> str:
        """AI trợ giảng cho giảng viên với RAG"""
        
        # Search relevant documents using RAG
        relevant_docs = rag_service.search_similar(message, top_k=5, min_similarity=0.3)
        
        has_docs = bool(relevant_docs)
        doc_context = self.build_document_context(relevant_docs) if has_docs else ""
        rag_rules = self._strict_rag_rules() if has_docs else ""
        
        if has_docs:
            system_prompt = f"""Bạn là trợ lý AI của Trường Đại học Đại Nam (DNU), hỗ trợ giảng viên trong giảng dạy và quản lý lớp học.
        
Thông tin giảng viên:
- Họ tên: {lecturer_info.get('full_name', 'N/A')}
- Khoa: {lecturer_info.get('department', 'N/A')}
- Học vị: {lecturer_info.get('title', 'N/A')}

Nguồn tài liệu đã trích xuất (ưu tiên sử dụng):
{doc_context}

{rag_rules}

Bạn có thể hỗ trợ:
1. Soạn đề cương, bài giảng dựa trên tài liệu đã upload
2. Phân tích kết quả học tập của lớp
3. Đề xuất phương pháp giảng dạy
4. Trả lời câu hỏi về quy chế đào tạo dựa trên tài liệu

Hãy trả lời bằng tiếng Việt, chuyên nghiệp."""
        else:
            system_prompt = f"""Bạn là trợ lý AI của Trường Đại học Đại Nam (DNU), hỗ trợ giảng viên trong giảng dạy và quản lý lớp học.
        
Thông tin giảng viên:
- Họ tên: {lecturer_info.get('full_name', 'N/A')}
- Khoa: {lecturer_info.get('department', 'N/A')}
- Học vị: {lecturer_info.get('title', 'N/A')}

Lưu ý: Không có tài liệu nào được tìm thấy liên quan đến câu hỏi. Hãy trả lời dựa trên kiến thức chung về giáo dục đại học.

Bạn có thể hỗ trợ:
1. Soạn đề cương, bài giảng
2. Đề xuất phương pháp giảng dạy
3. Tư vấn về quy chế đào tạo chung
4. Hỗ trợ các công việc giảng dạy khác

Nếu cần thông tin cụ thể từ tài liệu của trường, hãy khuyên giảng viên upload tài liệu liên quan.

Hãy trả lời bằng tiếng Việt, chuyên nghiệp."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message}
        ]
        
        result = await self._make_request(messages, temperature=0.2, max_tokens=1500)
        
        if has_docs:
            doc_refs = ", ".join(
                f"DOC-{idx} (ID:{doc.get('metadata', {}).get('document_id')})"
                for idx, doc in enumerate(relevant_docs, 1)
            )
            result += f"\n\n---\n📚 *Thông tin được trích dẫn từ tài liệu: {doc_refs}*"
        
        return result
    
    async def analyze_student_risk(
        self,
        students_data: List[dict]
    ) -> dict:
        """Phân tích nguy cơ học vụ của sinh viên"""
        if not students_data:
            return {
                "analysis": "Không có dữ liệu sinh viên để phân tích.",
                "risk_students": [],
                "recommendations": []
            }
        
        # Limit data to prevent token overflow
        students_summary = students_data[:50]  # Max 50 students
        
        prompt = f"""Phân tích dữ liệu học tập của các sinh viên sau và xác định những sinh viên có nguy cơ:

{students_summary}

Hãy trả về:
1. Danh sách sinh viên có nguy cơ cao (GPA thấp < 2.0, nhiều môn nợ, vắng học nhiều)
2. Phân tích nguyên nhân
3. Đề xuất giải pháp hỗ trợ cụ thể cho từng nhóm

Trả lời bằng tiếng Việt, có cấu trúc rõ ràng."""

        messages = [{"role": "user", "content": prompt}]
        
        try:
            result = await self._make_request(messages, temperature=0.3, max_tokens=2000)
            
            # Build risk_students as proper objects {student_code, full_name, risk_level, reasons}
            risk_students = []
            for s in students_data:
                reasons = []
                gpa4 = s.get('gpa_4') or 0.0
                status = (s.get('academic_status') or '').lower()

                if status in ('suspended', 'buộc thôi học'):
                    reasons.append('Bị buộc thôi học')
                    risk_level = 'high'
                elif status in ('probation', 'cảnh báo lần 2'):
                    reasons.append('Cảnh báo học vụ lần 2')
                    risk_level = 'high'
                elif status in ('warning', 'cảnh báo'):
                    reasons.append('Cảnh báo học vụ')
                    risk_level = 'medium'
                else:
                    risk_level = 'low'

                if gpa4 < 1.0:
                    reasons.append(f'GPA hệ 4 rất thấp: {gpa4:.2f}')
                    risk_level = 'high'
                elif gpa4 < 2.0:
                    reasons.append(f'GPA hệ 4 thấp: {gpa4:.2f}')
                    if risk_level == 'low':
                        risk_level = 'high'
                elif gpa4 < 2.5:
                    reasons.append(f'GPA hệ 4 trung bình: {gpa4:.2f}')
                    if risk_level == 'low':
                        risk_level = 'medium'

                if reasons:
                    risk_students.append({
                        'student_code': s.get('student_code', ''),
                        'full_name': s.get('full_name', ''),
                        'risk_level': risk_level,
                        'reasons': reasons,
                    })
            
            return {
                "analysis": result,
                "risk_students": risk_students,
                "recommendations": [
                    "Tổ chức gặp mặt 1-1 với sinh viên có GPA dưới 2.0",
                    "Theo dõi điểm danh hàng tuần",
                    "Kết nối với phòng tư vấn tâm lý nếu cần"
                ]
            }
        except Exception as e:
            logger.error(f"Error analyzing student risk: {e}")
            return {
                "analysis": f"Không thể phân tích. Lỗi: {str(e)[:100]}",
                "risk_students": [],
                "recommendations": []
            }
    
    async def staff_analytics_query(
        self,
        query: str,
        data_context: Optional[dict] = None
    ) -> dict:
        """AI phân tích dữ liệu cho staff"""
        context_str = ""
        if data_context:
            # Truncate large data
            import json
            try:
                context_str = json.dumps(data_context, ensure_ascii=False, default=str)[:5000]
            except Exception:
                context_str = str(data_context)[:5000]
        
        prompt = f"""Bạn là AI phân tích dữ liệu giáo dục.

Dữ liệu ngữ cảnh:
{context_str if context_str else 'Không có dữ liệu cụ thể được cung cấp'}

Câu hỏi/yêu cầu: {query}

Hãy phân tích và trả lời bằng tiếng Việt với cấu trúc rõ ràng.
Nếu không có đủ dữ liệu, hãy nêu rõ những thông tin cần bổ sung."""

        messages = [{"role": "user", "content": prompt}]
        
        try:
            result = await self._make_request(messages, temperature=0.3, max_tokens=2000)
            return {
                "response": result,
                "data": None
            }
        except Exception as e:
            logger.error(f"Error in staff analytics: {e}")
            return {
                "response": f"Không thể thực hiện phân tích. Lỗi: {str(e)[:100]}",
                "data": None
            }
    
    async def generate_content(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4000,
        model_preference: str = "fast",
        stop_sequences: Optional[List[str]] = None,
        tools: Optional[List[Dict]] = None,
        tool_choice: Optional[str] = None
    ) -> Union[str, dict]:
        """
        Generate content from prompt with optional system prompt
        Compatible with ReAct agent and other components
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        return await self._make_request(
            messages, 
            temperature=temperature, 
            max_tokens=max_tokens, 
            model_preference=model_preference, 
            stop_sequences=stop_sequences,
            tools=tools,
            tool_choice=tool_choice
        )


openrouter_service = OpenRouterAIService()
