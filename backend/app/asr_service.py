"""
ASR 语音转文字服务
使用 OpenAI Whisper 本地模型转录音频/视频
"""

import os
import logging
import tempfile

import whisper

logger = logging.getLogger(__name__)

# ffmpeg 路径（Whisper 内部也需要 ffmpeg 解码音频）
_FFMPEG_BIN = os.path.join(
    "C:", os.sep, "Users", "21323",
    "AppData", "Local", "Microsoft", "WinGet", "Packages",
    "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe",
    "ffmpeg-8.1.1-full_build", "bin"
)

# 把 ffmpeg 加入 PATH，Whisper 内部 subprocess 才能找到
_FFMPEG_EXE = os.path.join(_FFMPEG_BIN, "ffmpeg.exe")
if os.path.exists(_FFMPEG_EXE):
    os.environ["PATH"] = _FFMPEG_BIN + os.pathsep + os.environ.get("PATH", "")

# 全局加载模型（只加载一次）
_model = None


def _get_model():
    global _model
    if _model is None:
        logger.info("正在加载 Whisper 模型 (base)...")
        _model = whisper.load_model("base")
        logger.info("Whisper 模型加载完成")
    return _model


def _get_ffmpeg_path():
    """获取 ffmpeg.exe 完整路径"""
    return os.path.join(_FFMPEG_BIN, "ffmpeg.exe")


def transcribe_audio(audio_file) -> str:
    """
    将音频文件转为文字
    audio_file: Django UploadedFile 对象
    """
    tmp_path = None
    try:
        ext = os.path.splitext(audio_file.name or ".wav")[1].lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            for chunk in audio_file.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name
        audio_file.seek(0)

        model = _get_model()
        result = model.transcribe(tmp_path)
        text = result.get("text", "").strip()

        if text:
            logger.info(f"音频转录成功: {text[:80]}")
        else:
            logger.warning("音频转录返回空结果")

        return text

    except Exception as e:
        logger.error(f"音频 ASR 处理失败: {e}")
        return ""
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except:
                pass


def transcribe_video(video_file) -> str:
    """
    从视频中提取音频并转文字
    video_file: Django UploadedFile 对象
    使用 ffmpeg 提取音频后 Whisper 转录
    """
    video_path = None
    wav_path = None

    try:
        ext = os.path.splitext(video_file.name or ".mp4")[1].lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            for chunk in video_file.chunks():
                tmp.write(chunk)
            video_path = tmp.name
        video_file.seek(0)

        # ffmpeg 提取音频为 16k WAV
        wav_path = video_path + "_16k.wav"

        import subprocess
        cmd = [_get_ffmpeg_path(), "-y", "-i", video_path, "-ac", "1", "-ar", "16000", wav_path]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            logger.error(f"ffmpeg 提取音频失败: {result.stderr[:200]}")
            return ""

        if not os.path.exists(wav_path):
            logger.error("ffmpeg 输出文件不存在")
            return ""

        # Whisper 转录
        model = _get_model()
        result = model.transcribe(wav_path)
        text = result.get("text", "").strip()

        if text:
            logger.info(f"视频音频转录成功: {text[:80]}")
        else:
            logger.warning("视频音频转录返回空结果")

        return text

    except Exception as e:
        logger.error(f"视频 ASR 处理失败: {e}")
        return ""
    finally:
        for p in [video_path, wav_path]:
            if p and os.path.exists(p):
                try:
                    os.remove(p)
                except:
                    pass


# 兼容旧接口
class _ASRService:
    transcribe_audio = staticmethod(transcribe_audio)
    transcribe_video = staticmethod(transcribe_video)


asr_service = _ASRService()
