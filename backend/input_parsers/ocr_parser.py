# Imports
import easyocr, os, requests, io, base64, logging
from groq import Groq
from dotenv import load_dotenv
from pathlib import Path
load_dotenv()

# Setting up the Groq API key in an environment variable
os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY")

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S" 
)

logger = logging.getLogger("ocr_parser")

_reader = None

def get_easyocr_reader():
    global _reader
    if _reader is None:
        logger.info("Initializing EasyOCR reader...")
        _reader = easyocr.Reader(['en'])
        logger.info("EasyOCR reader initialized successfully.")
    return _reader

# Initialize Groq client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
model_id = "meta-llama/llama-4-scout-17b-16e-instruct"


def download_image(image_url: str) -> io.BytesIO:
    """
    Downloads an image from a given URL and returns it as a BytesIO object.

    Args:
        image_url (str): The URL of the image to download.
    Returns:
        io.BytesIO: The downloaded image as a BytesIO object.
    """
    try:
        logger.info(f"Downloading image from URL: {image_url}")
        response = requests.get(image_url)
        response.raise_for_status()
        return io.BytesIO(response.content)
    except requests.RequestException as e:
        logger.error(f"Failed to download image from {image_url}: {e}", exc_info=True)
        raise


def ocr_of_image_using_easyocr(image_link: str) -> str:
    """
    Extracts text from an image using EasyOCR.

    Args:
        image_link (str): The link to the image file.
    Returns:
        str: The extracted text from the image.
    """
    try:
        logger.info(f"Starting OCR extraction using EasyOCR for image: {image_link}")
        image_bytes = download_image(image_link)
        result = get_easyocr_reader().readtext(image_bytes)
        full_text = " ".join([text for _, text, _ in result])
        return full_text
    except Exception as e:
        logger.error(f"OCR extraction failed for image {image_link}: {e}", exc_info=True)
        raise


