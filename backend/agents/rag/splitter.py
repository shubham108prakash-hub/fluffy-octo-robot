# Imports
from langchain_text_splitters import RecursiveCharacterTextSplitter
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def split_text(text, chunk_size=1000, chunk_overlap=100):
    """
    Splits the input text into smaller chunks using the RecursiveCharacterTextSplitter from LangChain.
    Args:
        text (str): The input text to be split.
        chunk_size (int): The maximum size of each chunk. Default is 1000 characters.
        chunk_overlap (int): The number of characters to overlap between chunks. Default is 100 characters.
    Returns:
        List[str]: A list of text chunks.
    """
    # Initialize the text splitter with the specified chunk size and overlap
    logging.info(f"Splitting text into chunks of size {chunk_size} with an overlap of {chunk_overlap}.")
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    texts = text_splitter.split_text(text)
    logger.info(f"Text split into {len(texts)} chunks.")
    return texts

# if __name__ == "__main__":
#     sample_text = "This is a sample text to demonstrate the text splitting functionality. " * 20
#     chunks = split_text(sample_text)
#     for i, chunk in enumerate(chunks):
#         print(f"Chunk {i+1}:\n{chunk}\n")