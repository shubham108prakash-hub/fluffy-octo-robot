# Imports 
import logging, os, json
from typing import Callable, Dict

# LangChain components
from langchain_core.prompts import ChatPromptTemplate

# Provider integrations
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI

from dotenv import load_dotenv
load_dotenv()

os.environ["GOOGLE_API_KEY"] = os.getenv("GEMINI_API_KEY")
os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY")

# Create logger for the service
logger = logging.getLogger("LLMService")

# Configure logger format and level
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

# LLM Service Class
class LLMService:
    """
    Central service responsible for interacting with LLM providers.

    Responsibilities:
        - Initialize models
        - Build prompt chains
        - Execute LLM requests
        - Handle errors and logging
    """

    def __init__(self):
        """
        Initialize the provider registry.

        Each provider maps to a factory function that creates
        the corresponding LLM object.
        """

        self.providers: Dict[str, Callable] = {
            "groq": self._create_groq_model,
            "google": self._create_google_model
        }

    # --------------------------------------------------
    # Provider Factory Methods
    # --------------------------------------------------

    def _create_groq_model(self, model: str, temperature: float):
        """
        Create a Groq LLM instance.

        Args:
            model: Groq model name
            temperature: randomness of generation

        Returns:
            ChatGroq instance
        """

        logger.info(f"Creating Groq model instance | model={model}")

        return ChatGroq(
            model=model,
            temperature=temperature
        )

    def _create_google_model(self, model: str, temperature: float):
        """
        Create a Google Gemini LLM instance.

        Args:
            model: Gemini model name
            temperature: randomness of generation

        Returns:
            ChatGoogleGenerativeAI instance
        """

        logger.info(f"Creating Google Gemini model instance | model={model}")

        return ChatGoogleGenerativeAI(
            model=model,
            temperature=temperature
        )

    # --------------------------------------------------
    # LLM Factory Method
    # --------------------------------------------------

    def get_llm(self, provider: str, model: str, temperature: float):
        """
        Retrieve an initialized LLM object for a given provider.

        Args:
            provider: LLM provider (groq / google)
            model: model name
            temperature: generation temperature

        Returns:
            LLM instance
        """

        provider = provider.lower()

        # Validate provider
        if provider not in self.providers:
            logger.error(f"Unsupported provider requested: {provider}")
            raise ValueError(f"Unsupported provider: {provider}")

        # Call the provider factory function
        return self.providers[provider](model, temperature)

    def chat(
        self,
        provider: str,
        model: str,
        prompt_template: str,
        query: str,
        temperature: float = 0
    ) -> str:
        """
        Main chat interface used by the application.

        Args:
            provider: LLM provider (groq / google)
            model: model name
            prompt_template: system prompt template
            query: user question
            temperature: generation randomness

        Returns:
            LLM response text
        """

        try:

            logger.info(
                f"Chat request received | provider={provider} | model={model}"
            )

            llm = self.get_llm(provider, model, temperature)

            prompt = ChatPromptTemplate.from_messages([
                ("system", prompt_template),
                ("human", "{query}")
            ])


            chain = prompt | llm

            response = chain.invoke({
                "query": query
            })

            logger.info("LLM response generated successfully")

            return response.content

        except ValueError as error:

            logger.error(f"Validation error: {error}")
            raise

        except Exception as error:

            logger.exception(
                f"LLM invocation failed | provider={provider} | model={model}"
            )

            raise RuntimeError(
                "Failed to generate response from LLM"
            ) from error
        
    def chat_structured(self, provider, model, prompt_template, query, schema, temperature=0):
        try:
            # try structured output first
            llm = self.get_llm(provider, model, temperature)
            structured_llm = llm.with_structured_output(schema)
            prompt = ChatPromptTemplate.from_messages([
                ("system", prompt_template),
                ("human", "{query}")
            ])
            chain = prompt | structured_llm
            response = chain.invoke({"query": query})
            logger.info("Structured LLM response generated successfully")
            return response

        except Exception as e:
            logger.warning(f"Structured output failed, falling back to chat() + json.loads | error={e}")
            
            # fallback to normal chat + manual parsing
            raw = self.chat(provider, model, prompt_template, query, temperature)
            clean = raw.strip().strip("```json").strip("```").strip()
            data = json.loads(clean)
            return schema(**data)


if __name__ == "__main__":
    llm_service = LLMService()

    response = llm_service.chat(
        provider="google",
        model="gemini-2.5-flash",
        prompt_template="You are a helpful AI assistant.",
        query="Explain vector databases in simple terms."
    )

    print(response)