def ocr_of_image_using_vlm_api(image_link: str) -> str:
    """
    Extracts text from an image using a Vision-Language Model (VLM) API.

    Args:
        image_link (str): The link to the image file.
    Returns:
        str: The extracted text from the image.
    """
    try:
        logger.info(f"Starting OCR extraction using VLM API for image: {image_link}")
        image_bytes = download_image(image_link).getvalue()
        base64_image = base64.b64encode(image_bytes).decode("utf-8")

        response = client.chat.completions.create(
            model=model_id,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": """
                        You are an OCR and mathematical content extraction agent.

                        Your job is to:
                        1. Extract ALL text from the image exactly as it appears (raw OCR)
                        2. Then explain every mathematical expression in plain English
                        3. Then rewrite every expression in clean single-line notation
                        4. If any diagram, graph, or geometric figure exists, describe it 
                        in full detail so an AI agent can reconstruct it without seeing it

                        Follow this EXACT output structure:

                        ================================================================
                        SECTION 1 — RAW OCR (exact text as it appears in image)
                        ================================================================
                        [Copy every word, symbol, number exactly as printed.
                        Do not skip anything. Preserve layout as much as possible.]

                        ================================================================
                        SECTION 2 — PLAIN ENGLISH EXPLANATION
                        ================================================================
                        [For each mathematical expression found in Section 1:
                        - Say what TYPE of expression it is 
                            (e.g. definite integral, limit, summation, equation, inequality)
                        - Describe every symbol in plain English
                            (e.g. "x raised to the power 4", "integral from 0 to 1",
                            "absolute value of 4x minus pi")
                        - Describe the overall meaning or goal of the expression
                        - If variables are defined, state their definitions clearly
                        - If there are conditions or constraints, state them explicitly]

                        ================================================================
                        SECTION 3 — SINGLE-LINE MATH NOTATION
                        ================================================================
                        [Rewrite every expression from Section 1 in clean, 
                        typeable single-line format using these conventions:

                        Fractions:       a/b
                        Powers:          x^n
                        Subscripts:      x_0
                        Square root:     sqrt(x)
                        nth root:        (x)^(1/n)
                        Integral:        integral[a to b] of f(x) dx
                        Limit:           lim(x -> x_0) of f(x)
                        Summation:       sum(i=0 to n) of a_i
                        Absolute value:  |f(x)|
                        Floor function:  floor(x)
                        Infinity:        inf
                        Pi:              pi
                        Log base 2:      log2(x)
                        Natural log:     ln(x)
                        Composition:     f(f(x)) or f^[n](x)
                        Inverse:         f_inv(x)
                        Therefore:       ==>
                        For all:         for all x
                        Element of:      in
                        ]

                        ================================================================
                        SECTION 4 — DIAGRAM / GRAPH DESCRIPTION (if present)
                        ================================================================
                        [If image contains any visual element besides text:
                        - Describe the type (number line, coordinate plane, geometric shape,
                            table, diagram, graph, etc.)
                        - Describe axes, labels, units if present
                        - Describe all curves, lines, points, shaded regions
                        - Describe any arrows, annotations, or special markings
                        - Give approximate coordinates or values where visible
                        - Explain what the visual is trying to show mathematically
                        If no diagram is present, write: NO DIAGRAM PRESENT]

                        ================================================================
                        SECTION 5 — STRUCTURED SUMMARY FOR AI AGENT
                        ================================================================
                        [Write a final compact summary in this format:

                        QUESTION TYPE     : [e.g. definite integral / limit / algebra]
                        TOPIC             : [e.g. inverse functions / integration by parts]
                        GIVEN             : [all given information, one per line]
                        FIND              : [what needs to be computed]
                        KEY INSIGHT       : [the main trick or method needed]
                        CONSTRAINTS       : [any domain restrictions, conditions]
                        EXPECTED METHOD   : [the intended solving approach]
                        ANSWER FORMAT     : [integer / expression / proof / etc.]
                        ]
                        ================================================================

                        RULES:
                        - Never skip any symbol or expression from the image
                        - Never paraphrase the raw OCR — Section 1 must be verbatim
                        - Never assume what an expression means — describe what you see
                        - If handwritten, note that and describe what you can read
                        - If any part is unclear or cut off, flag it with [UNCLEAR] or [CUT OFF]
                        - Do NOT solve the problem — only extract and explain
                        """},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{base64_image}"
                            },
                        },
                    ],
                }
            ],
            temperature=0.1,
        )

        text_output = response.choices[0].message.content
        return text_output

    except Exception as e:
        logger.error(f"OCR extraction using VLM API failed for image {image_link}: {e}", exc_info=True)
        raise


def load_image_from_file(file_path: str) -> io.BytesIO:
    """
    Reads an image from a local file path and returns it as a BytesIO object.

    Args:
        file_path (str): The local path to the image file.
    Returns:
        io.BytesIO: The image as a BytesIO object.
    """
    try:
        logger.info(f"Loading image from file path: {file_path}")
        with open(file_path, "rb") as f:
            return io.BytesIO(f.read())
    except IOError as e:
        logger.error(f"Failed to load image from file {file_path}: {e}", exc_info=True)
        raise


def ocr_of_image_file_using_easyocr(file_path: str) -> str:
    """
    Extracts text from a local image file using EasyOCR.

    Args:
        file_path (str): The local path to the image file.
    Returns:
        str: The extracted text from the image.
    """
    try:
        logger.info(f"Starting OCR extraction using EasyOCR for file: {file_path}")
        image_bytes = load_image_from_file(file_path)
        result = get_easyocr_reader().readtext(image_bytes)
        full_text = " ".join([text for _, text, _ in result])
        return full_text
    except Exception as e:
        logger.error(f"OCR extraction failed for file {file_path}: {e}", exc_info=True)
        raise


def ocr_of_image_file_using_vlm_api(file_path: str) -> str:
    """
    Extracts text from a local image file using a Vision-Language Model (VLM) API.

    Args:
        file_path (str): The local path to the image file.
    Returns:
        str: The extracted text from the image.
    """
    try:
        logger.info(f"Starting OCR extraction using VLM API for file: {file_path}")
        image_bytes = load_image_from_file(file_path).getvalue()
        base64_image = base64.b64encode(image_bytes).decode("utf-8")

        ext = os.path.splitext(file_path)[-1].lower()
        mime_types = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}
        mime_type = mime_types.get(ext, "image/png")

        response = client.chat.completions.create(
            model=model_id,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": """
                        You are an OCR and mathematical content extraction agent.

                        Your job is to:
                        1. Extract ALL text from the image exactly as it appears (raw OCR)
                        2. Then explain every mathematical expression in plain English
                        3. Then rewrite every expression in clean single-line notation
                        4. If any diagram, graph, or geometric figure exists, describe it 
                        in full detail so an AI agent can reconstruct it without seeing it

                        Follow this EXACT output structure:

                        ================================================================
                        SECTION 1 — RAW OCR (exact text as it appears in image)
                        ================================================================
                        [Copy every word, symbol, number exactly as printed.
                        Do not skip anything. Preserve layout as much as possible.]

                        ================================================================
                        SECTION 2 — PLAIN ENGLISH EXPLANATION
                        ================================================================
                        [For each mathematical expression found in Section 1:
                        - Say what TYPE of expression it is 
                            (e.g. definite integral, limit, summation, equation, inequality)
                        - Describe every symbol in plain English
                            (e.g. "x raised to the power 4", "integral from 0 to 1",
                            "absolute value of 4x minus pi")
                        - Describe the overall meaning or goal of the expression
                        - If variables are defined, state their definitions clearly
                        - If there are conditions or constraints, state them explicitly]

                        ================================================================
                        SECTION 3 — SINGLE-LINE MATH NOTATION
                        ================================================================
                        [Rewrite every expression from Section 1 in clean, 
                        typeable single-line format using these conventions:

                        Fractions:       a/b
                        Powers:          x^n
                        Subscripts:      x_0
                        Square root:     sqrt(x)
                        nth root:        (x)^(1/n)
                        Integral:        integral[a to b] of f(x) dx
                        Limit:           lim(x -> x_0) of f(x)
                        Summation:       sum(i=0 to n) of a_i
                        Absolute value:  |f(x)|
                        Floor function:  floor(x)
                        Infinity:        inf
                        Pi:              pi
                        Log base 2:      log2(x)
                        Natural log:     ln(x)
                        Composition:     f(f(x)) or f^[n](x)
                        Inverse:         f_inv(x)
                        Therefore:       ==>
                        For all:         for all x
                        Element of:      in
                        ]

                        ================================================================
                        SECTION 4 — DIAGRAM / GRAPH DESCRIPTION (if present)
                        ================================================================
                        [If image contains any visual element besides text:
                        - Describe the type (number line, coordinate plane, geometric shape,
                            table, diagram, graph, etc.)
                        - Describe axes, labels, units if present
                        - Describe all curves, lines, points, shaded regions
                        - Describe any arrows, annotations, or special markings
                        - Give approximate coordinates or values where visible
                        - Explain what the visual is trying to show mathematically
                        If no diagram is present, write: NO DIAGRAM PRESENT]

                        ================================================================
                        SECTION 5 — STRUCTURED SUMMARY FOR AI AGENT
                        ================================================================
                        [Write a final compact summary in this format:

                        QUESTION TYPE     : [e.g. definite integral / limit / algebra]
                        TOPIC             : [e.g. inverse functions / integration by parts]
                        GIVEN             : [all given information, one per line]
                        FIND              : [what needs to be computed]
                        KEY INSIGHT       : [the main trick or method needed]
                        CONSTRAINTS       : [any domain restrictions, conditions]
                        EXPECTED METHOD   : [the intended solving approach]
                        ANSWER FORMAT     : [integer / expression / proof / etc.]
                        ]
                        ================================================================

                        RULES:
                        - Never skip any symbol or expression from the image
                        - Never paraphrase the raw OCR — Section 1 must be verbatim
                        - Never assume what an expression means — describe what you see
                        - If handwritten, note that and describe what you can read
                        - If any part is unclear or cut off, flag it with [UNCLEAR] or [CUT OFF]
                        - Do NOT solve the problem — only extract and explain
                        """},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_image}"
                            },
                        },
                    ],
                }
            ],
            temperature=0.1,
        )

        text_output = response.choices[0].message.content
        return text_output

    except Exception as e:
        logger.error(f"OCR extraction using VLM API failed for file {file_path}: {e}", exc_info=True)
        raise


def ocr_of_image_bytes_using_easyocr(file_buf: io.BytesIO) -> str:
    """
    Extracts text from an image BytesIO object using EasyOCR.

    Args:
        file_buf (io.BytesIO): The image as a BytesIO object.
    Returns:
        str: The extracted text from the image.
    """
    try:
        logger.info("Starting OCR extraction using EasyOCR from bytes.")
        result = get_easyocr_reader().readtext(file_buf.getvalue())
        full_text = " ".join([text for _, text, _ in result])
        return full_text
    except Exception as e:
        logger.error(f"EasyOCR extraction from bytes failed: {e}", exc_info=True)
        raise


def ocr_of_image_bytes_using_vlm_api(file_buf: io.BytesIO, filename: str) -> str:
    """
    Extracts text from an image BytesIO object using a Vision-Language Model (VLM) API.

    Args:
        file_buf (io.BytesIO): The image as a BytesIO object.
        filename (str): Original filename used to detect MIME type.
    Returns:
        str: The extracted text from the image.
    """
    try:
        logger.info("Starting OCR extraction using VLM API from bytes.")
        base64_image = base64.b64encode(file_buf.getvalue()).decode("utf-8")
        ext = Path(filename).suffix.lower()
        mime_types = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
        mime_type = mime_types.get(ext, "image/png")

        response = client.chat.completions.create(
            model=model_id,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": """
                    You are an OCR and mathematical content extraction agent.

                    Your job is to:
                    1. Extract ALL text from the image exactly as it appears (raw OCR)
                    2. Then explain every mathematical expression in plain English
                    3. Then rewrite every expression in clean single-line notation
                    4. If any diagram, graph, or geometric figure exists, describe it 
                    in full detail so an AI agent can reconstruct it without seeing it

                    Follow this EXACT output structure:

                    ================================================================
                    SECTION 1 — RAW OCR (exact text as it appears in image)
                    ================================================================
                    [Copy every word, symbol, number exactly as printed.
                    Do not skip anything. Preserve layout as much as possible.]

                    ================================================================
                    SECTION 2 — PLAIN ENGLISH EXPLANATION
                    ================================================================
                    [For each mathematical expression found in Section 1:
                    - Say what TYPE of expression it is 
                        (e.g. definite integral, limit, summation, equation, inequality)
                    - Describe every symbol in plain English
                        (e.g. "x raised to the power 4", "integral from 0 to 1",
                        "absolute value of 4x minus pi")
                    - Describe the overall meaning or goal of the expression
                    - If variables are defined, state their definitions clearly
                    - If there are conditions or constraints, state them explicitly]

                    ================================================================
                    SECTION 3 — SINGLE-LINE MATH NOTATION
                    ================================================================
                    [Rewrite every expression from Section 1 in clean, 
                    typeable single-line format using these conventions:

                    Fractions:       a/b
                    Powers:          x^n
                    Subscripts:      x_0
                    Square root:     sqrt(x)
                    nth root:        (x)^(1/n)
                    Integral:        integral[a to b] of f(x) dx
                    Limit:           lim(x -> x_0) of f(x)
                    Summation:       sum(i=0 to n) of a_i
                    Absolute value:  |f(x)|
                    Floor function:  floor(x)
                    Infinity:        inf
                    Pi:              pi
                    Log base 2:      log2(x)
                    Natural log:     ln(x)
                    Composition:     f(f(x)) or f^[n](x)
                    Inverse:         f_inv(x)
                    Therefore:       ==>
                    For all:         for all x
                    Element of:      in
                    ]

                    ================================================================
                    SECTION 4 — DIAGRAM / GRAPH DESCRIPTION (if present)
                    ================================================================
                    [If image contains any visual element besides text:
                    - Describe the type (number line, coordinate plane, geometric shape,
                        table, diagram, graph, etc.)
                    - Describe axes, labels, units if present
                    - Describe all curves, lines, points, shaded regions
                    - Describe any arrows, annotations, or special markings
                    - Give approximate coordinates or values where visible
                    - Explain what the visual is trying to show mathematically
                    If no diagram is present, write: NO DIAGRAM PRESENT]

                    ================================================================
                    SECTION 5 — STRUCTURED SUMMARY FOR AI AGENT
                    ================================================================
                    [Write a final compact summary in this format:

                    QUESTION TYPE     : [e.g. definite integral / limit / algebra]
                    TOPIC             : [e.g. inverse functions / integration by parts]
                    GIVEN             : [all given information, one per line]
                    FIND              : [what needs to be computed]
                    KEY INSIGHT       : [the main trick or method needed]
                    CONSTRAINTS       : [any domain restrictions, conditions]
                    EXPECTED METHOD   : [the intended solving approach]
                    ANSWER FORMAT     : [integer / expression / proof / etc.]
                    ]
                    ================================================================

                    RULES:
                    - Never skip any symbol or expression from the image
                    - Never paraphrase the raw OCR — Section 1 must be verbatim
                    - Never assume what an expression means — describe what you see
                    - If handwritten, note that and describe what you can read
                    - If any part is unclear or cut off, flag it with [UNCLEAR] or [CUT OFF]
                    - Do NOT solve the problem — only extract and explain
                    """},
                    {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{base64_image}"}},
                ],
            }],
            temperature=0.1,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"VLM API extraction from bytes failed: {e}", exc_info=True)
        raise