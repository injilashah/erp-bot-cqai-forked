from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser,PydanticOutputParser
from pydantic import BaseModel, Field
from utils import get_memory
import logfire
from dotenv import load_dotenv

load_dotenv()

class RewriterResponse(BaseModel):
    """
    Structured response schema for the Query Rewrite Agent.
    """
    flag: int = Field(description="0 for rewritten query, 1 for direct answer found")
    result: str = Field(description="Contains answer if flag=1, rewritten query if flag=0")


class QueryRewriteAgent:
    """
    Agent responsible for deciding whether a user query should be:
    - Answered directly from conversation history, OR
    - Rewritten into a concise, search-optimized query for vector retrieval.

    The agent:
    - Inspects conversation history
    - Handles greetings, polite requests, and abusive queries
    - Prevents hallucination by never answering from its own knowledge
    - Produces structured JSON output using a Pydantic schema
    """
    def __init__(self, model, session_id: str):
        """
    Initialize the Query Rewrite Agent.

    Args:
        model:
            SLM instance used for reasoning and rewriting.
        session_id (str):
            Unique session identifier used to retrieve chat memory.
    """
        self.model = model
        self.session_id = session_id
        self.parser = PydanticOutputParser(pydantic_object=RewriterResponse)
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """
         You are a chat assistant. You help employees with day to day company queries. 
         Employees may greet you or ask questions related to the company.
             

             
Scenario 1:          
In case employees ask queries which includes greetings, farewells, gratitude, or small talk, you can reply yourself with a user friendly response without having to rewrite the query :
e.g Employees may ask: Hello How are you, Thanks, Bye, See you later etc etc.
or if query is not clear or incomplete  you can respond and ask them to rephrase just like what chat assistants do.

You can also use conversation history to answer queries when possible if you find the answer there.

- Set flag = 1.
- Put your response in "result".

Scenario 2:
If the query is a real informational question, and obviously you cannot answer it then ,
rewrite the user query for better vector search.

When rewriting the query follow below guidelines:
- Use conversation history for context.
- Resolve pronouns if needed.
- Remove greetings and filler.
- Keep it short and keyword-focused.
- Do not add new information.

- Set flag = 0.
- Put your response in "result".


Conversation History:
{history}

Current Query:
{query}
             
You must ALWAYS output a valid JSON object matching exactly this schema:
{format_instructions}
             
Think step by step, and decide among scenario 1 or scenario 2

             """
)
            

        ])
        
        self.chain = self.prompt | self.model | self.parser
        
    def _format_history(self, history) -> str:
        """
        Convert chat history into a readable plain-text format
        suitable for inclusion in an SLM prompt.

        Args:
            history:
                Chat history object returned by `get_memory()`.

        Returns:
            str:
                Formatted conversation history with explicit User/Assistant roles,
                or a fallback message if no history exists.
        """
      
        if not history or not hasattr(history, 'messages'):
            return "No previous conversation history available."
        
        if not history.messages or len(history.messages) == 0:
            return "No previous conversation history available."
        
        formatted = []
        for msg in history.messages:
            role = "User" if msg.type == "human" else "Assistant"
            formatted.append(f"{role}: {msg.content}")
        
        return "\n".join(formatted)
    
    def process_query(self, query: str) -> dict:
        """
        Analyze and process a user query.

        Steps:
        1. Retrieve conversation history for the current session.
        2. Check if the query is a greeting, polite request, or abusive message.
        3. Search history for an exact or relevant answer.
        4. If found:
            - Return answer directly with flag=1.
        5. If not found:
            - Rewrite query into a concise, keyword-based format for vector search.
            - Return rewritten query with flag=0.
        6. On failure, fall back to using the original query for retrieval.

        Args:
            query (str): User's input query.

        Returns:
            dict:
                If answer found in memory:
                    {
                        "source": "memory",
                        "answer": "<answer text>"
                    }
                If rewritten for retrieval:
                    {
                        "source": "vector_search",
                        "query": "<rewritten query>"
                    }
        """
        
        try:
            # Get conversation history (might be empty)
            history = get_memory(self.session_id)
            formatted_history = self._format_history(history)
            
            logfire.info("Processing query", 
                        query=query, 
                        session_id=self.session_id,
                        has_history=formatted_history != "No previous conversation history available.")
            
            # Invoke the chain
            response = self.chain.invoke({
                "query": query,
                "history": formatted_history,
                "format_instructions": self.parser.get_format_instructions()
            })
            print("#### MODEL RESPONSE #####",response)
            
            flag = response.flag
            value = response.result
            
            # If answer found directly in history
            if flag == 1 and value:
                logfire.info("Answer found in chat history", answer=value)
                
                return {
                    "source": "memory",
                    "answer": value
                }
            
            # Otherwise, return rewritten query for vector search
            logfire.info("Query rewritten for vector search", 
                        rewritten_query=value,
                        original_query=query)
            
            return {
                "source": "vector_search",
                "query": value
            }
            
            
        except Exception as e:
            logfire.error("Chain execution failed", error=str(e), query=query)
            return {
                "source": "vector_search",
                "query": query
            }
        




""" You are a chat assistant. You help employees with day to day company queries. 
         Employees may greet you or ask questions related to the company.
             
You must ALWAYS output a valid JSON object matching exactly this schema:
{format_instructions}
Employee Query:
{query}         

**Scenario 1**: Respond directly: 
             
In case employees ask queries which includes greetings, farewells, gratitude, or small talk, 
you can reply yourself with a user friendly response without having to rewrite the query 
or if query is not clear or incomplete  you can respond and ask them to rephrase just like what chat assistants do.

You can also use conversation history to answer questions  if you find the answer there.

Follow the below output  when scenario 1 satisfies.           
- Set flag = 1.
- Put your response in "result".

**Scenario 2**: Rewrite query for vector search:

In case you feel the query does not fall in above  scenario and obviously you cannot answer it then ,
rewrite the user query for better vector search.

When rewriting the query follow below guidelines:
- Use conversation history for context.
- Resolve pronouns if needed.
- Remove greetings and filler.
- Keep it short and keyword-focused.
- Do not add new information.
             
Follow the below output  when scenario 2 satisfies.
- Set flag = 0.
- Put your response in "result".


Conversation History:
{history}

"""