"""
翻译服务 - 文本语言检测 + 中文转英文
用于在送入情感分析模型前，将中文输入翻译成英文
"""

import logging
from langdetect import detect, LangDetectException
from googletrans import Translator

logger = logging.getLogger(__name__)

# 全局翻译器实例（单例）
_translator = None


def _get_translator():
    """获取翻译器单例"""
    global _translator
    if _translator is None:
        _translator = Translator()
    return _translator


def detect_language(text: str) -> str:
    """
    检测文本的语言代码
    返回语言代码（如 'zh-cn', 'en' 等）
    如果检测失败，默认返回 'en'
    """
    if not text or not text.strip():
        return 'en'
    
    try:
        lang = detect(text)
        return lang
    except LangDetectException as e:
        logger.warning(f"语言检测失败: {e}，默认使用英文")
        return 'en'


def translate_to_english(text: str) -> tuple[str, str]:
    """
    如果文本是中文，翻译成英文；否则保持原样
    
    返回值：
        (translated_text, original_language)
        - translated_text: 翻译后的英文文本（如果已是英文则原样返回）
        - original_language: 原始语言代码
    """
    if not text or not text.strip():
        return text, 'en'
    
    try:
        # 检测语言
        lang = detect_language(text)
        
        # 如果已是英文，直接返回
        if lang.startswith('en'):
            logger.info(f"文本已是英文，无需翻译")
            return text, lang
        
        # 如果是中文，翻译成英文
        if lang.startswith('zh'):
            translator = _get_translator()
            try:
                result = translator.translate(text, src_language=lang, dest_language='en')
                translated_text = result['text']
                logger.info(f"已将中文翻译成英文: {text[:50]} -> {translated_text[:50]}")
                return translated_text, lang
            except Exception as e:
                logger.error(f"翻译出错: {e}，使用原文本")
                return text, lang
        
        # 其他语言也翻译成英文
        logger.info(f"检测到非中文/英文文本（语言代码: {lang}），翻译成英文")
        translator = _get_translator()
        try:
            result = translator.translate(text, src_language=lang, dest_language='en')
            translated_text = result['text']
            logger.info(f"已翻译成英文: {text[:50]} -> {translated_text[:50]}")
            return translated_text, lang
        except Exception as e:
            logger.error(f"翻译出错: {e}，使用原文本")
            return text, lang
    
    except Exception as e:
        logger.error(f"翻译服务异常: {e}，使用原文本")
        return text, 'unknown'


# 翻译服务单例
translation_service = {
    'detect_language': detect_language,
    'translate_to_english': translate_to_english,
}
