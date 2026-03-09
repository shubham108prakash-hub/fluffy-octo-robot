# Imports
import requests, io, os, logging
from groq import Groq
from pathlib import Path

# Logger Setup 
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("transcriber")

_model = None

def get_whisper_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        logger.info("Loading Faster Whisper model (base.en)...")
        try:
            _model = WhisperModel("base.en", device="cpu", compute_type="int8")
            logger.info("Faster Whisper model loaded successfully.")
        except Exception as e:
            logger.critical(f"Failed to load Whisper model: {e}", exc_info=True)
            raise
    return _model

# Loading Groq Client
logger.debug("Reading GROQ_API_KEY from environment...")
api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    logger.critical("GROQ_API_KEY environment variable is not set!")
    raise EnvironmentError("Missing GROQ_API_KEY")

logger.info("Groq client initialized successfully.")
client = Groq(api_key=api_key)


def transcribe_using_faster_whisper(url: str) -> str:
    """
    Transcribes audio from a given URL using the Faster Whisper model.

    Args:
        url (str): The URL of the audio file.
    Returns:
        str: The transcribed text.
    """
    logger.info(f"Starting transcription (Faster Whisper) for URL: {url}")

    try:
        logger.debug("Downloading audio from URL...")
        response = requests.get(url)
        response.raise_for_status()
        audio = io.BytesIO(response.content)
        logger.debug(f"Audio downloaded successfully. Size: {len(response.content)} bytes")
    except requests.RequestException as e:
        logger.error(f"Failed to download audio from {url}: {e}", exc_info=True)
        raise

    try:
        logger.debug("Running transcription with Faster Whisper...")
        segments, info = get_whisper_model().transcribe(audio, language="en")
        result = " ".join(s.text.strip() for s in segments)
        logger.info(f"Transcription complete. Characters transcribed: {len(result)}")
        logger.debug(f"Transcribed text preview: {result[:100]}...")
        return result
    except Exception as e:
        logger.error(f"Transcription failed: {e}", exc_info=True)
        raise


def transcribe_using_whisper_api(url: str) -> str:
    """
    Transcribes audio from a given URL using the Whisper API.

    Args:
        url (str): The URL of the audio file.
    Returns:
        str: The transcribed text.
    """
    logger.info(f"Starting transcription (Whisper API) for URL: {url}")

    try:
        logger.debug("Downloading audio for Whisper API...")
        audio_data = requests.get(url).content
        filename = url.split("/")[-1]
        logger.debug(f"Audio downloaded. Filename: {filename}, Size: {len(audio_data)} bytes")
    except requests.RequestException as e:
        logger.error(f"Failed to download audio from {url}: {e}", exc_info=True)
        raise

    try:
        logger.debug("Sending audio to Groq Whisper API...")
        transcription = client.audio.transcriptions.create(
            file=(filename, audio_data),
            model="whisper-large-v3-turbo",
            language="en",
            temperature=0.0
        )
        result = transcription.text
        logger.info(f"Whisper API transcription complete. Characters transcribed: {len(result)}")
        logger.debug(f"Transcribed text preview: {result[:100]}...")
        return result
    except Exception as e:
        logger.error(f"Groq Whisper API transcription failed: {e}", exc_info=True)
        raise


def transcribe_file_using_faster_whisper(file_path: str) -> str:
    """
    Transcribes audio from a local file path using the Faster Whisper model.

    Args:
        file_path (str): The local path to the audio file.
    Returns:
        str: The transcribed text.
    """
    logger.info(f"Starting transcription (Faster Whisper) for file: {file_path}")

    try:
        logger.debug("Reading audio from local file...")
        audio = io.BytesIO(Path(file_path).read_bytes())
        logger.debug(f"Audio read successfully. Size: {audio.getbuffer().nbytes} bytes")
    except IOError as e:
        logger.error(f"Failed to read audio file {file_path}: {e}", exc_info=True)
        raise

    try:
        logger.debug("Running transcription with Faster Whisper...")
        segments, info = get_whisper_model().transcribe(audio, language="en")
        result = " ".join(s.text.strip() for s in segments)
        logger.info(f"Transcription complete. Characters transcribed: {len(result)}")
        logger.debug(f"Transcribed text preview: {result[:100]}...")
        return result
    except Exception as e:
        logger.error(f"Transcription failed: {e}", exc_info=True)
        raise


