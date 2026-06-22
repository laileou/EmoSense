"""
AutoDL 客户端 - 调用远程情绪模型 API
负责与 AutoDL 服务器通信，获取情绪分数 (score)

中文输入自动翻译为英文后再送入模型（TVA 情感模型为英文训练）
"""

import logging
import re

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

# 检测中文
_CN_RE = re.compile(r'[\u4e00-\u9fff]')


def _is_chinese(text: str) -> bool:
    return bool(_CN_RE.search(text))


def _translate_to_en(text: str) -> str:
    """调用 LLM (DashScope) 将中文翻译为英文，非中文直接返回"""
    if not text or not _is_chinese(text):
        return text

    api_key = getattr(settings, 'LLM_API_KEY', '')
    base_url = getattr(settings, 'LLM_BASE_URL', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
    model = getattr(settings, 'LLM_MODEL', 'qwen-plus')

    if not api_key:
        logger.warning("LLM_API_KEY 未配置，跳过翻译")
        return text

    try:
        resp = requests.post(
            f"{base_url.rstrip('/')}/chat/completions",
            json={
                "model": model,
                "messages": [
                    {
                        "role": "user",
                        "content": (
                            "Translate the following Chinese text to English. "
                            "Output ONLY the English translation, nothing else.\n\n"
                            f"Chinese: {text}\n\nEnglish:"
                        ),
                    }
                ],
                "temperature": 0.1,
                "max_tokens": 500,
            },
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=15,
        )
        resp.raise_for_status()
        translated = resp.json()["choices"][0]["message"]["content"].strip()
        logger.info(f"翻译: {text[:30]} → {translated[:30]}")
        return translated
    except Exception as e:
        logger.warning(f"翻译失败，使用原文: {e}")
        return text


class AutoDLClient:
    """AutoDL 情绪模型 API 客户端"""

    def __init__(self):
        self.base_url = settings.AUTODL_API_URL.rstrip('/')
        self.timeout = 30

    def predict_text(self, text: str) -> float:
        """
        文本情绪预测
        中文输入自动翻译为英文后再送入模型
        返回连续情绪分数 score (-1 ~ 1)
        """
        # 中文 → 英文翻译
        text_en = _translate_to_en(text)
        try:
            resp = requests.post(
                f"{self.base_url}/predict/text",
                json={"text": text_en},
                timeout=self.timeout,
            )
            resp.raise_for_status()
            result = resp.json()
            return float(result.get("score", 0.0))
        except requests.exceptions.ConnectionError:
            logger.error(f"无法连接 AutoDL 服务: {self.base_url}")
            raise ConnectionError(f"无法连接 AutoDL 服务，请检查服务是否启动: {self.base_url}")
        except requests.exceptions.Timeout:
            logger.error("AutoDL 请求超时")
            raise TimeoutError("AutoDL 请求超时")
        except Exception as e:
            logger.error(f"AutoDL 文本预测异常: {e}")
            raise

    def predict_audio(self, file_obj) -> float:
        """
        语音情绪预测
        file_obj: Django UploadedFile 对象
        """
        try:
            resp = requests.post(
                f"{self.base_url}/predict/audio",
                files={"file": (file_obj.name, file_obj.read(), file_obj.content_type)},
                timeout=self.timeout,
            )
            resp.raise_for_status()
            result = resp.json()
            return float(result.get("score", 0.0))
        except requests.exceptions.ConnectionError:
            logger.error(f"无法连接 AutoDL 服务: {self.base_url}")
            raise ConnectionError(f"无法连接 AutoDL 服务: {self.base_url}")
        except requests.exceptions.Timeout:
            logger.error("AutoDL 请求超时")
            raise TimeoutError("AutoDL 请求超时")
        except Exception as e:
            logger.error(f"AutoDL 语音预测异常: {e}")
            raise

    def predict_video(self, file_obj) -> float:
        """
        视频情绪预测（融合音频+视觉）
        file_obj: Django UploadedFile 对象
        """
        try:
            resp = requests.post(
                f"{self.base_url}/predict/video",
                files={"file": (file_obj.name, file_obj.read(), file_obj.content_type)},
                timeout=self.timeout,
            )
            resp.raise_for_status()
            result = resp.json()
            return float(result.get("score", 0.0))
        except requests.exceptions.ConnectionError:
            logger.error(f"无法连接 AutoDL 服务: {self.base_url}")
            raise ConnectionError(f"无法连接 AutoDL 服务: {self.base_url}")
        except requests.exceptions.Timeout:
            logger.error("AutoDL 请求超时")
            raise TimeoutError("AutoDL 请求超时")
        except Exception as e:
            logger.error(f"AutoDL 视频预测异常: {e}")
            raise

    def predict_multimodal(self, text="", audio_file=None, video_file=None) -> float:
        """
        多模态情绪预测（文本 + 音频 + 视频 任意组合）
        中文文本自动翻译为英文后再送入模型
        """
        # 中文 → 英文翻译
        text_en = _translate_to_en(text) if text else ""
        try:
            form_data = {}
            files = {}
            
            if text_en:
                form_data["text"] = text_en
            
            if audio_file:
                files["audio"] = (audio_file.name, audio_file.read(), audio_file.content_type)
            if video_file:
                files["video"] = (video_file.name, video_file.read(), video_file.content_type)

            resp = requests.post(
                f"{self.base_url}/predict",
                data=form_data,
                files=files,
                timeout=self.timeout,
            )
            resp.raise_for_status()
            result = resp.json()
            return float(result.get("score", 0.0))
        except requests.exceptions.ConnectionError:
            logger.error(f"无法连接 AutoDL 服务: {self.base_url}")
            raise ConnectionError(f"无法连接 AutoDL 服务: {self.base_url}")
        except requests.exceptions.Timeout:
            logger.error("AutoDL 请求超时")
            raise TimeoutError("AutoDL 请求超时")
        except Exception as e:
            logger.error(f"AutoDL 多模态预测异常: {e}")
            raise


# 全局单例
autodl_client = AutoDLClient()