def transcribe_file_using_whisper_api(file_path: str) -> str:
    """
    Transcribes audio from a local file path using the Whisper API.

    Args:
        file_path (str): The local path to the audio file.
    Returns:
        str: The transcribed text.
    """
    logger.info(f"Starting transcription (Whisper API) for file: {file_path}")

    try:
        logger.debug("Reading audio from local file...")
        audio_data = Path(file_path).read_bytes()
        filename = Path(file_path).name
        logger.debug(f"Audio read successfully. Filename: {filename}, Size: {len(audio_data)} bytes")
    except IOError as e:
        logger.error(f"Failed to read audio file {file_path}: {e}", exc_info=True)
        raise

    try:
        logger.debug("Sending audio to Groq Whisper API...")
        transcription = client.audio.transcriptions.create(
            file=(filename, audio_data),
            model="whisper-large-v3-turbo",
            language="en",
            temperature=0.0
        )
        result = transcription.text
        logger.info(f"Whisper API transcription complete. Characters transcribed: {len(result)}")
        logger.debug(f"Transcribed text preview: {result[:100]}...")
        return result
    except Exception as e:
        logger.error(f"Groq Whisper API transcription failed: {e}", exc_info=True)
        raise


def transcribe_bytes_using_faster_whisper(file_buf: io.BytesIO) -> str:
    """
    Transcribes audio from a BytesIO object using the Faster Whisper model.

    Args:
        file_buf (io.BytesIO): The audio file as a BytesIO object.
    Returns:
        str: The transcribed text.
    """
    logger.info("Starting transcription (Faster Whisper) from bytes.")

    try:
        logger.debug("Running transcription with Faster Whisper...")
        segments, info = get_whisper_model().transcribe(file_buf, language="en")
        result = " ".join(s.text.strip() for s in segments)
        logger.info(f"Transcription complete. Characters transcribed: {len(result)}")
        logger.debug(f"Transcribed text preview: {result[:100]}...")
        return result
    except Exception as e:
        logger.error(f"Transcription from bytes failed: {e}", exc_info=True)
        raise


def transcribe_bytes_using_whisper_api(file_buf: io.BytesIO, filename: str) -> str:
    """
    Transcribes audio from a BytesIO object using the Whisper API.

    Args:
        file_buf (io.BytesIO): The audio file as a BytesIO object.
        filename (str): Original filename (used to identify format for the API).
    Returns:
        str: The transcribed text.
    """
    logger.info(f"Starting transcription (Whisper API) from bytes. Filename: {filename}")

    try:
        logger.debug("Sending audio bytes to Groq Whisper API...")
        transcription = client.audio.transcriptions.create(
            file=(filename, file_buf.getvalue()),
            model="whisper-large-v3-turbo",
            language="en",
            temperature=0.0
        )
        result = transcription.text
        logger.info(f"Whisper API transcription complete. Characters transcribed: {len(result)}")
        logger.debug(f"Transcribed text preview: {result[:100]}...")
        return result
    except Exception as e:
        logger.error(f"Groq Whisper API transcription from bytes failed: {e}", exc_info=True)
        raise


def transcribe_stream_using_faster_whisper(audio_stream) -> str:
    """
    Transcribes audio from a stream using the Faster Whisper model.

    Args:
        audio_stream: A file-like stream object of the audio.
    Returns:
        str: The transcribed text.
    """
    logger.info("Starting transcription (Faster Whisper) from stream.")

    try:
        logger.debug("Running transcription with Faster Whisper...")
        segments, info = get_whisper_model().transcribe(audio_stream, language="en")
        result = " ".join(s.text.strip() for s in segments)
        logger.info(f"Transcription complete. Characters transcribed: {len(result)}")
        logger.debug(f"Transcribed text preview: {result[:100]}...")
        return result
    except Exception as e:
        logger.error(f"Transcription from stream failed: {e}", exc_info=True)
        raise


def transcribe_stream_using_whisper_api(audio_stream, filename: str) -> str:
    """
    Transcribes audio from a stream using the Whisper API.

    Args:
        audio_stream: A file-like stream object of the audio.
        filename (str): Filename with extension so the API knows the format.
    Returns:
        str: The transcribed text.
    """
    logger.info(f"Starting transcription (Whisper API) from stream. Filename: {filename}")

    try:
        logger.debug("Sending audio stream to Groq Whisper API...")
        transcription = client.audio.transcriptions.create(
            file=(filename, audio_stream.read()),
            model="whisper-large-v3-turbo",
            language="en",
            temperature=0.0
        )
        result = transcription.text
        logger.info(f"Whisper API transcription complete. Characters transcribed: {len(result)}")
        logger.debug(f"Transcribed text preview: {result[:100]}...")
        return result
    except Exception as e:
        logger.error(f"Groq Whisper API transcription from stream failed: {e}", exc_info=True)
        raise